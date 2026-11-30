# 10 kW DAB run on Linux against tagged releases

This folder is one execution of `examples/dab-10kw/specification.yaml`, exported with `aipe-workflows export`.
Continuous integration repeats the same run on every push and fails if any output value differs from this one by more
than 1e-6 (relative).

| | |
| --- | --- |
| Produced | 2026-11-28, clean Ubuntu 24.04 container (x86_64), Python 3.11.18 |
| Engine | AIPE-Workflows 0.2.0 |
| Solver | ngspice 42 (`apt-get install ngspice`), qualified by the doctor's RC step test |
| Capabilities | AIPE-Core v0.1.0, AIPE-Registry v0.1.0, AIPE-Electrical-Design v0.2.0, AIPE-Thermal-Design v0.2.0, AIPE-Simulation-Skills v0.2.1, AIPE-Semiconductor-Database v3.2.0, AIPE-Magnetics-Database v0.3.0, AIPE-Magnetics-Design v0.3.0 |
| Where that is recorded | `environment.json`: `checkouts` (repository, tag, commit, unmodified) and `aipe_distributions` (installed versions) |

> This folder is the nine-task run of 2026-11-28 and is kept as the regression reference for those nine tasks. Since
> 0.3.0 continuous integration also executes the four FEM and CAD tasks; their results are in the CI artifact
> `dab-10kw-ci-evidence`, not here, and the statement below about them describes this run only.

## What was executed and what was not

Nine tasks executed: `requirements`, `analytic-sps`, `circuit-sim-level1`, `circuit-sim-level1-convergence`,
`circuit-sim-level2`, `control-baseline`, `magnetics-transformer-design`, `semiconductor-screening`,
`thermal-cooling-design`.

Five tasks were **not executed** and have no result here: `fem-transformer-window`, `fem-heatsink`,
`cad-transformer`, `cad-heatsink`, `pcb-erc-drc`. They need AIPE-Field-Simulation, AIPE-CAD-Agent and
AIPE-PCB-Agent, which have no tagged release, plus Gmsh, Elmer, FreeCAD and KiCad. `run.json` records each as
`blocked` with the reason; `verification.json` shows the `field_simulation` and `cad_pcb` gates as `blocked`, not
passed. The run status is `completed_with_blocked`.

## Reading it

- `run.json` — task statuses; all paths are relative to this folder.
- `tasks/<task>/envelope.json` — one execution envelope per executed task (tool and model versions, outputs,
  verification metrics, hashed artifacts). A path below the run directory is written as `${RUN_DIR}/...`.
- `state/state-NNN.json` — the Engineering State after each task; each validates against AIPE-Core v0.1.0.
- `report/report.md` — the assembled review package.
- `OMITTED.json` — the 15 bulk files (waveform datasets, raw ngspice output; 94 MB) that are not in this export,
  each with size and SHA-256. Because they are absent, `aipe-workflows verify` on this folder lists them as
  missing artifacts; on the original run directory it reported none.

## Known limitation

The engine's own records carry no machine path. Files written by the specialist tools themselves
(`tasks/*/ngspice/run.json` and `summary.json`, `tasks/control-baseline/**`, one description string in
`magnetics-design-result.json`) and the Python interpreter path in `environment.json` still contain the absolute
path of the container this ran in. Those files are hashed artifacts of the tools that wrote them and are not
rewritten here; removing the paths at the source is a change for AIPE-Simulation-Skills and AIPE-Magnetics-Design.
