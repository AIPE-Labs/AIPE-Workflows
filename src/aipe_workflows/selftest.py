"""``aipe-workflows self-test``: is this installation of the engine complete and working?

Runs with the engine alone: no specialist package, no external tool, no repository checkout, no network. Every file
it writes goes to a temporary directory that is removed afterwards. Each check compares a result with a stored
expected value and is labelled

* ``independent``: the expected value follows from the definition of the thing checked (a hand-worked task graph,
  the SHA-256 of fixed bytes, a status that a rule prescribes) and not from this code's earlier output;
* ``regression``: the expected value is what this code produced when the check was written.

A pass shows that the engine is installed and behaves as designed on a built-in three-task graph. It does not show
anything about a specialist capability or about the 10 kW DAB results; the last lines of the output say so.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable

import yaml

from . import __version__
from .engine.envelope import ExecutionEnvelope, now_iso
from .engine.runner import TaskAdapter, TaskContext

HERE = "aipe_workflows.selftest"
ARTIFACT_TEXT = "AIPE-Workflows self-test artifact\n"
# SHA-256 of ARTIFACT_TEXT encoded as UTF-8; computed once with `sha256sum`, i.e. independently of this package.
ARTIFACT_SHA256 = "4cc0e4ef85ba018726b7c5456cacb361e8949d23cfb39bc9f1aec680025c1b15"
# First 16 hex digits of the canonical hash of the initial Engineering State built from the packaged example
# specification with the fixed timestamp used below; what this code produced when the check was written.
EXAMPLE_STATE_SHA16 = "a725aee0e6ff0066"


def _envelope(ctx: TaskContext, outputs: dict[str, Any], status: str = "completed") -> ExecutionEnvelope:
    return ExecutionEnvelope(task_id=ctx.task.id, task_version="1", capability_id="aipe.workflows.self-test",
                             tool={"id": "tool.self-test", "version": __version__}, status=status, started_at=now_iso(),
                             finished_at=now_iso(), source_state_id="", source_state_sha256="", outputs=outputs, gate=ctx.task.gate)


class SourceTask(TaskAdapter):
    """Emits the number from the specification and writes one artifact with known bytes."""

    id = "aipe.workflows.self-test.source"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        value = int(ctx.inputs["value"])
        path = ctx.task_dir / "artifact.txt"
        path.write_bytes(ARTIFACT_TEXT.encode("utf-8"))
        envelope = _envelope(ctx, {"value": value, "artifact_path": str(path)})
        envelope.artifacts.append(ctx.artifacts.add(path, "summary", "self-test artifact", ctx.task.id))
        return envelope


class DoubleTask(TaskAdapter):
    id = "aipe.workflows.self-test.double"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        return _envelope(ctx, {"value": 2 * int(ctx.inputs["value"])})


class AddTask(TaskAdapter):
    """Adds its two inputs. While ``interrupt.flag`` exists in the run directory it raises instead, like a crash."""

    id = "aipe.workflows.self-test.add"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        if (ctx.run_dir / "interrupt.flag").exists():
            raise RuntimeError("self-test: simulated interruption")
        return _envelope(ctx, {"value": int(ctx.inputs["a"]) + int(ctx.inputs["b"]) + int(ctx.task.parameters.get("offset", 0))})


class ForgetfulTask(TaskAdapter):
    """Completes without producing the output its task declares."""

    id = "aipe.workflows.self-test.forgetful"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        return _envelope(ctx, {"something_else": 1})


class UnavailableTask(TaskAdapter):
    """Stands for a task whose specialist package or tool is not installed."""

    id = "aipe.workflows.self-test.unavailable"

    def requirements(self, environment: dict[str, Any]) -> list[str]:
        return ["self-test: this task's tool is deliberately absent"]


def _graph(extra: list[dict] | None = None) -> dict:
    tasks = [
        {"id": "source", "capability": "self-test", "adapter": f"{HERE}:SourceTask", "inputs": {"value": "$spec.value"},
         "outputs": ["value", "artifact_path"], "gate": "software"},
        {"id": "double", "capability": "self-test", "adapter": f"{HERE}:DoubleTask", "depends_on": ["source"],
         "inputs": {"value": "$task.source.value"}, "outputs": ["value"], "gate": "analytical"},
        {"id": "add", "capability": "self-test", "adapter": f"{HERE}:AddTask", "depends_on": ["source", "double"],
         "inputs": {"a": "$task.source.value", "b": "$task.double.value"}, "parameters": {"offset": 1}, "outputs": ["value"],
         "gate": "analytical"},
    ]
    return {"schema_version": "0.1.0", "id": "aipe.workflow.self-test", "name": "self-test", "description": "built-in three-task graph",
            "engineering_state": {"schema_version": "0.1.0"}, "tasks": tasks + (extra or [])}


def run_self_test(out: Callable[[str], None] = print) -> int:
    from .artifacts.store import ArtifactStore
    from .cli import DEFINITIONS_DIR, _load_spec, _workflow_path
    from .comparison import compare_runs
    from .engine.graph import TaskGraph, load_workflow_definition, parse_workflow_definition, validate_definition_schema
    from .engine.runner import WorkflowRunner
    from .engineering_state.state import build_initial_state, find_core_dir, state_sha256
    from .verification.gates import build_ledger

    results: list[tuple[bool, str, str, Any, str]] = []

    def check(kind: str, name: str, got: Any, expected: Any, why: str = "") -> None:
        ok = got == expected
        results.append((ok, kind, name, got, why))
        shown = json.dumps(got, default=str)
        out(f"{'ok  ' if ok else 'FAIL'} [{kind}] {name}: {shown if len(shown) <= 110 else shown[:107] + '...'}"
            + (f" - {why}" if why else "") + ("" if ok else f"  (expected {json.dumps(expected, default=str)})"))

    out(f"AIPE-Workflows {__version__} self-test (engine only; no specialist package, no external tool, no checkout)")
    tmp = Path(tempfile.mkdtemp(prefix="aipe-workflows-selftest-"))
    try:
        # ---- what the installation carries
        from jsonschema import Draft202012Validator

        schema_dir = Path(__file__).resolve().parent / "schemas"
        schemas = sorted(p.name for p in schema_dir.glob("*.json"))
        for name in schemas:
            Draft202012Validator.check_schema(json.loads((schema_dir / name).read_text(encoding="utf-8")))
        check("independent", "packaged schemas are valid JSON Schema 2020-12", schemas,
              ["dab-extension.schema.json", "workflow-definition.schema.json"], "checked with jsonschema's own meta-schema")
        definition_path = _workflow_path({"workflow": "aipe.workflow.converter-dab"}, None)
        raw = yaml.safe_load(definition_path.read_text(encoding="utf-8"))
        check("independent", "packaged DAB workflow definition validates against the packaged schema", validate_definition_schema(raw), [])
        definition = load_workflow_definition(definition_path)
        graph = TaskGraph(definition)
        position = {task_id: i for i, task_id in enumerate(graph.order)}
        check("independent", "DAB task graph: tasks, and every task ordered after all it depends on",
              [len(definition.tasks), all(position[d] < position[t.id] for t in definition.tasks for d in t.depends_on)], [14, True],
              "the definition names fourteen tasks; the order property is the definition of a topological order")
        spec = _load_spec(str(DEFINITIONS_DIR / "converter_dab" / "example-specification.yaml"))
        check("independent", "packaged example specification: rated point (W, V in, V out, Hz)",
              [spec["requirements"][k] for k in ("nominal_power_W", "input_voltage_V", "output_voltage_V", "switching_frequency_Hz")],
              [10000, 800, 400, 100000], "the 10 kW, 800 V to 400 V, 100 kHz benchmark")
        state = build_initial_state(spec, "2026-01-01T00:00:00Z")
        check("regression", "initial Engineering State built from it: digest", state_sha256(state)[:16], EXAMPLE_STATE_SHA16)

        # ---- a small graph, executed, interrupted and resumed
        definition3 = parse_workflow_definition(_graph())
        run_dir = tmp / "run"
        environment = {"created_at": "2026-01-01T00:00:00Z", "tools": {}}
        (tmp / "run").mkdir()
        runner = WorkflowRunner(definition3, {"schema_version": "0.1.0", "value": 5}, run_dir, environment)
        plan = runner.plan()
        check("independent", "built-in graph: planned order and blockers", [plan["order"], [t["blockers"] for t in plan["tasks"]]],
              [["source", "double", "add"], [[], [], []]])
        (run_dir / "interrupt.flag").write_text("x", encoding="utf-8")
        first = runner.run()
        check("independent", "interrupted run: status and task statuses", [first.status, {k: v.status for k, v in first.tasks.items()}],
              ["failed", {"source": "completed", "double": "completed", "add": "failed"}], "the third task raised; the first two are checkpointed")
        check("independent", "gate ledger with a failed task", {g: s.status for g, s in build_ledger(run_dir).gates.items() if s.checks},
              {"software": "pass", "analytical": "fail"}, "a failing task makes its gate fail and leaves the other gate alone")
        (run_dir / "interrupt.flag").unlink()
        second = WorkflowRunner(definition3, {"schema_version": "0.1.0", "value": 5}, run_dir, environment).run()
        check("independent", "resumed run: status and task statuses", [second.status, {k: v.status for k, v in second.tasks.items()}],
              ["completed", {"source": "reused", "double": "reused", "add": "completed"}], "only the interrupted task is executed again")
        outputs = {t: json.loads((run_dir / "tasks" / t / "envelope.json").read_text(encoding="utf-8"))["outputs"]["value"]
                   for t in ("source", "double", "add")}
        check("independent", "results of the three tasks", outputs, {"source": 5, "double": 10, "add": 16}, "5; 2 x 5; 5 + 10 + 1")
        check("independent", "gate ledger after completion", {g: s.status for g, s in build_ledger(run_dir).gates.items() if s.checks},
              {"software": "pass", "analytical": "pass"})

        # ---- records: artifact hashes, portability
        store = ArtifactStore(run_dir / "artifacts")
        check("independent", "artifact index: recorded SHA-256 of the known file", [e["sha256"] for e in store.index], [ARTIFACT_SHA256],
              "SHA-256 of the fixed 34 bytes, computed outside this package")
        check("independent", "artifact verification on an untouched run", store.verify(), [])
        (run_dir / "tasks" / "source" / "artifact.txt").write_text(ARTIFACT_TEXT + "changed", encoding="utf-8")
        check("independent", "artifact verification after the file was changed", ArtifactStore(run_dir / "artifacts").verify(),
              ["hash mismatch: tasks/source/artifact.txt"], "the check can fail: a changed artifact is detected")
        (run_dir / "tasks" / "source" / "artifact.txt").write_bytes(ARTIFACT_TEXT.encode("utf-8"))
        engine_files = [run_dir / "run.json", run_dir / "plan.json", *sorted(run_dir.glob("tasks/*/envelope.json"))]
        check("independent", "engine records name the run directory nowhere", [str(tmp) in p.read_text(encoding="utf-8") for p in engine_files],
              [False] * len(engine_files), "paths are stored relative to the run directory")
        moved = tmp / "moved"
        shutil.copytree(run_dir, moved)
        third = WorkflowRunner(definition3, {"schema_version": "0.1.0", "value": 5}, moved, environment).run()
        check("independent", "a copy of the run in another directory resumes from its checkpoints",
              {k: v.status for k, v in third.tasks.items()}, {"source": "reused", "double": "reused", "add": "reused"})

        # ---- what invalidates a checkpoint
        changed = WorkflowRunner(definition3, {"schema_version": "0.1.0", "value": 7}, moved, environment).run()
        check("independent", "after the specification value changed from 5 to 7: statuses and result",
              [{k: v.status for k, v in changed.tasks.items()},
               json.loads((moved / "tasks" / "add" / "envelope.json").read_text(encoding="utf-8"))["outputs"]["value"]],
              [{"source": "completed", "double": "completed", "add": "completed"}, 22], "everything downstream is recomputed; 7 + 14 + 1")

        # ---- tasks that cannot run, and tasks that break their promise
        extra = [{"id": "absent-tool", "capability": "self-test", "adapter": f"{HERE}:UnavailableTask", "depends_on": ["add"],
                  "gate": "field_simulation"},
                 {"id": "after-absent", "capability": "self-test", "adapter": f"{HERE}:DoubleTask", "depends_on": ["add", "absent-tool"],
                  "inputs": {"value": "$task.add.value"}, "gate": "field_simulation"}]
        blocked_dir = tmp / "blocked"
        blocked = WorkflowRunner(parse_workflow_definition(_graph(extra)), {"schema_version": "0.1.0", "value": 5}, blocked_dir, environment).run()
        check("independent", "a task whose tool is absent: run status, its status, its dependant's status, envelope written",
              [blocked.status, blocked.tasks["absent-tool"].status, blocked.tasks["after-absent"].status,
               (blocked_dir / "tasks" / "absent-tool" / "envelope.json").exists()],
              ["completed_with_blocked", "blocked", "blocked", False], "not executed is reported as not executed, with no result")
        check("independent", "gate of the tasks that did not run", build_ledger(blocked_dir).gates["field_simulation"].status, "blocked",
              "a gate whose tasks did not run is never shown as passed")
        forget = [{"id": "forgetful", "capability": "self-test", "adapter": f"{HERE}:ForgetfulTask", "depends_on": ["add"],
                   "outputs": ["promised"], "gate": "software"}]
        forgetful = WorkflowRunner(parse_workflow_definition(_graph(forget)), {"schema_version": "0.1.0", "value": 5}, tmp / "forgetful", environment).run()
        check("independent", "a task that omits an output it declares", [forgetful.status, forgetful.tasks["forgetful"].status],
              ["failed", "failed"], "a declared output is a promise to the tasks downstream")

        # ---- comparison of two runs
        same = compare_runs(run_dir, tmp / "blocked")["summary"]
        check("independent", "comparison of two runs of the same graph: values differing", same["values_differing"], 0)
        differ = compare_runs(run_dir, moved)["summary"]
        check("independent", "comparison with the run whose input was 7: values differing, largest relative difference",
              [differ["values_differing"], round(differ["max_rel_diff"], 6)], [3, round(2 / 7, 6)],
              "5 against 7, 10 against 14, 16 against 22; the largest is (7 - 5) / 7")
        core = find_core_dir(start=tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [r for r in results if not r[0]]
    out("")
    if failed:
        out(f"FAIL: {len(failed)} of {len(results)} checks failed: " + "; ".join(r[2] for r in failed))
        return 1
    independent = sum(1 for r in results if r[1] == "independent")
    out(f"PASS: {len(results)} checks ({independent} independent, {len(results) - independent} regression).")
    out("Shown: the packaged workflow definition, schemas and example specification are present and valid; a built-in three-task "
        "graph is planned, executed, interrupted and resumed from its checkpoints with the hand-worked results; artifact hashes are "
        "recorded and a changed artifact is detected; a failed task fails its gate; a task that cannot run is reported as not "
        "executed and its gate is not passed; a changed input recomputes everything downstream; two runs are compared value by value.")
    out("NOT shown: no specialist capability was called (no electrical, thermal, magnetics, semiconductor, simulation, field, CAD or "
        "PCB package) and no circuit, field, CAD or PCB tool ran. Nothing here establishes any result of the 10 kW DAB workflow; that "
        "is what this repository's CI run and docs/reproducibility.md are for. "
        + ("Engineering State validation against AIPE-Core was not exercised: no AIPE-Core checkout was found."
           if core is None else "Engineering State validation against AIPE-Core was not exercised by this self-test."))
    return 0
