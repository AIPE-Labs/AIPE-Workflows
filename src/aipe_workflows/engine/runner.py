"""Checkpointed workflow execution with selective re-execution.

Run directory layout::

    runs/<run-id>/
        run.json                 RunState checkpoint (rewritten after every task)
        specification.json       the workflow specification as received
        plan.json                execution plan (capabilities, tools, blockers)
        environment.json         environment manifest used for the run
        state/state-000.json     initial Engineering State
        state/state-NNN.json     state after each accepted proposal (never overwritten)
        tasks/<task-id>/         adapter working directory, envelope.json, log.txt
        artifacts/index.json     hashed artifact index

Portability: every path the engine records (``run.json``, envelopes, Engineering
State versions) is stored relative to the run directory. Inside envelopes and
states a file below the run directory is written as ``${RUN_DIR}/<relative
posix path>``; the engine expands the token again before handing inputs to an
adapter, so a run directory can be moved, archived or published without
carrying the path of the machine that produced it, and input hashes do not
depend on where the run lives.

Re-execution rule: a task is re-run when it has no completed envelope, when its
input hash changed, or when any upstream task was re-run in this invocation
(stale downstream results are never reused). ``force`` re-runs everything.
The input hash covers the resolved inputs, the task definition and parameters,
the adapter version, the installed version of the engine and of every package
the adapter declares, the commit of any data checkout it reads, and the version
of every external tool the task names.
"""

from __future__ import annotations

import importlib
import json
import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from ..artifacts.store import ArtifactStore
from ..engineering_state.state import StateError, apply_proposal, state_sha256, validate_state
from .envelope import ExecutionEnvelope, envelope_hash, now_iso
from .graph import WorkflowDefinitionError, TaskGraph, TaskSpec, WorkflowDefinition

TASK_STATUSES = ("pending", "running", "completed", "failed", "blocked", "skipped", "reused")
EXECUTED_STATUSES = ("completed", "reused")
RUN_DIR_TOKEN = "${RUN_DIR}"


def _map_strings(value: Any, fn: Callable[[str], str]) -> Any:
    if isinstance(value, str):
        return fn(value)
    if isinstance(value, dict):
        return {k: _map_strings(v, fn) for k, v in value.items()}
    if isinstance(value, list):
        return [_map_strings(v, fn) for v in value]
    return value


def relativise_paths(value: Any, run_dir: str | Path) -> Any:
    """Replace the absolute run directory inside string leaves with ``${RUN_DIR}`` (also behind ``file://``)."""
    root = Path(run_dir).resolve()
    forms = sorted({str(root), root.as_posix()}, key=len, reverse=True)

    def fn(text: str) -> str:
        for form in forms:
            if form not in text:
                continue
            text = text.replace("file:///" + form.lstrip("/"), RUN_DIR_TOKEN).replace("file://" + form, RUN_DIR_TOKEN).replace(form, RUN_DIR_TOKEN)
            if text.startswith(RUN_DIR_TOKEN):
                text = text.replace("\\", "/")  # a bare path: store it with posix separators
        return text

    return _map_strings(value, fn)


def expand_paths(value: Any, run_dir: str | Path) -> Any:
    """Inverse of :func:`relativise_paths`, applied to the inputs handed to an adapter."""
    root = Path(run_dir).resolve().as_posix()
    return _map_strings(value, lambda text: text.replace(RUN_DIR_TOKEN, root) if RUN_DIR_TOKEN in text else text)


def resolve_run_path(run_dir: str | Path, stored: Optional[str]) -> Optional[Path]:
    """Path of a file recorded in ``run.json``.

    Records written since 0.2.0 are relative to the run directory. Records of earlier versions hold the path as it
    was on the producing machine (absolute, or relative to that process's working directory); for those the part
    from ``tasks/`` or ``state/`` onwards is looked up in ``run_dir`` so that an archived run stays readable elsewhere.
    """
    if not stored:
        return None
    run_dir = Path(run_dir)
    text = str(stored).replace("\\", "/")
    candidate = Path(text)
    if not candidate.is_absolute() and (run_dir / candidate).exists():
        return run_dir / candidate
    if candidate.exists():
        return candidate
    for anchor in ("/tasks/", "/state/"):
        index = text.rfind(anchor)
        if index != -1 and (run_dir / text[index + 1:]).exists():
            return run_dir / text[index + 1:]
    return candidate if candidate.is_absolute() else run_dir / candidate


def _stored_path(run_dir: Path, path: Optional[str | Path]) -> Optional[str]:
    if path is None:
        return None
    try:
        return Path(path).resolve().relative_to(run_dir.resolve()).as_posix()
    except ValueError:
        return str(path)


@dataclass
class TaskRecord:
    task_id: str
    status: str = "pending"
    input_hash: str = ""
    envelope_path: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    attempts: int = 0
    message: str = ""
    state_version_after: Optional[int] = None
    dependency_versions: dict[str, Optional[str]] = field(default_factory=dict)  # what the input hash was computed with

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RunState:
    run_id: str
    workflow_id: str
    workflow_source: Optional[str]
    run_dir: str
    spec_sha256: str
    created_at: str
    status: str = "created"  # created | running | completed | completed_with_blocked | completed_with_failed_optional | failed
    tasks: dict[str, TaskRecord] = field(default_factory=dict)
    state_versions: list[dict] = field(default_factory=list)  # [{version, path, sha256, task_id}]
    updated_at: str = ""
    messages: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["tasks"] = {k: v.to_dict() for k, v in self.tasks.items()}
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "RunState":
        data = dict(data)
        data["tasks"] = {k: TaskRecord(**v) for k, v in data.get("tasks", {}).items()}
        return cls(**data)

    @property
    def current_state_path(self) -> Optional[str]:
        return self.state_versions[-1]["path"] if self.state_versions else None

    def save(self) -> None:
        """Write ``run.json`` with every path relative to the run directory (``run_dir`` itself is stored as ".")."""
        self.updated_at = now_iso()
        root = Path(self.run_dir)
        data = self.to_dict()
        data["run_dir"] = "."
        if data.get("workflow_source"):
            data["workflow_source"] = Path(data["workflow_source"]).name
        for record in data["tasks"].values():
            record["envelope_path"] = _stored_path(root, record.get("envelope_path"))
        for version in data["state_versions"]:
            version["path"] = _stored_path(root, version.get("path"))
        (root / "run.json").write_text(json.dumps(data, indent=2, sort_keys=True, default=str), encoding="utf-8")

    @classmethod
    def load(cls, run_dir: str | Path) -> "RunState":
        """Load ``run.json``; in memory the paths are resolved against ``run_dir`` as given by the caller."""
        run_dir = Path(run_dir)
        state = cls.from_dict(json.loads((run_dir / "run.json").read_text(encoding="utf-8")))
        state.run_dir = str(run_dir)
        for record in state.tasks.values():
            resolved = resolve_run_path(run_dir, record.envelope_path)
            record.envelope_path = str(resolved) if resolved else None
        for version in state.state_versions:
            version["path"] = str(resolve_run_path(run_dir, version.get("path")))
        return state


@dataclass
class TaskContext:
    task: TaskSpec
    inputs: dict[str, Any]
    spec: dict[str, Any]
    state: dict[str, Any]
    state_sha256: str
    run_dir: Path
    task_dir: Path
    environment: dict[str, Any]
    registry_entry: Optional[dict]
    artifacts: ArtifactStore
    core_dir: Optional[Path]
    log: Callable[[str], None]
    run_id: str


def installed_version(distribution: str) -> Optional[str]:
    from importlib import metadata

    try:
        return metadata.version(distribution)
    except metadata.PackageNotFoundError:
        return None


class TaskAdapter:
    """Base class for specialist adapters (see adapters/)."""

    id = "aipe.workflows.adapter"
    version = "0.1.0"
    # Installed distributions whose code or data determine this adapter's result. Their versions are part of the
    # task's input hash, so a checkpoint is not reused after one of them is upgraded or downgraded.
    distributions: tuple[str, ...] = ()

    def dependency_versions(self, environment: dict[str, Any]) -> dict[str, Optional[str]]:
        """Version of everything outside the engine that determines the result (read now, never from a stored manifest).

        Adapters that read data from a repository checkout add its commit (see ``adapters.common.checkout_revision``).
        The engine's own version is always included: the adapters ship with it.
        """
        return {name: installed_version(name) for name in ("aipe-workflows", *self.distributions)}

    def requirements(self, environment: dict[str, Any]) -> list[str]:
        """Return human-readable blockers (missing tools, missing packages); empty when runnable."""
        return []

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:  # pragma: no cover - interface
        raise NotImplementedError


def load_adapter(path: str) -> TaskAdapter:
    module_name, _, class_name = path.partition(":")
    module = importlib.import_module(module_name)
    cls = getattr(module, class_name)
    adapter = cls()
    if not isinstance(adapter, TaskAdapter):
        raise TypeError(f"{path} is not a TaskAdapter")
    return adapter


def resolve_binding(binding: Any, spec: dict, state: dict, environment: dict, outputs: dict[str, dict]) -> Any:
    """Resolve ``$spec...``, ``$state...``, ``$env...`` and ``$task.<id>.<output>...`` bindings."""
    if not (isinstance(binding, str) and binding.startswith("$")):
        return binding
    parts = binding[1:].split(".")
    root = parts[0]
    if root == "spec":
        node: Any = spec
        rest = parts[1:]
    elif root == "state":
        node = state
        rest = parts[1:]
    elif root == "env":
        node = environment
        rest = parts[1:]
    elif root == "task":
        if len(parts) < 2:
            raise KeyError(f"binding {binding} needs $task.<id>[.<output>]")
        task_id = parts[1]
        if task_id not in outputs:
            raise KeyError(f"binding {binding}: task {task_id} produced no outputs")
        if len(parts) == 2:
            node = outputs[task_id]
            rest = []
        else:
            output = parts[2]
            if output not in outputs[task_id]:
                raise KeyError(f"binding {binding}: output {output!r} not produced by {task_id}; available {sorted(outputs[task_id])}")
            node = outputs[task_id][output]
            rest = parts[3:]
    else:
        raise KeyError(f"unknown binding root in {binding}")
    for key in rest:
        if isinstance(node, list):
            node = node[int(key)]
        elif isinstance(node, dict):
            if key not in node:
                raise KeyError(f"binding {binding}: key {key!r} missing")
            node = node[key]
        else:
            raise KeyError(f"binding {binding}: cannot descend into {type(node).__name__} with {key!r}")
    return node


class WorkflowRunner:
    def __init__(self, definition: WorkflowDefinition, spec: dict[str, Any], run_dir: str | Path, environment: dict[str, Any],
                 registry: Optional[dict[str, Any]] = None, core_dir: Optional[str | Path] = None, run_id: Optional[str] = None,
                 initial_state: Optional[dict[str, Any]] = None, log: Optional[Callable[[str], None]] = None):
        self.definition = definition
        self.graph = TaskGraph(definition)
        self.spec = spec
        # Absolute internally, so that adapters and the tools they call never depend on the working directory;
        # everything written to disk is made relative to the run directory again (see the module docstring).
        self.run_dir = Path(run_dir).resolve()
        self.environment = environment
        self.registry = registry or {"capabilities": []}
        self.core_dir = Path(core_dir) if core_dir else None
        self.log = log or (lambda message: None)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "tasks").mkdir(exist_ok=True)
        (self.run_dir / "state").mkdir(exist_ok=True)
        self.artifacts = ArtifactStore(self.run_dir / "artifacts")
        spec_hash = state_sha256(spec)
        run_json = self.run_dir / "run.json"
        if run_json.is_file():
            self.state = RunState.load(self.run_dir)
            self._refresh_environment(environment)
            if self.state.spec_sha256 != spec_hash:
                self.state.messages.append(f"specification changed ({self.state.spec_sha256[:12]} -> {spec_hash[:12]}); all tasks will be re-evaluated")
                self.state.spec_sha256 = spec_hash
        else:
            self.state = RunState(run_id=run_id or self.run_dir.name, workflow_id=definition.id, workflow_source=definition.source_path,
                                  run_dir=str(self.run_dir), spec_sha256=spec_hash, created_at=now_iso())
            (self.run_dir / "specification.json").write_text(json.dumps(spec, indent=2, sort_keys=True, default=str), encoding="utf-8")
            (self.run_dir / "environment.json").write_text(json.dumps(environment, indent=2, sort_keys=True, default=str), encoding="utf-8")
            (self.run_dir / "workflow.json").write_text(json.dumps(definition.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
            if initial_state is not None:
                self._commit_state(initial_state, "initial", validate=True)
            self.state.save()

    def _refresh_environment(self, environment: dict[str, Any]) -> None:
        """On resume, ``environment.json`` becomes the manifest of this invocation; earlier manifests are kept.

        A run directory outlives the environment it was created in: tools get installed, packages upgraded. Planning
        and execution always use the manifest inspected now, so a tool installed since the last invocation unblocks
        its tasks and a changed tool version re-executes them.
        """
        path = self.run_dir / "environment.json"
        if not environment.get("created_at") or not path.is_file():
            return  # a caller that passes no inspected manifest (tests, library use) keeps what is stored
        previous = json.loads(path.read_text(encoding="utf-8"))
        if previous.get("created_at") == environment.get("created_at"):
            return
        history = self.run_dir / "environment-history"
        history.mkdir(exist_ok=True)
        stamp = str(previous.get("created_at") or "unknown").replace(":", "")
        (history / f"environment-{stamp}.json").write_text(json.dumps(previous, indent=2, sort_keys=True, default=str), encoding="utf-8")
        path.write_text(json.dumps(environment, indent=2, sort_keys=True, default=str), encoding="utf-8")

    # ------------------------------------------------------------------ state
    def _commit_state(self, state: dict[str, Any], task_id: str, validate: bool = True) -> int:
        if validate and self.core_dir is not None:
            errors = validate_state(state, self.core_dir)
            if errors:
                raise StateError("proposed Engineering State rejected by Core validator: " + "; ".join(errors[:10]))
        version = len(self.state.state_versions)
        digest = state_sha256(state)
        # State files are immutable: reuse an existing file with identical content, otherwise write a new one.
        existing = next((f for f in self._all_state_files() if f["sha256"] == digest), None)
        if existing:
            path = Path(existing["path"])
        else:
            chain = getattr(self, "_chain", 0)
            name = f"state-{version:03d}.json" if chain == 0 else f"state-c{chain:02d}-{version:03d}.json"
            path = self.run_dir / "state" / name
            path.write_text(json.dumps(state, indent=2, sort_keys=False, default=str), encoding="utf-8")
        self.state.state_versions.append({"version": version, "path": str(path), "sha256": digest, "task_id": task_id, "created_at": now_iso()})
        return version

    def _all_state_files(self) -> list[dict]:
        files = []
        for path in sorted((self.run_dir / "state").glob("state-*.json")):
            try:
                files.append({"path": str(path), "sha256": state_sha256(json.loads(path.read_text(encoding="utf-8")))})
            except (OSError, ValueError):
                continue
        return files

    def current_state(self) -> Optional[dict[str, Any]]:
        path = self.state.current_state_path
        if path is None:
            return None
        return json.loads(Path(path).read_text(encoding="utf-8"))

    # ------------------------------------------------------------------- plan
    def registry_entry_for(self, capability: str) -> Optional[dict]:
        matches = [m for m in self.registry.get("capabilities", []) if capability in m.get("capabilities", [])]
        matches.sort(key=lambda m: m["id"])
        return matches[0] if matches else None

    def plan(self) -> dict:
        tasks = []
        for task_id in self.graph.order:
            task = self.graph.tasks[task_id]
            entry = self.registry_entry_for(task.capability)
            blockers: list[str] = []
            adapter_info: dict[str, Any] = {}
            try:
                adapter = load_adapter(task.adapter)
                adapter_info = {"id": adapter.id, "version": adapter.version}
                blockers.extend(adapter.requirements(self.environment))
            except Exception as exc:  # adapter import problems are blockers, not crashes
                blockers.append(f"adapter unavailable: {type(exc).__name__}: {exc}")
            for tool in task.tools:
                info = self.environment.get("tools", {}).get(tool)
                if not info or not info.get("found"):
                    blockers.append(f"tool {tool} not found")
                elif info.get("qualified") is False:
                    blockers.append(f"tool {tool} failed qualification")
            tasks.append({"id": task.id, "capability": task.capability, "adapter": task.adapter, "adapter_info": adapter_info,
                          "depends_on": task.depends_on, "gate": task.gate, "optional": task.optional, "tools": task.tools,
                          "long_running": task.long_running,
                          "registry": ({"id": entry["id"], "maturity": entry.get("maturity"), "status": entry.get("status"),
                                        "validation": entry.get("validation", {}).get("status"), "repository": entry.get("repository")}
                                       if entry else None),
                          "capability_registered": entry is not None, "blockers": blockers, "runnable": not blockers,
                          "previous": ({**self.state.tasks[task.id].to_dict(),
                                        "envelope_path": _stored_path(self.run_dir, self.state.tasks[task.id].envelope_path)}
                                       if task.id in self.state.tasks else None)})
        plan = {"workflow": self.definition.id, "run_id": self.state.run_id, "order": self.graph.order, "levels": self.graph.levels(),
                "tasks": tasks, "created_at": now_iso()}
        (self.run_dir / "plan.json").write_text(json.dumps(plan, indent=2, sort_keys=True, default=str), encoding="utf-8")
        return plan

    # -------------------------------------------------------------------- run
    def _load_outputs(self) -> dict[str, dict]:
        outputs: dict[str, dict] = {}
        for task_id, record in self.state.tasks.items():
            if record.status in ("completed", "reused") and record.envelope_path and Path(record.envelope_path).is_file():
                env = json.loads(Path(record.envelope_path).read_text(encoding="utf-8"))
                outputs[task_id] = env.get("outputs", {})
        return outputs

    def run(self, resume: bool = True, force: bool = False, only: Optional[set[str]] = None,
            with_long: Optional[set[str]] = None) -> RunState:
        """``with_long``: the long-running tasks to start. None starts none of them, an empty set all of them, a set of
        task ids those. A long-running task that is not started keeps a result it already has (same inputs, same
        versions); otherwise it is recorded as not executed, never as passed, and what depends on it is not executed
        either."""
        unknown = sorted((with_long or set()) - {t for t, spec in self.graph.tasks.items() if spec.long_running})
        if unknown:
            raise WorkflowDefinitionError(f"--with-long names tasks that are not long-running tasks of this workflow: {', '.join(unknown)}")
        self.state.status = "running"
        # Each invocation rebuilds the Engineering State chain from the initial state by replaying the
        # proposals of reused tasks and applying those of executed tasks; earlier chains stay on disk.
        initial = self.state.state_versions[0] if self.state.state_versions else None
        chains = len(list((self.run_dir / "state").glob("state-c*-001.json")))
        self._chain = chains + (1 if (self.run_dir / "state" / "state-001.json").exists() else 0)
        if initial is not None:
            self.state.state_versions = [initial]
        self.state.save()
        outputs = self._load_outputs() if resume else {}
        rerun_this_invocation: set[str] = set()
        blocked: set[str] = set()
        any_failed = False
        failed_optional: set[str] = set()
        for task_id in self.graph.order:
            task = self.graph.tasks[task_id]
            record = self.state.tasks.get(task_id) or TaskRecord(task_id=task_id)
            self.state.tasks[task_id] = record
            if only is not None and task_id not in only and not (set(task.depends_on) & rerun_this_invocation):
                if record.status in ("completed", "reused") and task_id in outputs:
                    continue
            upstream_blocked = [d for d in task.depends_on if d in blocked or self.state.tasks.get(d, TaskRecord(d)).status in ("failed", "blocked")]
            if upstream_blocked:
                record.status, record.message = "blocked", f"upstream not completed: {upstream_blocked}"
                blocked.add(task_id)
                self.log(f"[{task_id}] blocked: {record.message}")
                self.state.save()
                continue
            state = self.current_state() or {}
            try:
                inputs = {name: resolve_binding(binding, self.spec, state, self.environment, outputs) for name, binding in task.inputs.items()}
            except KeyError as exc:
                record.status, record.message = "blocked", f"unresolved input: {exc}"
                blocked.add(task_id)
                self.log(f"[{task_id}] blocked: {record.message}")
                self.state.save()
                continue
            try:
                adapter = load_adapter(task.adapter)
                blockers = adapter.requirements(self.environment)
            except Exception as exc:  # a broken adapter is a failed task with a reason, never a crashed run left in "running"
                record.status, record.message = "failed", f"adapter unavailable: {type(exc).__name__}: {exc}"
                if task.optional:
                    failed_optional.add(task_id)
                else:
                    any_failed = True
                    blocked.add(task_id)
                self.log(f"[{task_id}] failed: {record.message}")
                self.state.save()
                continue
            if blockers:
                record.status, record.message = "blocked", "; ".join(blockers)
                blocked.add(task_id)
                self.log(f"[{task_id}] blocked: {record.message}")
                self.state.save()
                continue
            # Hash the portable form (paths as ${RUN_DIR}/...), then give the adapter real paths. The hash covers the
            # installed version of every package the adapter uses and the version of every external tool the task
            # names, read in this invocation: an upgrade of either re-executes the task and everything downstream.
            dependencies = adapter.dependency_versions(self.environment)
            tool_versions = {tool: (self.environment.get("tools", {}).get(tool) or {}).get("version") for tool in task.tools}
            input_hash = envelope_hash(relativise_paths(inputs, self.run_dir),
                                       {"adapter": adapter.id, "version": adapter.version, "packages": dependencies},
                                       {"task": task.to_dict(), "tools": tool_versions}, task.parameters)
            inputs = expand_paths(inputs, self.run_dir)
            upstream_changed = bool(set(task.depends_on) & rerun_this_invocation)
            if (resume and not force and record.status in ("completed", "reused") and record.input_hash == input_hash
                    and not upstream_changed and record.envelope_path and Path(record.envelope_path).is_file()):
                stored = ExecutionEnvelope.from_dict(json.loads(Path(record.envelope_path).read_text(encoding="utf-8")))
                if stored.state_proposal and state:
                    try:
                        state = apply_proposal(state, stored.state_proposal, stored)
                        record.state_version_after = self._commit_state(state, task_id)
                    except StateError as exc:
                        record.status, record.message = "failed", f"replaying stored state proposal failed: {exc}"
                        any_failed = True
                        blocked.add(task_id)
                        self.state.save()
                        continue
                record.status = "reused"
                self.log(f"[{task_id}] reused checkpoint (input hash unchanged)")
                self.state.save()
                continue
            if task.long_running and (with_long is None or (with_long and task_id not in with_long)):
                record.status, record.message = "blocked", (f"long-running task not started: it runs only when asked "
                                                            f"(run --with-long, or --with-long {task_id})")
                blocked.add(task_id)
                self.log(f"[{task_id}] not executed: {record.message}")
                self.state.save()
                continue
            task_dir = self.run_dir / "tasks" / task_id
            task_dir.mkdir(parents=True, exist_ok=True)
            log_path = task_dir / "log.txt"

            def task_log(message: str, _path=log_path, _tid=task_id) -> None:
                stamp = now_iso()
                with open(_path, "a", encoding="utf-8") as handle:
                    handle.write(f"{stamp} {message}\n")
                self.log(f"[{_tid}] {message}")

            record.status, record.started_at, record.attempts = "running", now_iso(), record.attempts + 1
            record.input_hash = input_hash
            record.dependency_versions = {**dependencies, **{f"tool:{k}": v for k, v in tool_versions.items()}}
            self.state.save()
            ctx = TaskContext(task=task, inputs=inputs, spec=self.spec, state=state, state_sha256=state_sha256(state) if state else "",
                              run_dir=self.run_dir, task_dir=task_dir, environment=self.environment,
                              registry_entry=self.registry_entry_for(task.capability), artifacts=self.artifacts,
                              core_dir=self.core_dir, log=task_log, run_id=self.state.run_id)
            try:
                envelope = adapter.execute(ctx)
                envelope.input_hash = input_hash
                # Nothing the engine stores may carry the producing machine's path of the run directory.
                envelope = ExecutionEnvelope.from_dict(relativise_paths(envelope.to_dict(), self.run_dir))
                # The workflow definition's `outputs` list is the minimum a task promises to its dependants.
                missing = [name for name in task.outputs if name not in envelope.outputs] if envelope.status == "completed" else []
                if missing:
                    envelope.add_error("declared_output_missing", f"declared output(s) not produced: {', '.join(missing)}")
                    envelope.status = "failed"
            except Exception as exc:
                task_log("adapter raised " + traceback.format_exc())
                record.status, record.finished_at, record.message = "failed", now_iso(), f"{type(exc).__name__}: {exc}"
                if task.optional:
                    failed_optional.add(task_id)
                else:
                    any_failed = True
                    blocked.add(task_id)
                self.state.save()
                continue
            envelope_path = task_dir / "envelope.json"
            envelope_path.write_text(json.dumps(envelope.to_dict(), indent=2, sort_keys=True, default=str), encoding="utf-8")
            record.envelope_path = str(envelope_path)
            record.finished_at = now_iso()
            if envelope.status == "completed" and envelope.ok:
                if envelope.state_proposal and state:
                    try:
                        new_state = apply_proposal(state, envelope.state_proposal, envelope)
                        version = self._commit_state(new_state, task_id)
                        record.state_version_after = version
                        task_log(f"Engineering State version {version} committed")
                    except StateError as exc:
                        record.status, record.message = "failed", f"state proposal rejected: {exc}"
                        task_log(record.message)
                        any_failed = True
                        blocked.add(task_id)
                        self.state.save()
                        continue
                record.status, record.message = "completed", ""
                outputs[task_id] = envelope.outputs
                rerun_this_invocation.add(task_id)
                task_log("completed")
            elif envelope.status == "blocked":
                record.status = "blocked"
                record.message = "; ".join(d.message for d in envelope.diagnostics if d.severity == "error") or "blocked by adapter"
                blocked.add(task_id)
                task_log("blocked: " + record.message)
            else:
                record.status = "failed"
                record.message = "; ".join(d.message for d in envelope.diagnostics if d.severity == "error") or envelope.status
                if task.optional:
                    # An optional task that executed and failed its own checks (for example ERC/DRC on unfinished boards)
                    # is recorded as failed and shows in its gate, but does not invalidate the required tasks of the run.
                    failed_optional.add(task_id)
                else:
                    any_failed = True
                    blocked.add(task_id)
                task_log("failed: " + record.message)
            self.state.save()
        if any_failed:
            self.state.status = "failed"
        elif blocked:
            self.state.status = "completed_with_blocked"
        elif failed_optional:
            self.state.status = "completed_with_failed_optional"
        else:
            self.state.status = "completed"
        self.state.save()
        return self.state
