"""Unit tests for the workflow engine: graph, bindings, envelope, state proposals, checkpoints."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aipe_workflows.engine.envelope import ExecutionEnvelope, envelope_hash, now_iso
from aipe_workflows.engine.graph import TaskGraph, WorkflowDefinitionError, parse_workflow_definition
from aipe_workflows.engine.runner import RunState, TaskAdapter, TaskContext, WorkflowRunner, resolve_binding
from aipe_workflows.reporting.report import build_report
from aipe_workflows.verification.gates import build_ledger
from aipe_workflows.engineering_state.state import StateError, apply_proposal, build_initial_state, find_core_dir, state_sha256, validate_state

ROOT = Path(__file__).resolve().parents[1]
SPEC = {
    "schema_version": "0.1.0", "workflow": "aipe.workflow.test", "state_id": "aipe.test.state",
    "project": {"id": "project.test", "name": "Test", "purpose": "example"},
    "requirements": {"nominal_power_W": 10000, "input_voltage_V": 800, "output_voltage_V": 400, "switching_frequency_Hz": 100000},
    "converter": {"turns_ratio_np_ns": 2.0, "series_inductance_H": 35e-6, "phase_shift_deg": 22.5},
    "environment": {"ambient_temperature_K": 313.15},
    "constraints": [{"id": "input-range", "description": "700 to 800 V", "basis": "source: TIDUES0"}],
}


def definition(tasks):
    return parse_workflow_definition({"schema_version": "0.1.0", "id": "aipe.workflow.test", "name": "t", "description": "d",
                                      "engineering_state": {"schema_version": "0.1.0"}, "tasks": tasks})


def task(tid, deps=(), **extra):
    base = {"id": tid, "capability": "cap-" + tid, "adapter": "tests.test_engine:EchoAdapter", "depends_on": list(deps), "gate": "software"}
    base.update(extra)
    return base


def _calls(run_dir: Path) -> list[str]:
    """Execution log shared between the test and the adapter (the engine imports adapters by module path,
    which may yield a second copy of this module, so class attributes cannot be used as a shared record)."""
    log = run_dir / "calls.log"
    return log.read_text(encoding="utf-8").split() if log.is_file() else []


class EchoAdapter(TaskAdapter):
    id = "test.echo"
    version = "1.0"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        with open(ctx.run_dir / "calls.log", "a", encoding="utf-8") as handle:
            handle.write(ctx.task.id + "\n")
        value = ctx.inputs.get("value", 0)
        return ExecutionEnvelope(task_id=ctx.task.id, task_version="1", capability_id="aipe.test", tool={"id": "tool.echo", "version": "1"},
                                 status="completed", started_at=now_iso(), finished_at=now_iso(), source_state_id=ctx.state.get("id", ""),
                                 source_state_sha256=ctx.state_sha256, inputs=dict(ctx.inputs), outputs={"value": value + 1, "doubled": 2 * (value + 1)},
                                 gate="software")


class FailingAdapter(TaskAdapter):
    id = "test.fail"
    version = "1.0"

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        raise RuntimeError("boom")


class BlockedAdapter(TaskAdapter):
    id = "test.blocked"
    version = "1.0"

    def requirements(self, environment):
        return ["tool missing"]

    def execute(self, ctx):  # pragma: no cover
        raise AssertionError("must not run")


# ------------------------------------------------------------------ graph

def test_topological_order_and_levels():
    d = definition([task("c", ["a", "b"]), task("a"), task("b", ["a"])])
    g = TaskGraph(d)
    assert g.order == ["a", "b", "c"]
    assert g.levels() == [["a"], ["b"], ["c"]]
    assert g.downstream("a") == {"b", "c"} and g.upstream("c") == {"a", "b"}


def test_cycle_unknown_dependency_and_binding_errors():
    with pytest.raises(WorkflowDefinitionError, match="cycle"):
        definition([task("a", ["b"]), task("b", ["a"])])
    with pytest.raises(WorkflowDefinitionError, match="unknown task"):
        definition([task("a", ["zzz"])])
    with pytest.raises(WorkflowDefinitionError, match="not in depends_on"):
        definition([task("a"), task("b", inputs={"x": "$task.a.value"})])
    with pytest.raises(WorkflowDefinitionError, match="invalid binding|schema violation"):
        definition([task("a", inputs={"x": "$nonsense.y"})])
    with pytest.raises(WorkflowDefinitionError, match="unknown gate|schema violation"):
        definition([task("a", gate="magic")])
    with pytest.raises(WorkflowDefinitionError, match="schema_version"):
        parse_workflow_definition({"schema_version": "9", "id": "aipe.x", "name": "n", "description": "d", "tasks": []})


def test_resolve_bindings():
    outputs = {"a": {"value": 3, "nested": {"k": [10, 20]}}}
    assert resolve_binding("$spec.requirements.input_voltage_V", SPEC, {}, {}, outputs) == 800
    assert resolve_binding("$task.a.value", SPEC, {}, {}, outputs) == 3
    assert resolve_binding("$task.a", SPEC, {}, {}, outputs) == outputs["a"]
    assert resolve_binding("$task.a.nested.k.1", SPEC, {}, {}, outputs) == 20
    assert resolve_binding(42, SPEC, {}, {}, outputs) == 42
    with pytest.raises(KeyError):
        resolve_binding("$task.a.missing", SPEC, {}, {}, outputs)


# --------------------------------------------------------------- envelope

def test_envelope_hash_and_status():
    h1 = envelope_hash({"a": 1}, {"m": 1}, {"t": 1}, {})
    assert h1 == envelope_hash({"a": 1}, {"m": 1}, {"t": 1}, {}) and h1 != envelope_hash({"a": 2}, {"m": 1}, {"t": 1}, {})
    with pytest.raises(ValueError):
        ExecutionEnvelope(task_id="t", task_version="1", capability_id="c", tool={}, status="weird", started_at="", finished_at="",
                          source_state_id="", source_state_sha256="")
    env = ExecutionEnvelope(task_id="t", task_version="1", capability_id="c", tool={}, status="completed", started_at="", finished_at="",
                            source_state_id="", source_state_sha256="")
    assert env.ok
    env.add_error("x", "bad")
    assert not env.ok and ExecutionEnvelope.from_dict(env.to_dict()).diagnostics[0].code == "x"


# ------------------------------------------------------------------ state

@pytest.fixture
def core_dir():
    core = find_core_dir(start=ROOT)
    if core is None:
        pytest.skip("AIPE-Core checkout not available")
    return core


def test_initial_state_is_core_valid(core_dir):
    state = build_initial_state(SPEC, "2026-10-21T12:00:00Z")
    assert validate_state(state, core_dir) == []
    assert state["requirements"]["constraints"][0]["evidence_refs"] == ["evidence.specification", "evidence.reference-designs"]
    assert state["thermal"]["ambient_temperature"] == {"value": 313.15, "unit": "K"}


def test_apply_proposal_rules(core_dir):
    state = build_initial_state(SPEC, "2026-10-21T12:00:00Z")
    evidence = {"id": "evidence.test-analytic", "kind": "analytical", "description": "d",
                "source": {"type": "repository", "reference": "https://example.com/x"},
                "provenance": {"created_at": "2026-10-21T12:00:00Z", "activity": "a", "inputs": ["evidence.specification"],
                               "tool": {"id": "tool.test", "version": "1"}}, "artifacts": [], "review_status": "unreviewed"}
    proposal = {"evidence": [evidence],
                "set": [{"path": "control", "value": {"strategy": "sps", "phase_shift": {"value": 0.39, "unit": "rad"}, "evidence_refs": ["evidence.test-analytic"]}}],
                "append": [{"path": "magnetics", "value": {"id": "magnetics.l", "role": "r", "kind": "inductor", "design_status": "candidate",
                                                            "inductance": {"value": 35e-6, "unit": "H"}, "evidence_refs": ["evidence.test-analytic"]}}],
                "extensions": {"aipe.test": {"k": 1}}, "status": {"architecture_stage": "candidate"}}
    new = apply_proposal(state, proposal)
    assert validate_state(new, core_dir) == []
    assert len(state["evidence"]) == 2 and len(new["evidence"]) == 3  # input untouched, evidence preserved
    assert new["architecture"]["stage"] == "candidate" and new["extensions"]["aipe.test"] == {"k": 1}
    with pytest.raises(StateError, match="already exists"):
        apply_proposal(new, {"evidence": [evidence]})
    with pytest.raises(StateError, match="unknown evidence"):
        apply_proposal(state, {"set": [{"path": "control", "value": {"evidence_refs": ["evidence.nope"]}}]})
    with pytest.raises(StateError, match="namespaced"):
        apply_proposal(state, {"extensions": {"plain": {}}})
    with pytest.raises(StateError, match="already exists"):
        apply_proposal(new, {"append": [{"path": "magnetics", "value": {"id": "magnetics.l", "role": "r", "kind": "inductor", "design_status": "candidate", "evidence_refs": ["evidence.test-analytic"]}}]})
    assert state_sha256(state) != state_sha256(new)


# ----------------------------------------------------------------- runner

def _runner(tmp_path, tasks, env=None):
    d = definition(tasks)
    return WorkflowRunner(d, SPEC, tmp_path / "run", env or {"tools": {}}, registry={"capabilities": []}, core_dir=None,
                          initial_state={"id": "aipe.test.state", "evidence": []})


def test_runner_executes_in_order_reuses_checkpoints_and_reruns_downstream(tmp_path):
    tasks = [task("a", inputs={"value": "$spec.converter.turns_ratio_np_ns"}), task("b", ["a"], inputs={"value": "$task.a.value"}),
             task("c", ["b"], inputs={"value": "$task.b.doubled"})]
    runner = _runner(tmp_path, tasks)
    run_dir = tmp_path / "run"
    state = runner.run()
    assert state.status == "completed" and _calls(run_dir) == ["a", "b", "c"]
    outputs = json.loads(Path(state.tasks["c"].envelope_path).read_text())["outputs"]
    assert outputs["value"] == 2 * (2.0 + 1 + 1) + 1
    # Second run: everything reused.
    (run_dir / "calls.log").unlink()
    runner2 = WorkflowRunner(runner.definition, SPEC, run_dir, {"tools": {}}, registry={"capabilities": []})
    state2 = runner2.run()
    assert _calls(run_dir) == [] and all(r.status == "reused" for r in state2.tasks.values())
    # Force re-run of b: c must re-run too (stale downstream results are never reused).
    runner3 = WorkflowRunner(runner.definition, SPEC, run_dir, {"tools": {}}, registry={"capabilities": []})
    runner3.state.tasks["b"].input_hash = "changed"
    state3 = runner3.run()
    assert _calls(run_dir) == ["b", "c"] and state3.tasks["a"].status == "reused"
    assert (tmp_path / "run" / "run.json").is_file() and (tmp_path / "run" / "tasks" / "c" / "envelope.json").is_file()


def test_failed_task_blocks_downstream_and_blocked_requirements(tmp_path):
    tasks = [task("a"), {**task("f", ["a"]), "adapter": "tests.test_engine:FailingAdapter"}, task("c", ["f"]),
             {**task("blk"), "adapter": "tests.test_engine:BlockedAdapter"}, task("d", ["blk"])]
    state = _runner(tmp_path, tasks).run()
    assert state.status == "failed"
    assert state.tasks["f"].status == "failed" and "boom" in state.tasks["f"].message
    assert state.tasks["c"].status == "blocked" and state.tasks["blk"].status == "blocked" and state.tasks["d"].status == "blocked"
    assert state.tasks["a"].status == "completed"


def test_failed_optional_task_does_not_fail_the_run(tmp_path):
    tasks = [task("a"), {**task("opt", ["a"]), "adapter": "tests.test_engine:FailingAdapter", "optional": True}, task("c", ["a"])]
    state = _runner(tmp_path, tasks).run()
    assert state.status == "completed_with_failed_optional"
    assert state.tasks["opt"].status == "failed" and state.tasks["c"].status == "completed" and state.tasks["a"].status == "completed"


def test_plan_reports_blockers_and_registry(tmp_path):
    d = definition([{**task("blk"), "adapter": "tests.test_engine:BlockedAdapter", "tools": ["ngspice"]}])
    runner = WorkflowRunner(d, SPEC, tmp_path / "run", {"tools": {"ngspice": {"found": False}}},
                            registry={"capabilities": [{"id": "aipe.x", "capabilities": ["cap-blk"], "maturity": "prototype", "status": "active",
                                                        "validation": {"status": "tested"}, "repository": "https://github.com/x/y"}]})
    plan = runner.plan()
    t = plan["tasks"][0]
    assert t["registry"]["id"] == "aipe.x" and not t["runnable"]
    assert any("tool missing" in b for b in t["blockers"]) and any("ngspice" in b for b in t["blockers"])


def test_workflow_schema_and_dab_extension_contract():
    from aipe_workflows.engine.graph import validate_definition_schema
    from aipe_workflows.engineering_state.state import validate_dab_extension
    good = {"schema_version": "0.1.0", "id": "aipe.workflow.x", "name": "n", "description": "d",
            "tasks": [{"id": "a", "capability": "cap-a", "adapter": "m:C"}]}
    assert validate_definition_schema(good) == []
    bad = dict(good, tasks=[{"id": "A", "capability": "cap", "adapter": "noclass"}])
    assert validate_definition_schema(bad)
    with pytest.raises(WorkflowDefinitionError, match="schema violation"):
        parse_workflow_definition(bad)
    assert validate_dab_extension({"analytic_sps": {"model": "m", "inputs": {}, "derived": {}, "assumptions": []}}) == []
    assert validate_dab_extension({"simulation_x": {"run_dir": "r"}})  # missing required keys
    assert validate_dab_extension({"unexpected": {}})


def test_shipped_dab_workflow_and_results_satisfy_the_contracts():
    from aipe_workflows.engine.graph import load_workflow_definition
    from aipe_workflows.engineering_state.state import validate_dab_extension
    definition = load_workflow_definition(ROOT / "src" / "aipe_workflows" / "definitions" / "converter_dab" / "workflow.yaml")
    assert [t.id for t in definition.tasks][:3] == ["requirements", "analytic-sps", "circuit-sim-level1"]
    final = ROOT / "examples" / "dab-10kw" / "results" / "engineering-state-final.json"
    if final.is_file():
        state = json.loads(final.read_text(encoding="utf-8"))
        assert validate_dab_extension(state["extensions"]["aipe.workflows.dab"]) == []


def test_iteration_helpers_apply_changes_and_parse():
    from aipe_workflows.optimisation.iterate import apply_changes, parse_change
    spec = {"converter": {"turns_ratio_np_ns": 2.0, "phase_shift_deg": 22.5}, "requirements": {"nominal_power_W": 10000}}
    changes = dict(parse_change(c) for c in ["converter.turns_ratio_np_ns=2.1", "converter.phase_shift_deg=null", "requirements.note=hello"])
    new = apply_changes(spec, changes)
    assert new["converter"] == {"turns_ratio_np_ns": 2.1}  # null removes the key
    assert new["requirements"]["note"] == "hello" and spec["converter"]["phase_shift_deg"] == 22.5  # input untouched
    with pytest.raises(ValueError):
        parse_change("no-equals-sign")


def test_iteration_reruns_changed_inputs_and_records_decision(tmp_path):
    from aipe_workflows.optimisation.iterate import iterate_run
    tasks = [task("a", inputs={"value": "$spec.converter.turns_ratio_np_ns"}), task("b", ["a"], inputs={"value": "$task.a.value"})]
    runner = _runner(tmp_path, tasks)
    runner.run()
    parent = tmp_path / "run"

    def factory(spec, child_dir, child_id):
        child = WorkflowRunner(runner.definition, spec, child_dir, {"tools": {}}, registry={"capabilities": []}, run_id=child_id)
        return child.run()

    def decide(state, comparison, spec):
        return ("accepted" if state.status == "completed" else "rejected"), ["test rule"]

    record = iterate_run(parent, {"converter.turns_ratio_np_ns": 3.0}, "test change", factory, decide=decide)
    assert record.status == "accepted" and set(record.tasks_rerun) == {"a", "b"} and record.tasks_reused == []
    child = Path(record.child_run)
    assert json.loads((child / "specification.json").read_text())["converter"]["turns_ratio_np_ns"] == 3.0
    assert (child / "iteration.json").is_file() and (parent / "iterations.json").is_file()
    outputs = json.loads((child / "tasks" / "b" / "envelope.json").read_text())["outputs"]
    assert outputs["value"] == 3.0 + 1 + 1
    # An unchanged iteration reuses every checkpoint.
    record2 = iterate_run(parent, {}, "no change", factory, decide=decide)
    assert record2.tasks_rerun == [] and set(record2.tasks_reused) == {"a", "b"}


# ------------------------------------------------------- portability of runs

class PathEmittingAdapter(TaskAdapter):
    """Writes a file and reports its absolute path, as the specialist adapters do."""

    id = "test.path-emitter"

    def execute(self, ctx):
        out = ctx.task_dir / "result.txt"
        out.write_text("42", encoding="utf-8")
        return ExecutionEnvelope(task_id=ctx.task.id, task_version="1", capability_id=ctx.task.capability, tool={"id": "t", "version": "1"},
                                 source_state_id="", source_state_sha256="", status="completed", started_at=now_iso(), finished_at=now_iso(), gate="analytical",
                                 outputs={"result_path": str(out.resolve()), "note": f"read from file://{out.resolve().as_posix()} today"})


class PathReadingAdapter(TaskAdapter):
    id = "test.path-reader"

    def execute(self, ctx):
        value = Path(ctx.inputs["path"]).read_text(encoding="utf-8")
        return ExecutionEnvelope(task_id=ctx.task.id, task_version="1", capability_id=ctx.task.capability, tool={"id": "t", "version": "1"},
                                 source_state_id="", source_state_sha256="", status="completed", started_at=now_iso(), finished_at=now_iso(), gate=ctx.task.gate, outputs={"value": value})


class NeverRunnableAdapter(TaskAdapter):
    id = "test.never-runnable"

    def requirements(self, environment):
        return ["tool imaginary-solver not found"]


def _portable_definition():
    return definition([
        {"id": "write", "capability": "c", "adapter": "tests.test_engine:PathEmittingAdapter", "gate": "analytical"},
        {"id": "read", "capability": "c", "adapter": "tests.test_engine:PathReadingAdapter", "depends_on": ["write"],
         "inputs": {"path": "$task.write.result_path"}, "gate": "analytical"},
        {"id": "fem", "capability": "c", "adapter": "tests.test_engine:NeverRunnableAdapter", "depends_on": ["read"], "gate": "field_simulation"},
        {"id": "after-fem", "capability": "c", "adapter": "tests.test_engine:PathReadingAdapter", "depends_on": ["write", "fem"],
         "inputs": {"path": "$task.write.result_path"}, "gate": "field_simulation"},
    ])


def test_run_records_are_relative_to_the_run_directory_and_survive_a_move(tmp_path):
    run_dir = tmp_path / "somewhere" / "run-a"
    state = WorkflowRunner(_portable_definition(), {"schema_version": "0.1.0"}, run_dir, {"tools": {}}).run()
    assert state.tasks["read"].status == "completed"
    # Nothing the engine wrote names the machine-specific location of the run.
    for path in [run_dir / "run.json", *run_dir.glob("tasks/*/envelope.json")]:
        assert str(tmp_path) not in path.read_text(encoding="utf-8"), path
    raw = json.loads((run_dir / "run.json").read_text())
    assert raw["run_dir"] == "." and raw["tasks"]["write"]["envelope_path"] == "tasks/write/envelope.json"
    outputs = json.loads((run_dir / "tasks" / "write" / "envelope.json").read_text())["outputs"]
    assert outputs["result_path"] == "${RUN_DIR}/tasks/write/result.txt"
    assert outputs["note"] == "read from ${RUN_DIR}/tasks/write/result.txt today"
    # Moved elsewhere, the run still loads, verifies and resumes from its checkpoints; a forced re-run reads the moved file.
    moved = tmp_path / "elsewhere" / "run-b"
    moved.parent.mkdir()
    run_dir.rename(moved)
    assert Path(RunState.load(moved).tasks["write"].envelope_path).is_file()
    assert build_ledger(moved).gates["analytical"].status == "pass"
    resuming = WorkflowRunner(_portable_definition(), {"schema_version": "0.1.0"}, moved, {"tools": {}})
    resuming.plan()
    assert str(tmp_path) not in (moved / "plan.json").read_text(encoding="utf-8")  # the plan of a resumed run names earlier checkpoints
    resumed = resuming.run()
    assert resumed.tasks["write"].status == "reused" and resumed.tasks["read"].status == "reused"
    forced = WorkflowRunner(_portable_definition(), {"schema_version": "0.1.0"}, moved, {"tools": {}}).run(only={"read"}, force=True)
    assert forced.tasks["read"].status == "completed"


def test_run_json_written_before_0_2_0_with_foreign_absolute_paths_is_still_readable(tmp_path):
    run_dir = tmp_path / "run"
    WorkflowRunner(_portable_definition(), {"schema_version": "0.1.0"}, run_dir, {"tools": {}}).run()
    raw = json.loads((run_dir / "run.json").read_text())
    raw["run_dir"] = "D:/Cursor Workspace/runs/old"
    for record in raw["tasks"].values():
        if record["envelope_path"]:
            record["envelope_path"] = "D:\\Cursor Workspace\\runs\\old\\" + record["envelope_path"].replace("/", "\\")
    (run_dir / "run.json").write_text(json.dumps(raw))
    loaded = RunState.load(run_dir)
    assert Path(loaded.tasks["write"].envelope_path) == run_dir / "tasks" / "write" / "envelope.json"
    assert build_ledger(run_dir).gates["analytical"].status == "pass"


def test_tasks_that_cannot_run_are_reported_as_not_executed_never_as_passed(tmp_path):
    run_dir = tmp_path / "run"
    environment = {"tools": {}, "platform": {"system": "Linux", "release": "x", "machine": "x86_64"}, "python": {"version": "3.11"}}
    state = WorkflowRunner(_portable_definition(), {"schema_version": "0.1.0"}, run_dir, environment).run()
    assert state.status == "completed_with_blocked"
    assert state.tasks["fem"].status == "blocked" and "imaginary-solver" in state.tasks["fem"].message
    assert state.tasks["after-fem"].status == "blocked" and "fem" in state.tasks["after-fem"].message
    assert not (run_dir / "tasks" / "fem" / "envelope.json").exists()
    ledger = build_ledger(run_dir)
    assert ledger.gates["analytical"].status == "pass"
    assert ledger.gates["field_simulation"].status == "blocked"
    report = json.loads(Path(build_report(run_dir)["json"]).read_text())
    assert {i["task"] for i in report["blocked_items"]} == {"fem", "after-fem"}
    assert "2 of 4 tasks executed" in (run_dir / "report" / "report.md").read_text()


def test_adapter_that_cannot_be_imported_fails_the_task_instead_of_crashing_the_run(tmp_path):
    broken = definition([{"id": "a", "capability": "c", "adapter": "no.such.module:Adapter", "gate": "analytical"}])
    state = WorkflowRunner(broken, {"schema_version": "0.1.0"}, tmp_path / "run", {"tools": {}}).run()
    assert state.status == "failed" and "adapter unavailable" in state.tasks["a"].message
    assert json.loads((tmp_path / "run" / "run.json").read_text())["status"] == "failed"


def test_completed_task_that_omits_a_declared_output_fails(tmp_path):
    tasks = [task("a", outputs=["value", "promised_but_absent"])]
    state = WorkflowRunner(definition(tasks), {"schema_version": "0.1.0"}, tmp_path / "run", {"tools": {}}).run()
    assert state.status == "failed" and "promised_but_absent" in state.tasks["a"].message
    # Undeclared extra outputs are allowed: the declaration is a minimum, not a whitelist.
    ok = WorkflowRunner(definition([task("a", outputs=["value"])]), {"schema_version": "0.1.0"}, tmp_path / "run2", {"tools": {}}).run()
    assert ok.status == "completed"


# ---------------------------------------------- what invalidates a checkpoint

class VersionedAdapter(EchoAdapter):
    """Stands for an adapter that calls an installed specialist package."""

    id = "test.versioned"
    distributions = ("specialist-package",)


def _versioned_run(tmp_path, monkeypatch, package_version, tool_version="42", created_at="2026-11-28T10:00:00Z"):
    import aipe_workflows.engine.runner as runner_module

    monkeypatch.setattr(runner_module, "installed_version", lambda name: package_version if name == "specialist-package" else "0.0.0")
    tasks = [task("a", adapter="tests.test_engine:VersionedAdapter", tools=["solver"]),
             task("b", ("a",), inputs={"value": "$task.a.value"})]
    environment = {"created_at": created_at, "tools": {"solver": {"found": True, "version": tool_version}}}
    return WorkflowRunner(definition(tasks), {"schema_version": "0.1.0"}, tmp_path / "run", environment).run()


def test_checkpoint_is_reused_only_while_package_and_tool_versions_are_unchanged(tmp_path, monkeypatch):
    first = _versioned_run(tmp_path, monkeypatch, "1.0.0")
    assert first.tasks["a"].dependency_versions == {"aipe-workflows": "0.0.0", "specialist-package": "1.0.0", "tool:solver": "42"}
    same = _versioned_run(tmp_path, monkeypatch, "1.0.0")
    assert (same.tasks["a"].status, same.tasks["b"].status) == ("reused", "reused")
    # Upgrading the package the adapter calls re-executes the task and everything downstream of it.
    upgraded = _versioned_run(tmp_path, monkeypatch, "1.1.0")
    assert (upgraded.tasks["a"].status, upgraded.tasks["b"].status) == ("completed", "completed")
    assert upgraded.tasks["a"].dependency_versions["specialist-package"] == "1.1.0"
    # So does another version of an external tool the task names (for example ngspice 42 -> 47).
    other_solver = _versioned_run(tmp_path, monkeypatch, "1.1.0", tool_version="47")
    assert (other_solver.tasks["a"].status, other_solver.tasks["b"].status) == ("completed", "completed")
    assert _calls(tmp_path / "run") == ["a", "b", "a", "b", "a", "b"]


def test_environment_manifest_is_refreshed_on_resume_and_the_earlier_one_is_kept(tmp_path, monkeypatch):
    _versioned_run(tmp_path, monkeypatch, "1.0.0", created_at="2026-11-28T10:00:00Z")
    _versioned_run(tmp_path, monkeypatch, "1.0.0", tool_version="47", created_at="2026-11-29T09:00:00Z")
    run_dir = tmp_path / "run"
    current = json.loads((run_dir / "environment.json").read_text())
    assert current["created_at"] == "2026-11-29T09:00:00Z" and current["tools"]["solver"]["version"] == "47"
    kept = json.loads((run_dir / "environment-history" / "environment-2026-11-28T100000Z.json").read_text())
    assert kept["tools"]["solver"]["version"] == "42"


def test_a_tool_installed_after_the_run_was_created_unblocks_its_task_on_resume(tmp_path):
    tasks = [task("a", tools=["solver"])]
    missing = {"created_at": "2026-11-28T10:00:00Z", "tools": {}}
    present = {"created_at": "2026-11-28T11:00:00Z", "tools": {"solver": {"found": True, "version": "1"}}}
    runner = WorkflowRunner(definition(tasks), {"schema_version": "0.1.0"}, tmp_path / "run", missing)
    assert runner.plan()["tasks"][0]["blockers"] == ["tool solver not found"]
    resumed = WorkflowRunner(definition(tasks), {"schema_version": "0.1.0"}, tmp_path / "run", present)
    assert resumed.plan()["tasks"][0]["blockers"] == []


def test_every_specialist_adapter_declares_what_determines_its_result():
    from aipe_workflows.engine.graph import load_workflow_definition
    from aipe_workflows.engine.runner import load_adapter

    shipped = load_workflow_definition(ROOT / "src" / "aipe_workflows" / "definitions" / "converter_dab" / "workflow.yaml")
    for spec in shipped.tasks:
        if spec.id == "requirements":
            continue  # builds the initial state from the specification with the engine's own code
        versions = load_adapter(spec.adapter).dependency_versions({})
        assert set(versions) - {"aipe-workflows"}, f"{spec.id}: adapter {spec.adapter} names no package or checkout in its input hash"


def test_shipped_workflow_definition_is_found_by_id_without_a_source_checkout():
    from aipe_workflows.cli import DEFINITIONS_DIR, _workflow_path

    path = _workflow_path({"workflow": "aipe.workflow.converter-dab"}, None)
    assert path.parent.parent == DEFINITIONS_DIR and path.is_file()
    with pytest.raises(SystemExit, match="shipped"):
        _workflow_path({"workflow": "aipe.workflow.unknown"}, None)


def test_export_leaves_bulk_solver_data_out_and_names_each_omitted_file(tmp_path):
    import hashlib

    from aipe_workflows.artifacts.export import export_run

    run = tmp_path / "run"
    mesh = run / "tasks" / "fem" / "case" / "mesh"
    mesh.mkdir(parents=True)
    (run / "run.json").write_text("{}", encoding="utf-8")
    (run / "tasks" / "fem" / "envelope.json").write_text("{}", encoding="utf-8")
    (mesh / "mesh.header").write_text("3 2 1\n", encoding="utf-8")
    for name in ("mesh.nodes", "mesh.elements", "mesh.boundary", "field.vtu", "body.step", "board.kicad_pcb", "sheet.kicad_sch"):
        (mesh / name).write_text(name, encoding="utf-8")
    result = export_run(run, tmp_path / "out")
    kept = sorted(p.relative_to(tmp_path / "out").as_posix() for p in (tmp_path / "out").rglob("*") if p.is_file())
    assert kept == ["OMITTED.json", "run.json", "tasks/fem/case/mesh/mesh.header", "tasks/fem/envelope.json"]
    omitted = {o["path"]: o for o in json.loads((tmp_path / "out" / "OMITTED.json").read_text())["omitted"]}
    assert sorted(omitted) == [f"tasks/fem/case/mesh/{n}" for n in ("board.kicad_pcb", "body.step", "field.vtu", "mesh.boundary", "mesh.elements", "mesh.nodes", "sheet.kicad_sch")]
    assert omitted["tasks/fem/case/mesh/mesh.nodes"]["sha256"] == hashlib.sha256(b"mesh.nodes").hexdigest()
    assert result["files_omitted"] == 7


# ----------------------------------------------------------------- long-running tasks

def _long_tasks():
    return [task("a", inputs={"value": "$spec.converter.turns_ratio_np_ns"}),
            task("slow", ["a"], inputs={"value": "$task.a.value"}, long_running=True, optional=True),
            task("after-slow", ["slow"], inputs={"value": "$task.slow.doubled"}, optional=True)]


def test_long_running_task_is_not_started_unless_asked_and_is_never_reported_as_passed(tmp_path):
    environment = {"tools": {}, "platform": {"system": "Linux", "release": "x", "machine": "x86_64"}, "python": {"version": "3.11"}}
    runner = _runner(tmp_path, _long_tasks(), env=environment)
    run_dir = tmp_path / "run"
    plan = {entry["id"]: entry["long_running"] for entry in runner.plan()["tasks"]}
    assert plan == {"a": False, "slow": True, "after-slow": False}
    state = runner.run()
    assert _calls(run_dir) == ["a"]
    assert state.status == "completed_with_blocked"
    assert state.tasks["slow"].status == "blocked" and "long-running task not started" in state.tasks["slow"].message
    assert "--with-long slow" in state.tasks["slow"].message
    assert state.tasks["after-slow"].status == "blocked" and "slow" in state.tasks["after-slow"].message
    assert not (run_dir / "tasks" / "slow" / "envelope.json").exists()
    ledger = build_ledger(run_dir)
    assert ledger.gates["software"].status == "partial"   # one task of the gate ran, two did not: not a pass
    # In run.json it is an ordinary not-executed record, so status, report and exit code treat it as one
    # (test_tasks_that_cannot_run_are_reported_as_not_executed_never_as_passed covers those).
    record = json.loads((run_dir / "run.json").read_text())["tasks"]["slow"]
    assert record["status"] == "blocked" and not record.get("envelope_path")


def test_long_running_task_runs_when_asked_by_name_or_all_and_its_result_is_kept_afterwards(tmp_path):
    tasks = _long_tasks() + [task("slow-2", ["a"], inputs={"value": "$task.a.value"}, long_running=True, optional=True)]
    run_dir = tmp_path / "run"
    state = _runner(tmp_path, tasks).run(with_long={"slow"})
    assert _calls(run_dir) == ["a", "slow", "after-slow"]
    assert state.tasks["slow"].status == "completed" and state.tasks["slow-2"].status == "blocked"
    assert build_ledger(run_dir).gates["software"].status == "partial"
    # A later plain run does not start anything long, and keeps the result that exists for unchanged inputs.
    (run_dir / "calls.log").unlink()
    again = WorkflowRunner(definition(tasks), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []}).run()
    assert _calls(run_dir) == []
    assert again.tasks["slow"].status == "reused" and again.tasks["after-slow"].status == "reused"
    assert again.tasks["slow-2"].status == "blocked"
    # Asked for all: the remaining one runs, and only then can the gate pass.
    everything = WorkflowRunner(definition(tasks), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []}).run(with_long=set())
    assert _calls(run_dir) == ["slow-2"] and everything.status == "completed"
    assert build_ledger(run_dir).gates["software"].status == "pass"


def test_long_running_result_is_not_reused_after_its_inputs_changed_and_is_not_restarted_unasked(tmp_path):
    run_dir = tmp_path / "run"
    _runner(tmp_path, _long_tasks()).run(with_long=set())
    (run_dir / "calls.log").unlink()
    runner = WorkflowRunner(definition(_long_tasks()), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []})
    runner.state.tasks["slow"].input_hash = "changed"   # stands for a changed input or an upgraded tool
    state = runner.run()
    assert _calls(run_dir) == []
    assert state.tasks["slow"].status == "blocked" and state.tasks["after-slow"].status == "blocked"
    ledger = build_ledger(run_dir)
    assert ledger.gates["software"].status == "partial"
    # the envelope left on disk by the earlier execution is not presented as this run's result
    stale = next(c for c in ledger.gates["software"].checks if c["task"] == "slow")
    assert stale["status"] == "blocked" and stale["verification"] == {} and stale["errors"] == []


def test_with_long_refuses_a_name_that_is_not_a_long_running_task(tmp_path):
    with pytest.raises(WorkflowDefinitionError, match="not long-running tasks"):
        _runner(tmp_path, _long_tasks()).run(with_long={"a"})


def test_long_running_attribute_does_not_change_the_input_hash_of_other_tasks():
    plain = definition([task("a")]).tasks[0].to_dict()
    assert "long_running" not in plain
    assert definition([task("a", long_running=True)]).tasks[0].to_dict()["long_running"] is True
