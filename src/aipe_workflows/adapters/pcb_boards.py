"""AIPE-PCB-Agent adapter: boards for this run's devices, through the ``aipe-pcb`` command line.

Written against the interface contract of AIPE-PCB-Agent, ``docs/workflows-interface.md`` as agreed at commit
c09fe8d with the announced additions ("Changes since c09fe8d"), as released in v0.4.1 (commit b20ae9e). Version
0.4.0 could not build a routed board from its wheel (Shapely was not installed with it); 0.4.1 is the first that can.
Nothing of that package is imported: it installs into an environment of its own, and this adapter calls its console
script as a subprocess. The script is ``aipe-pcb`` on ``PATH`` or the command in ``AIPE_PCB_CLI``.

Two tasks use it:

* ``PcbDevicePlacementTask`` - a partial build (schematic and placement, a few minutes): shows that the devices this
  run selected are on the board and gives the ERC result. It is not a board: nothing is routed, no DRC is run.
* ``PcbRoutedBoardTask`` - a full build of one board (tens of minutes; mark the task ``long_running``). Only the
  outcome ``generated_clean`` completes the task. A board with open connections or any ERC/DRC finding fails it,
  with the counts kept in the envelope.

What the adapter hands over is one file in PCB-Agent's own format, the board request
(``aipe.pcb-agent/board-request/1``): the selected switch per side with its rating and the *nominal* bus voltage of
the specification. Currents and the simulated bus voltages go under ``informative``, which PCB-Agent stores and
ignores. Everything the summary says is taken over as reported; the two sentences of its ``statement`` are quoted
verbatim as the validity range of the result.
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

from ..engine.envelope import ExecutionEnvelope, now_iso
from ..engine.runner import TaskAdapter, TaskContext

CONTRACT = "AIPE-PCB-Agent docs/workflows-interface.md, agreed at c09fe8d, as released in v0.4.1 (b20ae9e)"
REQUEST_SCHEMA = "aipe.pcb-agent/board-request/1"
BOARD_SIDE = {"primary-power": "primary", "secondary-power": "secondary", "control": None}
# Exit codes of `aipe-pcb build` (section 5 of the contract).
EXIT_OUTCOME = {0: "generated_clean", 1: "failed", 2: "refused", 3: "not_executed", 4: "generated_not_clean", 5: "partial"}
NOT_INSTALLED = ("aipe-pcb (AIPE-PCB-Agent 0.4.1 or newer) not found: install it into an environment of its own and put its "
                 "`aipe-pcb` script on PATH or name it in AIPE_PCB_CLI")

_doctor_cache: dict[tuple[str, ...], dict] = {}


def cli_command() -> Optional[list[str]]:
    """The command that starts ``aipe-pcb``: ``AIPE_PCB_CLI`` (a path, or a command line) or the script on PATH."""
    configured = os.environ.get("AIPE_PCB_CLI")
    if configured:
        if Path(configured).is_file():
            return [configured]
        parts = shlex.split(configured, posix=os.name != "nt")
        return parts if parts and (Path(parts[0]).is_file() or shutil.which(parts[0])) else None
    found = shutil.which("aipe-pcb")
    return [found] if found else None


def _call(command: list[str], timeout: float, cwd: Optional[Path] = None) -> dict:
    """Run one ``aipe-pcb`` command. stdout must be exactly one JSON object (the contract's output rule)."""
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False, errors="replace", cwd=cwd)
    except subprocess.TimeoutExpired as exc:
        return {"exit_code": None, "json": None, "stderr": str(exc.stderr or "")[-2000:], "problem": f"no result within {timeout:g} s; the process was stopped"}
    except OSError as exc:
        return {"exit_code": None, "json": None, "stderr": "", "problem": f"could not start {command[0]}: {exc}"}
    try:
        data = json.loads(done.stdout)
        problem = None if isinstance(data, dict) else "stdout is JSON but not an object"
    except ValueError:
        data, problem = None, "stdout is not one JSON object"
    return {"exit_code": done.returncode, "json": data if problem is None else None, "stderr": done.stderr[-2000:], "problem": problem}


def doctor(command: list[str]) -> dict:
    """``aipe-pcb doctor --require-kicad``, once per process and command: exit 3 when a build would not be executed."""
    key = tuple(command)
    if key not in _doctor_cache:
        _doctor_cache[key] = _call([*command, "doctor", "--require-kicad"], timeout=120)
    return _doctor_cache[key]


def build_request(semiconductors: dict, requirements: dict, source: dict) -> dict:
    """The board request for a run: the *selected* discrete device per side, never the top-ranked one (it may be a module).

    ``dc_bus_V`` is the nominal port voltage of the specification. The voltage the circuit simulation saw on the bus
    differs from it by ripple and operating point and is handed over as information only.
    """
    nominal = {"primary": requirements.get("input_voltage_V"), "secondary": requirements.get("output_voltage_V")}
    switches: dict[str, dict] = {}
    informative: dict[str, dict] = {"simulated_dc_bus_V": {}, "currents": {}}
    for side in ("primary", "secondary"):
        selected = semiconductors.get(f"{side}_selected") or {}
        if not selected:
            continue
        switches[side] = {"mpn": selected.get("part_number"), "maker": selected.get("manufacturer"), "package": selected.get("package"),
                          "integration": selected.get("integration"), "vds_rating_V": selected.get("vds_rating_V"),
                          "id_rating_A": selected.get("id_rating_A"), "dc_bus_V": nominal[side],
                          "device_id": semiconductors.get(f"{side}_device_id")}
        simulated = (semiconductors.get(f"{side}_loss_evaluation") or {}).get("dc_bus_voltage_V")
        if simulated is not None:
            informative["simulated_dc_bus_V"][side] = simulated
        stress = semiconductors.get(f"{side}_stress") or {}
        if stress:
            informative["currents"][side] = {key: stress[key] for key in ("switch_id", "current_rms", "current_avg", "current_peak_forward",
                                                                         "current_peak_reverse") if key in stress}
    return {"schema": REQUEST_SCHEMA, "source": source, "switches": switches, "informative": {k: v for k, v in informative.items() if v}}


def canonical(data: dict) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def judge(outcome: str, summary: dict, expected_mpn: Optional[str], partial_build: bool) -> list[tuple[str, str]]:
    """Why the task is not completed, as (code, message) pairs; empty when it is.

    A routed build completes only as ``generated_clean``. A partial build completes when it is ``partial``, the run's
    device is on the board and ERC ran without errors; ERC warnings are kept in the result and do not fail it,
    because a partial build can never make a gate pass on its own.
    """
    reason = str(summary.get("reason") or "")
    problems: list[tuple[str, str]] = []
    if outcome in ("failed", "refused", "not_executed"):
        stage = f" at stage {summary['failed_stage']}" if summary.get("failed_stage") else ""
        return [(f"pcb-{outcome.replace('_', '-')}", f"{outcome}{stage}: {reason}")]
    if partial_build:
        if outcome != "partial":
            problems.append(("pcb-unexpected-outcome", f"a partial build was asked for and the outcome is {outcome}: {reason}"))
    elif outcome == "generated_not_clean":
        problems.append(("pcb-not-clean", f"generated_not_clean ({', '.join(summary.get('not_clean_reasons') or []) or 'no reason given'}): {reason}"))
    elif outcome != "generated_clean":
        problems.append(("pcb-unexpected-outcome", f"a full build was asked for and the outcome is {outcome}: {reason}"))
    if expected_mpn is not None:
        devices = summary.get("bridge_devices") or {}
        if not summary.get("selection_applied"):
            problems.append(("pcb-selection-not-applied", f"the board does not carry the run's device {expected_mpn}: selection_applied is false "
                                                          f"(device on the board: {devices.get('mpn')})"))
        elif devices.get("mpn") != expected_mpn:
            problems.append(("pcb-wrong-device", f"the board carries {devices.get('mpn')}, the run selected {expected_mpn}"))
    if partial_build:
        erc = summary.get("erc") or {}
        if not erc.get("executed"):
            problems.append(("pcb-erc-not-executed", "the partial build gives no ERC result"))
        elif erc.get("errors"):
            problems.append(("pcb-erc-errors", f"ERC reports {erc['errors']} error(s) on the placed schematic"))
    return problems


class _PcbBoardTask(TaskAdapter):
    version = "0.1.0"
    partial_build = False
    default_stages: Optional[list[str]] = None

    def dependency_versions(self, environment: dict[str, Any]) -> dict[str, Optional[str]]:
        """AIPE-PCB-Agent is not importable from here; its version and KiCad's come from its own ``doctor``."""
        versions = super().dependency_versions(environment)
        command = cli_command()
        tools = ((doctor(command).get("json") or {}).get("tools") or {}) if command else {}
        # host_numpy and host_shapely (AIPE-PCB-Agent 0.4.1): the copper stage runs in aipe-pcb's own interpreter.
        for name in ("aipe_pcb_agent", "kicad", "pcbnew", "python", "numpy", "host_numpy", "host_shapely"):
            versions[f"aipe-pcb:{name}"] = tools.get(name)
        return versions

    def requirements(self, environment: dict[str, Any]) -> list[str]:
        command = cli_command()
        if command is None:
            return [NOT_INSTALLED]
        result = doctor(command)
        data = result.get("json") or {}
        if result["exit_code"] == 0:
            return []
        if result["exit_code"] == 3:
            missing = data.get("missing_for_board_generation") or data.get("reason") or "KiCad 10 with pcbnew and numpy"
            return [f"aipe-pcb cannot generate boards here: missing {missing if isinstance(missing, str) else ', '.join(map(str, missing))}"]
        return [f"aipe-pcb doctor gave no usable answer (exit {result['exit_code']}): {result.get('problem') or data.get('reason') or result['stderr'][-200:]}"]

    def execute(self, ctx: TaskContext) -> ExecutionEnvelope:
        started = now_iso()
        p = ctx.task.parameters
        board = str(p.get("board", ""))
        if board not in BOARD_SIDE:
            raise ValueError(f"task parameter `board` must be one of {', '.join(BOARD_SIDE)}; got {board!r}")
        side = BOARD_SIDE[board]
        stages = list(p.get("stages") or self.default_stages or [])
        command = cli_command()
        if command is None:
            raise RuntimeError(NOT_INSTALLED)
        semiconductors, requirements = ctx.inputs.get("semiconductors") or {}, ctx.inputs.get("requirements") or {}
        request = build_request(semiconductors, requirements, {
            "kind": "aipe-workflows", "run_id": ctx.run_id, "task_id": "semiconductor-screening", "state_id": ctx.state.get("id"),
            "state_sha256": ctx.state_sha256, "dataset_sha256": semiconductors.get("dataset_sha256")})
        request_text = canonical(request)
        request_path = ctx.task_dir / "board-request.json"
        request_path.write_text(request_text, encoding="utf-8")
        expected_mpn = (request["switches"].get(side) or {}).get("mpn") if side else None

        envelope = ExecutionEnvelope(
            task_id=ctx.task.id, task_version=self.version, capability_id="aipe.pcb-agent",
            tool={"id": "aipe.pcb-agent", "version": "unknown", "name": "aipe-pcb (AIPE-PCB-Agent command line)"},
            status="completed", started_at=started, finished_at=now_iso(), source_state_id=ctx.state.get("id", ""),
            source_state_sha256=ctx.state_sha256,
            inputs={"board": board, "stages": stages or "all", "time_budget_s": p.get("time_budget_s"),
                    "board_request_sha256": _sha256_text(request_text), "contract": CONTRACT},
            model={"id": "aipe-pcb-board-build", "version": "unknown",
                   "validity_range": "not available: the build gave no summary with a statement"},
            evidence_kind="analytical", gate=ctx.task.gate)
        envelope.artifacts.append(ctx.artifacts.add(request_path, "pcb_board_request", "board request handed to aipe-pcb", ctx.task.id))

        def finish(outcome: str, summary: dict, problems: list[tuple[str, str]], calls: dict) -> ExecutionEnvelope:
            for code, message in problems:
                envelope.add_error(code, message)
            erc, drc, routing = summary.get("erc") or {}, summary.get("drc") or {}, summary.get("routing") or {}
            statement = summary.get("statement") or {}
            tools = summary.get("tools") or {}
            if tools.get("aipe_pcb_agent"):
                envelope.tool["version"] = str(tools["aipe_pcb_agent"])
            if statement.get("is") and statement.get("is_not"):
                envelope.model = {"id": "aipe-pcb-board-build", "version": str(tools.get("kicad") or "unknown"),
                                  "validity_range": f"{statement['is']} {statement['is_not']}"}
            kind = ("partial build: the run's devices are placed and ERC was executed; nothing was routed and no DRC was run; not a board"
                    if outcome == "partial" else "full build of one board" if outcome in ("generated_clean", "generated_not_clean") else "no board")
            envelope.outputs = {
                "board": board, "outcome": outcome, "what_this_is": kind, "reason": summary.get("reason"),
                "not_clean_reasons": summary.get("not_clean_reasons") or [], "failed_stage": summary.get("failed_stage"),
                "stages_requested": summary.get("stages_requested") or stages or None, "stages_completed": summary.get("stages_completed") or [],
                "selection_applied": summary.get("selection_applied"), "bridge_devices": summary.get("bridge_devices"),
                "expected_bridge_mpn": expected_mpn, "statement": statement or None,
                "not_driven_by_the_run": summary.get("not_driven_by_the_run") or [],
                "erc": erc or None, "drc": drc or None, "routing": routing or None,
                "netlist_equality": summary.get("netlist_equality"), "exports": summary.get("exports"),
                "request": summary.get("request"), "rule_set": summary.get("rule_set") or calls.get("rule_set"),
                "tools": tools or None, "wall_time_s": summary.get("wall_time_s"), "timestamps": summary.get("timestamps"),
                "calls": {name: {"exit_code": c["exit_code"], "problem": c["problem"]} for name, c in calls.items() if isinstance(c, dict) and "exit_code" in c}}
            envelope.verification = {
                "outcome": outcome, "clean": outcome == "generated_clean", "task_checks_passed": not problems,
                "selection_applied": summary.get("selection_applied"),
                "erc_executed": erc.get("executed"), "erc_errors": erc.get("errors"), "erc_warnings": erc.get("warnings"),
                "drc_executed": drc.get("executed"), "drc_errors": drc.get("errors"), "drc_warnings": drc.get("warnings"),
                "schematic_parity_errors": drc.get("schematic_parity_errors"), "open_connections": routing.get("connections_open"),
                "routing_stopped_by": routing.get("stopped_by"),
                "routing_counts_depend_on_machine_speed": routing.get("counts_depend_on_machine_speed")}
            for entry in summary.get("files") or []:
                path = project / str(entry.get("path", ""))
                if path.is_file():
                    envelope.artifacts.append(ctx.artifacts.add(path, "pcb_file", f"{board}: {entry['path']} (as listed in the board summary)", ctx.task.id))
            stored = project / f"summary_{board}.json"
            if stored.is_file():
                envelope.artifacts.append(ctx.artifacts.add(stored, "pcb_board_summary", f"{board}: board summary written by aipe-pcb", ctx.task.id))
            (ctx.task_dir / "aipe-pcb.log").write_text("\n".join(f"== {name} (exit {c.get('exit_code')})\n{c.get('stderr', '')}" for name, c in calls.items()
                                                                 if isinstance(c, dict) and "exit_code" in c), encoding="utf-8")
            envelope.status = "failed" if problems else "completed"
            envelope.finished_at = now_iso()
            return envelope

        # One project directory per task, inside the task's own directory: nothing is written anywhere else, and a
        # second invocation finds the stage records of the first (`build --resume`). A directory made for another
        # request is not reused.
        project = ctx.task_dir / "project"
        stored_request = project / "requirements" / "board-request.json"
        calls: dict[str, Any] = {}
        if not stored_request.is_file() or json.loads(stored_request.read_text(encoding="utf-8")) != request:
            if project.exists():
                shutil.rmtree(project)
            created = _call([*command, "new-project", "--project-dir", str(project), "--request", str(request_path)], timeout=300)
            calls["new-project"] = created
            answer = created.get("json") or {}
            if created["exit_code"] != 0 or answer.get("outcome") != "written":
                outcome = answer.get("outcome") if answer.get("outcome") in ("refused", "not_executed") else "failed"
                reason = answer.get("reason") or created.get("problem") or created["stderr"][-300:] or f"exit code {created['exit_code']}"
                return finish(outcome, {"reason": f"new-project: {reason}"}, [(f"pcb-{outcome.replace('_', '-')}", f"new-project {outcome}: {reason}")], calls)
            calls["rule_set"] = answer.get("rule_set")
        build = [*command, "build", "--project-dir", str(project), "--board", board, "--resume"]
        if stages:
            build += ["--stages", ",".join(stages)]
        if p.get("time_budget_s") is not None:
            build += ["--time-budget", str(p["time_budget_s"])]
        result = _call(build, timeout=float(p.get("timeout_s", 900 if self.partial_build else 6900)))
        calls["build"] = result
        summary = result.get("json") or {}
        by_code = EXIT_OUTCOME.get(result["exit_code"])
        if result.get("problem") or by_code is None:
            what = result.get("problem") or f"exit code {result['exit_code']} is not one of the contract's"
            return finish("failed", {**summary, "reason": what}, [("pcb-no-result", f"build gave no usable result: {what}; stderr ends: {result['stderr'][-300:]}")], calls)
        if summary.get("outcome") != by_code:
            what = f"exit code {result['exit_code']} means {by_code} but the JSON says {summary.get('outcome')!r}"
            return finish("failed", {**summary, "reason": what}, [("pcb-inconsistent-result", what)], calls)
        return finish(by_code, summary, judge(by_code, summary, expected_mpn, self.partial_build), calls)


class PcbDevicePlacementTask(_PcbBoardTask):
    """Partial build: the run's devices on the board, ERC executed. A few minutes; fits a normal run and per-PR CI."""

    id = "aipe.pcb-agent.device-placement"
    partial_build = True
    default_stages = ["schematic", "floorplan"]


class PcbRoutedBoardTask(_PcbBoardTask):
    """Full build of one board. Tens of minutes: the workflow definition marks the task ``long_running``."""

    id = "aipe.pcb-agent.routed-board"
