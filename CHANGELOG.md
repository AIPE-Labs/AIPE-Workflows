# Changelog

All notable changes to AIPE-Workflows. Versions follow semantic versioning; before 1.0 a minor version may change
formats.

## Unreleased

### Fixed

- **The acceptance step of CI could not fail the job from 0.2.0 to 0.3.0.** The step ran
  `python tools/ci/check_dab_run.py ../run | tee ../acceptance.md` under GitHub's default shell, which has no
  `pipefail`, so the step took the exit status of `tee`. The check ran and printed its result, and a violated
  expectation (wrong release tag or commit, a task not executed, a gate status, a headline quantity outside its
  tolerance) would not have stopped a merge. The logs of the CI runs behind v0.2.0, v0.2.1 and v0.3.0 each show
  "All expectations hold", so no released version passed with a violation. The first violation the check ever printed
  was on 2026-12-12 (the moved AIPE-CAD-Agent tag, below), and the job stayed green. Every step now runs with
  `bash -eo pipefail`, the acceptance step sets `pipefail` itself, and two tests fail if that is undone. The separate
  comparison with `examples/dab-10kw/results-linux` was never piped and has gated throughout.

### Changed

- `tools/ci/release-tags.json`: AIPE-CAD-Agent v0.2.0 is commit 4f5bfc3 (a50d311 before that repository's history
  rewrite; same tree). AIPE-Field-Simulation stays at 8c095c4 until its tag is moved; CI on main will then fail on
  that one expectation until the pin is updated.

### History rewrite of 2026-12-12

The history of this repository was rewritten on 2026-12-12 to remove a personal file-system path. Code and numerical
results are unchanged.

- **What was replaced.** In 61 places in 14 files under `examples/dab-10kw/results/` (the run recorded on Windows on
  2026-10-21), the account directory of an absolute Windows path, in its full and its short form, became `user`. The
  rest of each path was kept. No file was deleted or renamed.
- **Twelve recorded hash strings were replaced as well**, because the files they describe changed:
  - 7 SHA-256 digests of files (the five FEM `case.json` and the two FEM `summary.json`), written in
    `fem-*/fem/summary.json`, `fem-*/envelope.json`, `engineering-state-final.json` and `report.json`. Each was
    recomputed from the rewritten file in the convention of the record (the digest of the file with CRLF line
    endings, as on the recording machine).
  - 5 canonical hashes of Engineering State versions 8 to 12, written in `report.json` and, for version 8, in
    `pcb-erc-drc/envelope.json`. They were recomputed by replaying the state chain from
    `requirements/initial-state.json` through the stored envelopes; before the rewrite the same replay reproduced
    all 13 recorded state hashes and the stored final state exactly.
  - After the rewrite the same 84 files of that folder verify against a recorded SHA-256 as before, and the replay
    reproduces all 13 state hashes, on the tree of every rewritten release commit.
- **Not verifiable before or after, and left untouched:** `source_state_sha256` values in envelopes that refer to
  intermediate states of other run chains, which are not stored in the repository.
- **Checked:** 3,250 output values in 14 tasks are identical before and after; 44 commits before and after, with the
  same authors, dates, subjects and bodies in the same order. All commit ids changed, and 22 commits that carried a
  GitHub signature no longer do.
- **Ids.** main and v0.3.0: 436d5dc8c1d6589d8380f4667e389a834fbf6e53 became
  1c237d7106a7cd5cdd9e8878f83febce64c73f4b. v0.3.0 was recreated as a Release on the new commit. The tags and Releases
  v0.2.0 and v0.2.1 were removed by the owner's decision and not recreated; their commits remain in the history of
  main as a1063ce237908e83a19212720b4f5d1f065e1433 (was 75b4c9fae576a96d64c12bdc7a3b1270327b1538) and
  483e97f1bd30ec28a6d888c8e237f17b8055296e (was 8e1438d65e4d955e61b3411ba49abf63ba25b8db). The complete old-to-new
  map of all 44 commits is `docs/history-rewrite-2026-12-commit-map.txt`.
- **Still as recorded:** the host name of the recording machine and its workspace path on drive D.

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
