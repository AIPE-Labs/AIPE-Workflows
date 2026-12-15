# 10 kW DAB run on Linux: the reference continuous integration compares with

This folder is one execution of `examples/dab-10kw/specification.yaml`, produced **in CI** by
`.github/workflows/reference.yml` and exported with `aipe-workflows export`. Nothing in it was run or edited by hand.
Continuous integration repeats the same run on every pull request and push and fails if any output value differs from
this one by more than the tolerance in `tolerances.json` (1e-6 relative for every value; no quantity needs more, see
below).

| | |
| --- | --- |
| Produced | 2026-12-14, GitHub `ubuntu-24.04` runner (image 20261129.29.1, x86_64), Python 3.11.18 |
| Engine | AIPE-Workflows 0.4.0, at the commit named in the commit message that added this folder |
| Tools | ngspice 42 (apt `42+ds-3build1`), Gmsh 4.15.2 (wheel), Elmer FEM 26.2 (ElmerCSC PPA build `9.0-0ppa0-202612141102`), FreeCAD 1.1.3 (conda-forge `py311h1922e53_0`) |
| Capabilities | AIPE-Core v0.2.3, AIPE-Registry v0.3.5, AIPE-Electrical-Design v0.6.0, AIPE-Thermal-Design v0.3.2, AIPE-Semiconductor-Database v3.4.1, AIPE-Magnetics-Database v0.5.0, AIPE-Magnetics-Design v0.8.0, AIPE-Field-Simulation v0.3.0, AIPE-CAD-Agent v0.3.0 |
| Where that is recorded | `environment.json` (tool versions, `checkouts` with tag and commit, `aipe_distributions`) and `ci-environment.json` (package builds, runner image) |

## What was executed and what was not

Thirteen tasks executed: `requirements`, `analytic-sps`, `circuit-sim-level1`, `circuit-sim-level1-convergence`,
`circuit-sim-level2`, `control-baseline`, `magnetics-transformer-design`, `semiconductor-screening`,
`thermal-cooling-design`, `fem-transformer-window`, `fem-heatsink`, `cad-transformer`, `cad-heatsink`.

One task was **not executed** and has no result here: `pcb-erc-drc` (neither KiCad nor AIPE-PCB-Agent is installed
in CI). `run.json` records it as `blocked` with the reason; `verification.json` shows the gates `analytical`,
`software`, `circuit_simulation` and `field_simulation` as `pass` and `cad_pcb` as `partial`, not passed. The three
gates that need a person or a laboratory are `not_run`. The run status is `completed_with_blocked`.

Every number is a model result (analytical correlation, manufacturer data or executed simulation). None is a
measurement.

## How far it reproduces, as observed

- **Two runs on separate runners, same commit, same day** (`two-run-spread/`): 3 208 values in 13 tasks, all identical
  (a difference below 1e-12 relative counts as identical), including every FEM and CAD value. The workflow that
  produced this folder was run twice on 2026-12-14; the four runs agree in all 3 208 values.
- **Two builds of the Elmer nightly package** (`202612111420` on 2026-12-13 and `202612141102` on 2026-12-14): the
  ten FEM quantities that the acceptance check prints with ten significant digits (leakage and magnetising
  inductance, hot-spot rise, thermal resistances, and others) are the same in both. The other FEM values were not
  compared across the two builds.
- Not observed: another runner image, another ngspice, Gmsh or FreeCAD build, another CPU architecture.

So `tolerances.json` lists no quantity: a tolerance is the observed spread with a margin, and the observed spread is
zero. When a solver or image update moves a mesh-dependent value, `aipe-workflows compare` prints the changed tool and
package versions before the values; the remedy then is a new reference from `reference.yml` (a line in
`tools/ci/reference-request.txt` on a `reference/...` branch) or, if the spread persists between runs, an entry in
`tolerances.json` with the observed spread and its reason. Not compared at all, by the rule of `compare`: file
paths, SHA-256 values of generated files (a STEP or mesh file is not byte-stable), ids, timestamps and run times;
CAD results are compared through volume, bounding box, mass and body counts.

## Reading it

- `run.json` — task statuses; all paths are relative to this folder.
- `tasks/<task>/envelope.json` — one execution envelope per executed task (tool and model versions, outputs,
  verification metrics, hashed artifacts). A path below the run directory is written as `${RUN_DIR}/...`.
- `state/state-NNN.json` — the Engineering State after each task; each validated against AIPE-Core v0.2.3.
- `report/report.md` — the assembled review package.
- `OMITTED.json` — the 46 bulk files (waveform datasets, raw ngspice output, meshes, solver fields, CAD bodies;
  148 MB) that are not in this export, each with size and SHA-256. Because they are absent, `aipe-workflows verify`
  on this folder lists them as missing artifacts; on the run directory in CI it reported none.
- `two-run-spread/` — the value-by-value comparison of this run with the second run of the same workflow.
- `tolerances.json` — the tolerances of the comparison, and nothing else.

## Known limitation

Files written by the specialist tools themselves (ngspice run records, FEM case files, CAD metadata) and the
interpreter path in `environment.json` contain absolute paths of the CI runner (`/home/runner/...`). They are hashed
artifacts of the tools that wrote them and are not rewritten here.
