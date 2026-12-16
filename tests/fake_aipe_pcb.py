"""Stand-in for the `aipe-pcb` command line of AIPE-PCB-Agent 0.4.1, for the adapter tests.

It follows the output rule of the contract (stdout: exactly one JSON object; exit codes 0 to 5) and returns the
outcome named in the environment variable FAKE_AIPE_PCB. It generates no board: the files it writes are a few bytes.
Nothing here says anything about what the real tool does with KiCad.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import jsonschema

SCHEMAS = Path(__file__).parent / "data" / "pcb-agent"
TOOLS = {"aipe_pcb_agent": os.environ.get("FAKE_AIPE_PCB_VERSION", "0.4.1"), "kicad": "10.0.8", "python": "3.12.3", "pcbnew": "10.0.8",
         "numpy": "1.26.4", "host_python": "3.11.9", "host_numpy": "2.4.6", "host_shapely": "2.2.0"}
STATEMENT = {"is": "A CAD statement about the generated files under the recorded rule set: ERC and DRC counts, pad/net equality, export hashes.",
             "is_not": "Not a statement that the board is correct, complete or manufacturable. Nothing was fabricated, energised or measured."}
RULE_SET = {"id": "DAB-V1 / IEC 60664-1 reference table, PD2, material group I", "requirement_sha256": {"components": "c" * 64, "design_constraints": "d" * 64}}
BUS = {"primary": 800.0, "secondary": 400.0}
SIDE = {"primary-power": "primary", "secondary-power": "secondary", "control": None}
EXIT = {"generated_clean": 0, "failed": 1, "refused": 2, "not_executed": 3, "generated_not_clean": 4, "partial": 5}


def out(data: dict, code: int) -> int:
    print(json.dumps(data))
    return code


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refuse(reason: str) -> int:
    print(f"selection refused: {reason}", file=sys.stderr)
    return out({"outcome": "refused", "reason": reason}, 2)


def new_project(args, scenario: str) -> int:
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    try:
        jsonschema.validate(request, json.loads((SCHEMAS / "board-request-1.schema.json").read_text(encoding="utf-8")))
    except jsonschema.ValidationError as exc:
        return refuse(f"request does not follow the schema: {exc.message}")
    for side, switch in request["switches"].items():
        if switch["package"].replace(" ", "").upper() not in ("TO-247-4", "TO247-4", "TO-247-4L") or switch.get("integration") == "module":
            return refuse(f"{side}: package {switch['package']} is not a discrete TO-247-4")
        if switch["vds_rating_V"] < BUS[side] or switch["dc_bus_V"] > BUS[side]:
            return refuse(f"{side}: rating {switch['vds_rating_V']} V / run bus {switch['dc_bus_V']} V against the board's {BUS[side]} V bus")
    if scenario == "refused":
        return refuse("refused because the test asked for it")
    requirements = Path(args.project_dir) / "requirements"
    requirements.mkdir(parents=True)
    (requirements / "components.yaml").write_text("fake: true\n", encoding="utf-8")
    (requirements / "board-request.json").write_text(Path(args.request).read_text(encoding="utf-8"), encoding="utf-8")
    return out({"outcome": "written", "reason": "requirement set and board request written", "project_dir": args.project_dir,
                "request": {"path": "requirements/board-request.json", "sha256": sha(requirements / "board-request.json")}, "rule_set": RULE_SET}, 0)


def build(args, scenario: str) -> int:
    project = Path(args.project_dir)
    if scenario == "not_executed":
        return out({"outcome": "not_executed", "reason": "KiCad 10 was not found"}, 3)
    if scenario == "garbage":
        print("Routing... 40 %")
        return 0
    if scenario == "killed":
        return 137
    if scenario == "hang":
        import time

        time.sleep(30)
    request_path = project / "requirements" / "board-request.json"
    request = json.loads(request_path.read_text(encoding="utf-8"))
    side = SIDE[args.board]
    stages = args.stages.split(",") if args.stages else ["schematic", "floorplan", "copper", "route", "verify"]
    partial = stages != ["schematic", "floorplan", "copper", "route", "verify"]
    outcome = {"clean": "generated_clean", "not_clean": "generated_not_clean", "failed": "failed"}.get(scenario, "generated_clean")
    if partial:
        outcome = "failed" if scenario == "failed" else "partial"
    board_dir = project / args.board
    board_dir.mkdir(exist_ok=True)
    files = []
    for name in ("board.kicad_sch",) + (() if partial else ("board.kicad_pcb",)):
        (board_dir / name).write_text(f"({name} of {args.board})\n", encoding="utf-8")
        files.append({"path": f"{args.board}/{name}", "bytes": (board_dir / name).stat().st_size, "sha256": sha(board_dir / name)})
    switch = (request["switches"].get(side) or {}) if side else {}
    applied = bool(switch) and scenario != "selection_not_applied"
    devices = None if side is None else {
        "mpn": "SOMETHING-ELSE" if scenario == "wrong_device" else (switch["mpn"] if applied else "C3M0075120K"), "maker": switch.get("maker", "Wolfspeed"),
        "from": "board request" if applied else "requirement file", "replaced": "C3M0075120K" if applied else None,
        "vds_rating_V": switch.get("vds_rating_V", 1200), "dc_bus_V": switch.get("dc_bus_V", BUS[side]), "requirement_bus_V": BUS[side],
        "derating_margin_checked": False}
    erc_errors = 2 if scenario == "erc_errors" else 0
    erc_warnings = 3 if scenario in ("erc_warnings", "not_clean") else 0
    routed = not partial and outcome != "failed"
    reasons = (["open_connections", "drc_warnings"] + (["erc_warnings"] if erc_warnings else [])) if outcome == "generated_not_clean" else []
    summary = {
        "schema": "aipe.pcb-agent/board-summary/1", "board": args.board, "outcome": outcome, "outcome_exit_code": EXIT[outcome],
        "not_clean_reasons": reasons,
        "reason": {"generated_clean": "no finding", "generated_not_clean": "26 connections are not routed; 18 DRC warnings (track_dangling)",
                   "partial": "stages schematic, floorplan ran; nothing was routed and no DRC was run", "failed": "the placement stage crashed"}[outcome],
        "stages_requested": stages, "stages_completed": ["schematic"] if outcome == "failed" else stages,
        "selection_applied": applied, "bridge_devices": devices, "statement": STATEMENT, "tools": TOOLS,
        "rule_set": {**RULE_SET, "design_rules": None if partial else {"path": f"{args.board}/board.kicad_dru", "sha256": "e" * 64}},
        "request": {"path": "requirements/board-request.json", "sha256": sha(request_path),
                    "fields_used": [f"switches.{side}.mpn", f"switches.{side}.package", "source.kind"] if side else [],
                    "fields_ignored": ["informative.currents"]},
        "not_driven_by_the_run": ["track and pour widths", "gate drive network", "spacing classes", "heat sink", "magnetics", "outline and stack-up"],
        "erc": {"executed": outcome != "failed", "errors": erc_errors, "warnings": erc_warnings, "excluded": 0, "by_type": {},
                "report": None, "latest": None, "report_sha256": None},
        "drc": ({"executed": True, "errors": 0, "warnings": 18 if outcome == "generated_not_clean" else 0, "excluded": 0,
                 "by_type": {"track_dangling": 18} if outcome == "generated_not_clean" else {}, "schematic_parity_errors": 0,
                 "unconnected_items": 26 if outcome == "generated_not_clean" else 0, "report": None, "latest": None, "report_sha256": None}
                if routed else {"executed": False}),
        "netlist_equality": {"executed": routed, **({"model_schematic_board_equal": True, "schematic_mismatches": 0, "board_mismatches": 0} if routed else {})},
        "exports": {"executed": routed, "status": "passed" if routed else None},
        "files": files, "wall_time_s": {"total": 1.5}, "timestamps": {"started_utc": "2026-12-15T10:00:00Z", "finished_utc": "2026-12-15T10:00:02Z"},
        "project_dir": str(project)}
    if routed:
        stopped = "wall_time_limit" if args.board == "control" and outcome == "generated_not_clean" else "completed"
        summary["routing"] = {"connections_total": 1203, "connections_open": 26 if outcome == "generated_not_clean" else 0, "open_nets": [],
                              "tracks": 2501, "vias": 436, "pours": 22,
                              "budget": {"time_budget_s": float(args.time_budget) if args.time_budget else 6000.0, "work_budget_expansions": None},
                              "expansions": 123456, "stopped_by": stopped, "counts_depend_on_machine_speed": stopped != "completed"}
    if outcome == "failed":
        summary["failed_stage"] = "floorplan"
    if scenario == "mismatch":
        summary["outcome"] = "generated_not_clean"
    (project / f"summary_{args.board}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"time budget {args.time_budget or 'default'} s", file=sys.stderr)
    return out(summary, EXIT[outcome])


def main(argv=None) -> int:
    scenario = os.environ.get("FAKE_AIPE_PCB", "clean")
    parser = argparse.ArgumentParser(prog="aipe-pcb")
    parser.add_argument("--version", action="store_true")
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("doctor")
    p.add_argument("--require-kicad", action="store_true")
    p = sub.add_parser("new-project")
    p.add_argument("--project-dir", required=True)
    p.add_argument("--request")
    p = sub.add_parser("build")
    p.add_argument("--project-dir", required=True)
    p.add_argument("--board", required=True)
    p.add_argument("--stages")
    p.add_argument("--time-budget")
    p.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    if args.version:
        print(f"aipe-pcb {TOOLS['aipe_pcb_agent']}")
        return 0
    if args.command == "doctor":
        if scenario == "no_kicad":
            return out({"outcome": "not_executed", "reason": "KiCad 10 was not found", "can_generate_boards": False,
                        "missing_for_board_generation": ["KiCad 10 (kicad-cli)", "pcbnew"], "tools": {**TOOLS, "kicad": None, "pcbnew": None}},
                       3 if args.require_kicad else 0)
        return out({"outcome": "ready", "reason": "KiCad 10 found", "can_generate_boards": True, "missing_for_board_generation": [], "tools": TOOLS}, 0)
    if args.command == "new-project":
        return new_project(args, scenario)
    if args.command == "build":
        return build(args, scenario)
    parser.error("no command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
