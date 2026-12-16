# 10 kW DAB run on Linux: the reference continuous integration compares with

This folder is one execution of `examples/dab-10kw/specification.yaml`, produced **in CI** by
`.github/workflows/reference.yml` and exported with `aipe-workflows export`. Nothing in it was run or edited by hand.
Continuous integration repeats the same run on every pull request and push and fails if any output value differs from
this one by more than the tolerance in `tolerances.json` (1e-6 relative for every computed value; the only entries
there are run records of the PCB builds that are not compared, see below).

| | |
| --- | --- |
| Produced | 2026-12-15, GitHub `ubuntu-24.04` runner (image 20261129.29.1, x86_64), Python 3.11.18 |
| Engine | AIPE-Workflows 0.5.1, at the commit named in the commit message that added this folder |
| Tools | ngspice 42 (apt `42+ds-3build1`), Gmsh 4.15.2 (wheel), Elmer FEM 26.2 (ElmerCSC PPA build `9.0-0ppa0-202612141102`), FreeCAD 1.1.3 (conda-forge `py311h1922e53_0`), KiCad 10.0.9 (KiCad PPA) |
| Capabilities | AIPE-Core v0.2.3, AIPE-Registry v0.3.5, AIPE-Electrical-Design v0.6.0, AIPE-Thermal-Design v0.3.2, AIPE-Semiconductor-Database v3.4.1, AIPE-Magnetics-Database v0.5.0, AIPE-Magnetics-Design v0.8.0, AIPE-Field-Simulation v0.3.0, AIPE-CAD-Agent v0.3.0, AIPE-PCB-Agent v0.4.1 (in an environment of its own, called through `aipe-pcb`) |
| Where that is recorded | `environment.json` (tool versions, `checkouts` with tag and commit, `aipe_distributions`) and `ci-environment.json` (package builds, runner image) |

## What was executed and what was not

Fifteen tasks executed: `requirements`, `analytic-sps`, `circuit-sim-level1`, `circuit-sim-level1-convergence`,
`circuit-sim-level2`, `control-baseline`, `magnetics-transformer-design`, `semiconductor-screening`,
`thermal-cooling-design`, `fem-transformer-window`, `fem-heatsink`, `cad-transformer`, `cad-heatsink`,
`pcb-primary-devices`, `pcb-secondary-devices`.

The two `pcb-*-devices` tasks are **partial builds, not boards**: AIPE-PCB-Agent placed the devices this run selected
(C4MS047120K on the primary board, C3M0025065K on the secondary board, each replacing the requirement file's default)
and ran ERC, which found no error and no warning. Nothing was routed and no DRC was run.

Three tasks were **not executed** and have no result here: `pcb-primary-routed`, `pcb-secondary-routed`,
`pcb-control-routed`. They are the long-running builds of the routed boards (40 to 100 minutes each) and are started
only with `run --with-long`; `run.json` records each as `blocked` with the reason `long-running task not started`.
`verification.json` shows the gates `analytical`, `software`, `circuit_simulation` and `field_simulation` as `pass`
and `cad_pcb` as `partial`: the CAD tasks and the partial builds ran, no routed board exists in this run. Had the
routed boards been built, the gate would read `fail`: no board of AIPE-PCB-Agent v0.4.1 is free of open connections
(CHANGELOG.md, 0.5.1, gives the counts of the builds made in CI).
The three gates that need a person or a laboratory are `not_run`. The run status is `completed_with_blocked`.

Every number is a model result (analytical correlation, manufacturer data or executed simulation). None is a
measurement.

## How far it reproduces, as observed

- **Two runs on separate runners, same commit, same day** (`two-run-spread/`): 3 374 values in 15 tasks; 3 359 are
  identical (a difference below 1e-12 relative counts as identical), including every FEM and CAD value and every
  result of the PCB builds (devices, ERC counts, stages, tool versions). Of the 15 that differ, 12 are run records of
  the two PCB builds: start and finish times, stage durations (about 30 % apart in this pair) and the time-stamped
  directory of the ERC report. The other 3 are computed values of `control-baseline` (gain crossover frequency and
  phase margin of the no-load voltage loop), which differ by 2e-11 and 7e-12 relative: rounding in a numerical root
  search, first seen on 2026-12-15 between runners; the same three values differed by the same amount from the
  previous reference. In the four earlier pairs of runs (2026-12-14 and 2026-12-15) all computed values were
  identical.
- **Two builds of the Elmer nightly package** (`202612111420` on 2026-12-13 and `202612141102` on 2026-12-14): the
  ten FEM quantities that the acceptance check prints with ten significant digits are the same in both. The other
  FEM values were not compared across the two builds.
- Not observed: another runner image, another ngspice, Gmsh, FreeCAD or KiCad build, another CPU architecture.

So `tolerances.json` gives no computed quantity a tolerance above 1e-6: a tolerance is the observed spread with a
margin, and the largest observed spread of a result is 2e-11, five orders of magnitude inside 1e-6. It lists, for the two PCB builds, `timestamps.*`,
`wall_time_s.*` and `erc.report` as not compared, each with the observed difference and the reason: they say when and
where the build ran, not what it produced. When a solver or image update moves a value, `aipe-workflows compare`
prints the changed tool and package versions before the values; the remedy then is a new reference from
`reference.yml` (a line in `tools/ci/reference-request.txt` on a `reference/...` branch) or, if the spread persists
between runs, an entry in `tolerances.json` with the observed spread and its reason. Not compared at all, by the rule
of `compare`: file paths, SHA-256 values of generated files (a STEP, mesh or KiCad file is not byte-stable), ids,
timestamps under the usual key names and run times; CAD results are compared through volume, bounding box, mass and
body counts.

## Reading it

- `run.json` — task statuses; all paths are relative to this folder.
- `tasks/<task>/envelope.json` — one execution envelope per executed task (tool and model versions, outputs,
  verification metrics, hashed artifacts). A path below the run directory is written as `${RUN_DIR}/...`.
- `state/state-NNN.json` — the Engineering State after each task; each validated against AIPE-Core v0.2.3.
- `report/report.md` — the assembled review package.
- `OMITTED.json` — the 131 bulk files (waveform datasets, raw ngspice output, meshes, solver fields, CAD bodies,
  KiCad schematics, boards and libraries; 155 MB) that are not in this export, each with size and SHA-256. Because they are absent, `aipe-workflows verify`
  on this folder lists them as missing artifacts; on the run directory in CI it reported none.
- `two-run-spread/` — the value-by-value comparison of this run with the second run of the same workflow.
- `tolerances.json` — the tolerances of the comparison, and nothing else.

## Known limitation

Files written by the specialist tools themselves (ngspice run records, FEM case files, CAD metadata, PCB records) and the
interpreter path in `environment.json` contain absolute paths of the CI runner (`/home/runner/...`). They are hashed
artifacts of the tools that wrote them and are not rewritten here.
