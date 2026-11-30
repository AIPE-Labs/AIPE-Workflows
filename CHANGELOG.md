# Changelog

All notable changes to AIPE-Workflows. Versions follow semantic versioning; before 1.0 a minor version may change
formats.

## 0.3.0 — 2026-11-30

The FEM and CAD tasks of the DAB workflow run in continuous integration: 13 of 14 tasks are now executed on a clean
Linux runner against tagged releases. Only the PCB check remains not executed.

Additionally runs against: AIPE-Field-Simulation v0.2.0, AIPE-CAD-Agent v0.2.0; Gmsh 4.15.2 (wheel), Elmer FEM from
the ElmerCSC PPA (a rolling nightly; 26.2, package `9.0-0ppa0-202611281412~31443fb3b` in the first runs), FreeCAD
1.1.3 from conda-forge.

### Added

- CI installs Elmer, the Gmsh wheel's libraries and FreeCAD, and executes `fem-transformer-window`, `fem-heatsink`,
  `cad-transformer` and `cad-heatsink`. The whole workflow takes about 90 seconds on the runner.
- `tools/ci/check_dab_run.py` requires thirteen executed tasks, the `field_simulation` gate at `pass` and `cad_pcb` at
  `partial`, and checks FEM and CAD headline quantities against the run recorded on Windows: FEM within the spread
  between the two mesh levels of that record (leakage and magnetising inductance 3 %, hot-spot rise and thermal
  resistances 1 %), CAD within 1e-6.
- CI prints the complete value-by-value comparison with the Windows record and records the Elmer package version.

### Changed

- `tools/ci/release-tags.json`: AIPE-Field-Simulation and AIPE-CAD-Agent at v0.2.0; AIPE-Electrical-Design pinned by
  commit again (f666877, after its history was rewritten).
- The manifests of AIPE-Field-Simulation and AIPE-CAD-Agent are validated from their tagged releases.
- Documentation states thirteen executed tasks and one recorded-only task.

### Not changed

- `examples/dab-10kw/results-linux` remains the nine-task reference of 2026-11-28; CI still requires every one of its
  values to be reproduced within 1e-6. No committed Linux reference exists for the FEM and CAD tasks: their results
  are in the CI artifact of each run.

## 0.2.1 — 2026-11-28

### Fixed

- The repository had no `LICENSE` file: MIT was declared in `pyproject.toml`, `aipe.yaml` and the README, but the
  licence text was not there, so v0.2.0 did not actually give anyone the MIT terms. `LICENSE` (MIT, AIPE
  contributors) is added, shipped in the built distributions, and a test fails if it is missing or no longer agrees
  with the declarations.
- A checkpoint was reused after a specialist package or a solver had been upgraded, because the input hash held only
  the adapter's hand-maintained version. The hash now also covers the installed version of the engine and of every
  package the adapter declares (`TaskAdapter.distributions`), the commit of a data checkout the adapter reads
  (semiconductor records, PCB boards) and the version of every external tool the task names. `run.json` records
  these per task as `dependency_versions`.
- The environment manifest was written once when a run was created and reused on every resume, so a tool installed
  later never unblocked its tasks. `plan`, `run` and `iterate` now inspect the environment on every invocation;
  earlier manifests are kept in `environment-history/`.
- `plan.json` of a resumed run contained the absolute path of earlier checkpoints.

### Changed

- Workflow definitions ship with the package: `workflows/converter_dab/` moved to
  `src/aipe_workflows/definitions/converter_dab/`. A non-editable install finds the DAB workflow by its id.
- Because the content of the input hash changed, checkpoints written by 0.2.0 are re-executed once when resumed
  with 0.2.1. Results are unaffected; `examples/dab-10kw/results-linux` (produced with 0.2.0) is unchanged and CI
  reproduces it with 0.2.1.

## 0.2.0 — 2026-11-28

First tagged release. The 10 kW DAB workflow is executed in continuous integration on a clean Linux runner against
tagged releases of every capability it calls, as far as released capabilities reach: nine of fourteen tasks,
requirements to heat-sink screening. The FEM, CAD and PCB tasks depend on capabilities without a tagged release and
are reported as not executed.

Runs against: AIPE-Core v0.1.0, AIPE-Registry v0.1.0, AIPE-Electrical-Design v0.2.0, AIPE-Thermal-Design v0.2.0,
AIPE-Simulation-Skills v0.2.1, AIPE-Semiconductor-Database v3.2.0, AIPE-Magnetics-Database v0.3.0,
AIPE-Magnetics-Design v0.3.0; ngspice 42.

### Added

- CI job that installs the tagged capabilities and ngspice, runs the DAB workflow, verifies it, checks the outcome
  with `tools/ci/check_dab_run.py` (executed and not-executed tasks, gates, release tags, relative paths, agreement
  with the Windows record) and compares every output with a committed reference.
- `examples/dab-10kw/results-linux`: the reference run on Linux, and `examples/dab-10kw/comparison-windows-vs-linux`:
  its value-by-value comparison with the run recorded on Windows. `docs/reproducibility.md` explains both.
- `aipe-workflows compare REFERENCE CANDIDATE`: compares the task outputs of two runs value by value.
- `aipe-workflows export RUN DEST`: copies a run without bulk solver data and lists what was left out with SHA-256.
- `run` and `status` print `executed`, `not_executed` (task and reason), `failed` and `gates`.
- The environment manifest records the installed version of every AIPE package and, for each checkout given with
  `--checkouts`, its release tag, commit and whether it was modified. `doctor` accepts `--checkouts`.
- `AGENTS.md`, `docs/review-2026-11.md`, `examples/dab-10kw/results/PROVENANCE.md`.

### Changed

- **Run record format.** `run.json` stores paths relative to the run directory and `run_dir` as `"."`. Envelopes and
  Engineering State versions write a file below the run directory as `${RUN_DIR}/...`; the engine expands it for
  adapters. Input hashes are computed on that form, so they no longer depend on the location of the run. Records
  written by 0.1.0 are still read. A run directory can be moved and then loaded, verified and resumed.
- The transformer-design adapter is `aipe_workflows.adapters.magnetics_design` and imports `aipe_magnetics_design.api`
  (AIPE-Magnetics-Design). `aipe_workflows.adapters.magnetics_database` remains as an alias until 0.3.0. Its evidence
  names `aipe.magnetics-design` as the tool. The FEM adapter reads core records from `aipe_magnetics_database`.
- A completed task that does not produce an output declared in `workflow.yaml` fails
  (`declared_output_missing`). Undeclared additional outputs are allowed.
- An adapter that cannot be imported fails its task instead of crashing the run.
- Evidence written into the Engineering State names the actual engine version and the AIPE-Labs repositories.
- Repository address, Core schema identifiers and schema `$id`s point at AIPE-Labs. `aipe.yaml` lists
  `aipe.magnetics-design` as a dependency and states what CI does and does not reproduce.
- `tools/acceptance/sources.json` (Windows harness) names AIPE-Labs and the release tags. Not executed since the
  recorded result of 2026-10-21.
- The `simulation` extra no longer names `aipe-simulation-skills`; specialist packages are installed from their
  tagged releases.

### Removed

- `adapters.common.import_from_checkout` (unused).

### Not changed

- `examples/dab-10kw/results`, the run recorded on Windows on 2026-10-21, is kept exactly as recorded, including its
  absolute paths.

### Known limitations

- The FEM, CAD and PCB tasks have not been executed since 2026-10-21 and never outside one Windows workstation.
- A checkpoint is reused after an upgrade of a specialist package unless the adapter's own version changed; start a
  new run directory after changing installed packages (`docs/review-2026-11.md`, item 2). Fixed in 0.2.1.
- Files written by the specialist tools inside a run still contain absolute paths.

## 0.1.0 — 2026-10-21

Untagged development state: engine, ten adapters, the DAB workflow definition and the results recorded on Windows.
