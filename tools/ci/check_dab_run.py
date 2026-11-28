#!/usr/bin/env python3
"""Acceptance check of a 10 kW DAB run against what this repository claims about it.

    python tools/ci/check_dab_run.py RUN_DIR [--recorded examples/dab-10kw/results] [--tags tools/ci/release-tags.json]

Exits non-zero, listing every violated expectation, unless all of these hold:

1. the nine tasks that depend only on released capabilities executed, and the five that depend on capabilities
   without a tagged release (FEM, CAD, PCB) are recorded as blocked with a reason, without an envelope;
2. the gates say the same: analytical, software and circuit_simulation pass; field_simulation and cad_pcb are
   blocked; the three human / laboratory gates are not_run;
3. every checkout the run recorded is exactly at the release tag named in ``release-tags.json`` (and at the commit,
   where one is given there) and unmodified, and the installed package versions match;
4. no file the engine wrote contains the absolute location of the run directory;
5. against the run recorded on Windows with ngspice 47: the design decisions are identical and the headline
   quantities agree within the tolerances below.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXECUTED = ["requirements", "analytic-sps", "circuit-sim-level1", "circuit-sim-level1-convergence", "circuit-sim-level2", "control-baseline",
            "magnetics-transformer-design", "semiconductor-screening", "thermal-cooling-design"]
NOT_EXECUTED = ["fem-transformer-window", "fem-heatsink", "cad-transformer", "cad-heatsink", "pcb-erc-drc"]
GATES = {"analytical": "pass", "software": "pass", "circuit_simulation": "pass", "field_simulation": "blocked", "cad_pcb": "blocked",
         "engineering_review": "not_run", "experimental": "not_run", "hardware_qualification": "not_run"}

# Design decisions: must be identical on both platforms.
DECISIONS = {
    "magnetics-transformer-design": ["selected_core", "turns_primary", "turns_secondary"],
    "semiconductor-screening": ["primary_part_number", "secondary_part_number", "primary_worst_case_switch", "secondary_worst_case_switch"],
    "thermal-cooling-design": ["best_option", "worst_bridge", "stage_a_knee_candidate.candidate_id"],
}
# Headline quantities and the relative tolerance between ngspice 42 (Linux) and ngspice 47 (Windows).
# Port powers, currents and everything derived from them agree to 1e-4. Losses are small differences of the
# port powers (Level 2: about 130 W of 9.7 kW), so their tolerance is looser.
HEADLINE = {
    "analytic-sps": {"power_W": 1e-12, "phi_deg": 1e-12, "i_L_rms_A": 1e-12, "i_L_peak_A": 1e-12},
    "circuit-sim-level1": {"p_in_W": 1e-4, "p_out_W": 1e-4, "i_L_rms_A": 1e-4, "i_L_peak_A": 1e-4, "i_s_rms_A": 1e-4},
    "circuit-sim-level2": {"p_in_W": 1e-4, "p_out_W": 1e-4, "efficiency": 1e-4, "i_L_rms_A": 1e-4, "i_L_peak_A": 2e-4, "i_s_rms_A": 1e-4,
                           "measured_phase_shift_deg": 1e-4, "loss_W": 5e-3},
    "control-baseline": {"current_loop_crossover_Hz": 1e-9, "current_loop_phase_margin_deg": 1e-9, "voltage_loop_crossover_Hz": 1e-9,
                         "voltage_loop_phase_margin_deg": 1e-9},
    "magnetics-transformer-design": {"core_loss_W": 1e-5, "copper_loss_W": 1e-5, "total_loss_W": 1e-5, "flux_density_peak_T": 1e-5,
                                     "leakage_inductance_H": 1e-9, "hot_spot_temperature_rise_K": 1e-5},
    "semiconductor-screening": {"primary_loss_W": 1e-3, "secondary_loss_W": 1e-3, "semiconductor_loss_total_W_at_tj": 1e-3},
    "thermal-cooling-design": {"tj_max_best_option_C": 1e-3},
}


def _get(data, dotted):
    for key in dotted.split("."):
        data = data[key]
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir")
    parser.add_argument("--recorded", default="examples/dab-10kw/results")
    parser.add_argument("--tags", default="tools/ci/release-tags.json")
    args = parser.parse_args()
    run_dir = Path(args.run_dir)
    problems: list[str] = []

    def expect(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    tasks = run["tasks"]
    expect(run["status"] == "completed_with_blocked", f"run status is {run['status']}, expected completed_with_blocked")
    expect(sorted(tasks) == sorted(EXECUTED + NOT_EXECUTED), f"unexpected task set: {sorted(tasks)}")
    for task_id in EXECUTED:
        record = tasks.get(task_id, {})
        # "reused" is an executed task whose unchanged checkpoint was kept when the run was resumed
        expect(record.get("status") in ("completed", "reused"), f"{task_id}: status {record.get('status')} ({record.get('message')}), expected completed")
        expect((run_dir / "tasks" / task_id / "envelope.json").is_file(), f"{task_id}: no envelope")
    for task_id in NOT_EXECUTED:
        record = tasks.get(task_id, {})
        expect(record.get("status") == "blocked", f"{task_id}: status {record.get('status')}, expected blocked (not executed)")
        expect(bool(record.get("message")), f"{task_id}: blocked without a reason")
        expect(not (run_dir / "tasks" / task_id / "envelope.json").exists(), f"{task_id}: has an envelope although it was not executed")

    gates = {g: s["status"] for g, s in json.loads((run_dir / "verification.json").read_text(encoding="utf-8"))["gates"].items()}
    expect(gates == GATES, f"gate statuses {gates}, expected {GATES}")

    environment = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    wanted = json.loads(Path(args.tags).read_text(encoding="utf-8"))
    checkouts = {c["name"]: c for c in environment.get("checkouts", [])}
    for name, release in wanted["repositories"].items():
        c = checkouts.get(name)
        expect(c is not None, f"checkout {name} was not recorded by the run")
        if c:
            expect(c["tag"] == release["tag"], f"{name}: checked out at tag {c['tag']} ({c['commit']}), expected {release['tag']}")
            if release.get("commit"):  # a repository whose history may still be rewritten is pinned by tag name only
                expect(c["commit"] == release["commit"], f"{name}: commit {c['commit']}, expected {release['commit']} for {release['tag']}")
            expect(c["dirty"] is False, f"{name}: checkout is modified")
    for dist, version in wanted["distributions"].items():
        got = environment.get("aipe_distributions", {}).get(dist)
        expect(got == version, f"installed {dist} is {got}, expected {version}")

    location = str(run_dir.resolve())
    for path in [run_dir / "run.json", run_dir / "plan.json", run_dir / "verification.json", run_dir / "artifacts" / "index.json",
                 *sorted(run_dir.glob("tasks/*/envelope.json")), *sorted(run_dir.glob("state/*.json"))]:
        if path.is_file():
            expect(location not in path.read_text(encoding="utf-8"), f"{path.relative_to(run_dir)} contains the absolute run directory")

    recorded = Path(args.recorded)
    rows = []
    for task_id, keys in DECISIONS.items():
        new = json.loads((run_dir / "tasks" / task_id / "envelope.json").read_text(encoding="utf-8"))["outputs"]
        old = json.loads((recorded / task_id / "envelope.json").read_text(encoding="utf-8"))["outputs"]
        for key in keys:
            a, b = _get(old, key), _get(new, key)
            expect(a == b, f"{task_id}.{key}: recorded {a!r}, this run {b!r} (design decisions must be identical)")
            rows.append((task_id, key, a, b, "identical" if a == b else "DIFFERENT"))
    for task_id, keys in HEADLINE.items():
        new = json.loads((run_dir / "tasks" / task_id / "envelope.json").read_text(encoding="utf-8"))["outputs"]
        old = json.loads((recorded / task_id / "envelope.json").read_text(encoding="utf-8"))["outputs"]
        for key, tolerance in keys.items():
            a, b = float(_get(old, key)), float(_get(new, key))
            rel = abs(a - b) / max(abs(a), abs(b), 1e-300)
            expect(rel <= tolerance, f"{task_id}.{key}: recorded {a!r}, this run {b!r}, relative difference {rel:.3g} > {tolerance:g}")
            rows.append((task_id, key, a, b, f"{rel:.2e} (limit {tolerance:g})"))

    print("| task | quantity | recorded (Windows, ngspice 47) | this run | relative difference |")
    print("|---|---|---:|---:|---|")
    for task_id, key, a, b, verdict in rows:
        fmt = (lambda v: f"{v:.8g}") if isinstance(a, float) else str
        print(f"| {task_id} | {key} | {fmt(a)} | {fmt(b)} | {verdict} |")
    print()
    if problems:
        print(f"{len(problems)} expectation(s) violated:")
        for p in problems:
            print("  - " + p)
        return 1
    print(f"All expectations hold: {len(EXECUTED)} tasks executed, {len(NOT_EXECUTED)} reported as not executed, "
          f"{len(wanted['repositories'])} checkouts at their release tags, {len(rows)} quantities within tolerance of the recorded run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
