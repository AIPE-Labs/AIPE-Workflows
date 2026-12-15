"""The AIPE-PCB-Agent adapter against a stand-in `aipe-pcb` (tests/fake_aipe_pcb.py): every outcome of the contract.

No KiCad and no AIPE-PCB-Agent is involved. What is tested is this repository's side: the board request it writes,
and how each exit code and JSON shape of the contract becomes a task status, an envelope and a gate status.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema
import pytest

from aipe_workflows.adapters import pcb_boards
from aipe_workflows.engine.graph import parse_workflow_definition
from aipe_workflows.engine.runner import WorkflowRunner
from aipe_workflows.verification.gates import build_ledger

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "tests" / "data" / "pcb-agent"
FAKE = f'"{sys.executable}" "{ROOT / "tests" / "fake_aipe_pcb.py"}"'
SCREENING = json.loads((ROOT / "examples" / "dab-10kw" / "results-linux" / "tasks" / "semiconductor-screening" / "envelope.json").read_text())["outputs"]
REQUIREMENTS = json.loads((ROOT / "examples" / "dab-10kw" / "results-linux" / "tasks" / "requirements" / "envelope.json").read_text())["outputs"]["requirements"]
SPEC = {"schema_version": "0.1.0", "semiconductors": SCREENING, "requirements": REQUIREMENTS}


def _schema(name):
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def _fake_cli(monkeypatch):
    monkeypatch.setenv("AIPE_PCB_CLI", FAKE)
    monkeypatch.setenv("FAKE_AIPE_PCB", "clean")
    pcb_boards._doctor_cache.clear()
    yield
    pcb_boards._doctor_cache.clear()


def _definition(routed_board="primary-power", **routed_parameters):
    inputs = {"semiconductors": "$spec.semiconductors", "requirements": "$spec.requirements"}
    return parse_workflow_definition({
        "schema_version": "0.1.0", "id": "aipe.workflow.pcb-test", "name": "t", "description": "d", "engineering_state": {"schema_version": "0.1.0"},
        "tasks": [
            {"id": "placed", "capability": "pcb-placement", "adapter": "aipe_workflows.adapters.pcb_boards:PcbDevicePlacementTask", "gate": "cad_pcb",
             "optional": True, "inputs": inputs, "parameters": {"board": "primary-power", "timeout_s": 5}},
            {"id": "routed", "capability": "pcb-routed", "adapter": "aipe_workflows.adapters.pcb_boards:PcbRoutedBoardTask", "gate": "cad_pcb",
             "optional": True, "long_running": True, "inputs": inputs, "parameters": {"board": routed_board, "timeout_s": 5, **routed_parameters}}]})


def _run(tmp_path, with_long=frozenset(), **kwargs):
    runner = WorkflowRunner(_definition(**kwargs), SPEC, tmp_path / "run", {"tools": {}}, registry={"capabilities": []}, core_dir=None,
                            initial_state={"id": "aipe.test.state", "evidence": []})
    state = runner.run(with_long=None if with_long is None else set(with_long))
    return state, tmp_path / "run"


def _envelope(run_dir, task):
    return json.loads((run_dir / "tasks" / task / "envelope.json").read_text(encoding="utf-8"))


def _errors(envelope):
    return [d["code"] for d in envelope["diagnostics"] if d["severity"] == "error"]


# ----------------------------------------------------------------- the board request

def test_board_request_follows_the_contract_schema_and_takes_the_selected_discrete_device():
    request = pcb_boards.build_request(SCREENING, REQUIREMENTS, {"kind": "aipe-workflows", "run_id": "r", "task_id": "semiconductor-screening",
                                                                 "state_id": "s", "state_sha256": "0" * 64, "dataset_sha256": SCREENING["dataset_sha256"]})
    jsonschema.validate(request, _schema("board-request-1"))
    primary, secondary = request["switches"]["primary"], request["switches"]["secondary"]
    assert (primary["mpn"], primary["package"], primary["integration"], primary["vds_rating_V"]) == ("C4MS047120K", "TO-247-4", "discrete", 1200.0)
    assert (secondary["mpn"], secondary["vds_rating_V"], secondary["device_id"]) == ("C3M0025065K", 650.0, "wolfspeed_c3m0025065k")
    # the top-ranked candidate of the screening is a module; it must not reach the board
    assert SCREENING["primary_top_ranked_overall"]["integration"] == "module" and primary["mpn"] != SCREENING["primary_top_ranked_overall"]["part_number"]
    # nominal bus voltages of the specification, not the simulated ones (799.394 V and 392.08 V in this run)
    assert (primary["dc_bus_V"], secondary["dc_bus_V"]) == (800, 400)
    assert request["informative"]["simulated_dc_bus_V"] == {"primary": 799.394, "secondary": 392.08}
    assert request["informative"]["currents"]["primary"]["switch_id"] == "S3"


def test_the_stand_in_returns_summaries_of_the_agreed_shape(tmp_path, monkeypatch):
    """Keeps the stand-in honest: what the adapter is tested against validates against PCB-Agent's own schema."""
    for scenario in ("clean", "not_clean"):
        monkeypatch.setenv("FAKE_AIPE_PCB", scenario)
        _, run_dir = _run(tmp_path / scenario)
        for task in ("placed", "routed"):
            jsonschema.validate(json.loads((run_dir / "tasks" / task / "project" / "summary_primary-power.json").read_text()), _schema("board-summary-1"))


# ----------------------------------------------------------------- outcomes

def test_partial_build_completes_and_says_that_it_is_not_a_board(tmp_path):
    state, run_dir = _run(tmp_path, with_long=None)
    assert state.tasks["placed"].status == "completed"
    envelope = _envelope(run_dir, "placed")
    out = envelope["outputs"]
    assert out["outcome"] == "partial" and "not a board" in out["what_this_is"] and out["stages_completed"] == ["schematic", "floorplan"]
    assert out["selection_applied"] is True and out["bridge_devices"]["mpn"] == "C4MS047120K" == out["expected_bridge_mpn"]
    assert out["erc"]["executed"] and out["drc"] == {"executed": False} and out["routing"] is None
    assert envelope["verification"]["clean"] is False and envelope["verification"]["task_checks_passed"] is True
    # the statement of PCB-Agent, verbatim, is the validity range; tool and versions are those it reported
    assert envelope["model"]["validity_range"] == ("A CAD statement about the generated files under the recorded rule set: ERC and DRC counts, "
                                                   "pad/net equality, export hashes. Not a statement that the board is correct, complete or "
                                                   "manufacturable. Nothing was fabricated, energised or measured.")
    assert envelope["tool"]["version"] == "0.4.1" and envelope["model"]["version"] == "10.0.8"
    roles = {a["role"] for a in envelope["artifacts"]}
    assert roles == {"pcb_board_request", "pcb_file", "pcb_board_summary"}
    # the routed board was not asked for: not executed, and the gate is not passed by the partial build
    assert state.tasks["routed"].status == "blocked" and "long-running task not started" in state.tasks["routed"].message
    assert build_ledger(run_dir).gates["cad_pcb"].status == "partial"
    # everything was written below the task's own directory
    assert sorted(p.name for p in (run_dir / "tasks" / "placed").iterdir()) == ["aipe-pcb.log", "board-request.json", "envelope.json", "log.txt", "project"]


def test_only_a_clean_routed_board_passes_the_gate(tmp_path):
    state, run_dir = _run(tmp_path)
    assert state.status == "completed" and state.tasks["routed"].status == "completed"
    envelope = _envelope(run_dir, "routed")
    assert envelope["outputs"]["outcome"] == "generated_clean" and envelope["verification"]["clean"] is True
    assert envelope["verification"]["open_connections"] == 0 and envelope["verification"]["routing_stopped_by"] == "completed"
    assert build_ledger(run_dir).gates["cad_pcb"].status == "pass"


def test_a_board_that_is_not_clean_fails_the_task_and_keeps_the_counts(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_AIPE_PCB", "not_clean")
    state, run_dir = _run(tmp_path)
    assert state.tasks["routed"].status == "failed" and state.status == "completed_with_failed_optional"
    assert "generated_not_clean (open_connections, drc_warnings, erc_warnings)" in state.tasks["routed"].message
    envelope = _envelope(run_dir, "routed")
    assert _errors(envelope) == ["pcb-not-clean"]
    assert envelope["outputs"]["routing"]["connections_open"] == 26 and envelope["outputs"]["drc"]["warnings"] == 18
    assert envelope["verification"]["clean"] is False and envelope["verification"]["open_connections"] == 26
    assert build_ledger(run_dir).gates["cad_pcb"].status == "fail"   # ran, not passed
    # ERC warnings do not fail the partial build, and are kept
    assert state.tasks["placed"].status == "completed" and _envelope(run_dir, "placed")["verification"]["erc_warnings"] == 3


def test_control_board_counts_are_marked_machine_dependent(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_AIPE_PCB", "not_clean")
    _, run_dir = _run(tmp_path, routed_board="control")
    envelope = _envelope(run_dir, "routed")
    assert envelope["outputs"]["bridge_devices"] is None and envelope["outputs"]["expected_bridge_mpn"] is None
    assert envelope["verification"]["routing_stopped_by"] == "wall_time_limit"
    assert envelope["verification"]["routing_counts_depend_on_machine_speed"] is True


@pytest.mark.parametrize("scenario, code, text", [
    ("failed", "pcb-failed", "failed at stage floorplan: the placement stage crashed"),
    ("not_executed", "pcb-not-executed", "not_executed: KiCad 10 was not found"),
    ("garbage", "pcb-no-result", "stdout is not one JSON object"),
    ("killed", "pcb-no-result", "stdout is not one JSON object"),
    ("hang", "pcb-no-result", "no result within 5 s"),
    ("mismatch", "pcb-inconsistent-result", "exit code 0 means generated_clean but the JSON says 'generated_not_clean'"),
])
def test_every_other_build_result_is_a_failed_task_with_its_reason(tmp_path, monkeypatch, scenario, code, text):
    monkeypatch.setenv("FAKE_AIPE_PCB", scenario)
    state, run_dir = _run(tmp_path)
    assert state.tasks["routed"].status == "failed" and text in state.tasks["routed"].message
    envelope = _envelope(run_dir, "routed")
    assert _errors(envelope) == [code] and envelope["verification"]["clean"] is False
    assert build_ledger(run_dir).gates["cad_pcb"].status == "fail"


def test_a_refused_request_is_a_failed_task_with_the_refusal_and_no_board(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_AIPE_PCB", "refused")
    state, run_dir = _run(tmp_path, with_long=None)
    assert state.tasks["placed"].status == "failed" and "new-project refused: refused because the test asked for it" in state.tasks["placed"].message
    envelope = _envelope(run_dir, "placed")
    assert _errors(envelope) == ["pcb-refused"] and envelope["outputs"]["outcome"] == "refused"
    assert not (run_dir / "tasks" / "placed" / "project").exists()


def test_a_module_or_an_underrated_device_is_refused_by_the_tool_not_passed_on(tmp_path):
    module = {**SCREENING, "primary_selected": {**SCREENING["primary_selected"], "package": "WolfPACK FM", "integration": "module"}}
    runner = WorkflowRunner(_definition(), {**SPEC, "semiconductors": module}, tmp_path / "run", {"tools": {}}, registry={"capabilities": []},
                            core_dir=None, initial_state={"id": "aipe.test.state", "evidence": []})
    state = runner.run()
    assert state.tasks["placed"].status == "failed" and "is not a discrete TO-247-4" in state.tasks["placed"].message


@pytest.mark.parametrize("scenario, code", [("wrong_device", "pcb-wrong-device"), ("selection_not_applied", "pcb-selection-not-applied"),
                                            ("erc_errors", "pcb-erc-errors")])
def test_partial_build_fails_when_the_runs_device_is_not_on_the_board_or_erc_has_errors(tmp_path, monkeypatch, scenario, code):
    monkeypatch.setenv("FAKE_AIPE_PCB", scenario)
    state, run_dir = _run(tmp_path, with_long=None)
    assert state.tasks["placed"].status == "failed"
    assert code in _errors(_envelope(run_dir, "placed"))


# ----------------------------------------------------------------- not executed, reuse

def test_without_the_tool_or_without_kicad_the_tasks_are_not_executed(tmp_path, monkeypatch):
    monkeypatch.setenv("AIPE_PCB_CLI", str(tmp_path / "no-such-aipe-pcb"))
    state, run_dir = _run(tmp_path / "a")
    assert {t: r.status for t, r in state.tasks.items()} == {"placed": "blocked", "routed": "blocked"}
    assert "aipe-pcb (AIPE-PCB-Agent 0.4.1 or newer) not found" in state.tasks["placed"].message
    assert not (run_dir / "tasks" / "placed" / "envelope.json").exists()
    assert build_ledger(run_dir).gates["cad_pcb"].status == "blocked"
    monkeypatch.setenv("AIPE_PCB_CLI", FAKE)
    monkeypatch.setenv("FAKE_AIPE_PCB", "no_kicad")
    pcb_boards._doctor_cache.clear()
    state, run_dir = _run(tmp_path / "b")
    assert state.tasks["routed"].status == "blocked"
    assert "aipe-pcb cannot generate boards here: missing KiCad 10 (kicad-cli), pcbnew" in state.tasks["routed"].message


def test_a_new_pcb_agent_version_or_budget_is_a_new_input(tmp_path, monkeypatch):
    _, run_dir = _run(tmp_path)
    first = json.loads((run_dir / "run.json").read_text())["tasks"]["routed"]["input_hash"]
    again = WorkflowRunner(_definition(), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []}).run(with_long=set())
    assert again.tasks["routed"].status == "reused" and again.tasks["routed"].input_hash == first
    monkeypatch.setenv("FAKE_AIPE_PCB_VERSION", "0.4.2")
    pcb_boards._doctor_cache.clear()
    upgraded = WorkflowRunner(_definition(), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []}).run(with_long=set())
    assert upgraded.tasks["routed"].status == "completed" and upgraded.tasks["routed"].input_hash != first
    budget = WorkflowRunner(_definition(time_budget_s=1200), SPEC, run_dir, {"tools": {}}, registry={"capabilities": []}).run(with_long=set())
    assert budget.tasks["routed"].status == "completed" and budget.tasks["routed"].input_hash != upgraded.tasks["routed"].input_hash
    assert _envelope(run_dir, "routed")["outputs"]["routing"]["budget"]["time_budget_s"] == 1200.0
