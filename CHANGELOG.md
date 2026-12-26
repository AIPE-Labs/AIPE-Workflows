# Changelog

All notable changes to AIPE-Workflows. Versions follow semantic versioning; before 1.0 a minor version may change
formats.

## Unreleased

<<<<<<< HEAD
### Corrected statements of the DAB example (text only; no task, model, number or reference changed)

- **"ZVS" in the example meant the ZVS current condition, and one read-out was mislabelled.** The example README
  called `v_ds_before_turn_on` of aipe-electrical v0.6.0 the "drain-source voltage just before turn-on" and concluded
  "i.e. ZVS". The tool takes that value where the gate voltage crosses half its amplitude, when the channel already
  conducts, and its ZVS overview is a test of the current direction at the centre of the dead time. Reproduced on
  2026-12-26 with the example's Level 2 circuit: at 8° phase shift (about 3.0 kW) the read-out is 1.3 V and all eight
  switches are flagged, while the incoming switch of the 800 V bridge turns on at up to 276 V. The README now names
  the read-out for what it is, gives the voltage before the gate ramp at the nominal point (−3.8 V and −6.8 V, body
  diode conducting, from a separate run), says "ZVS current condition met" where it said "ZVS", and states that the
  condition is necessary only. At the nominal point the conclusion itself holds.
- **The 200 ns dead time limits soft switching of the 800 V bridge** to roughly the upper half of the power range at
  400 V output (research topic `topics/002-dab-soft-switching-range` in FulongLi/AIPE-Research, commit `789549f`;
  a model result confirmed by circuit simulation, not a measurement). The README says so. The specification's
  sentence that light-load ZVS loss "is reported" is not met by the present flag; the README states this, and the
  specification text is left as it is until the next release of the example, because it is part of the reference.
- **Stored-energy conditions.** The device shortlist gave the 37 µJ of C4MS047120K as "0–800 V"; it is at 1000 V.
  The comment of the Level 2 circuit file derived 187 pF from 60 µJ of C3M0040120K "0-800 V"; that energy is at
  1000 V too, the energy-related capacitance is 127 pF, and 83 pF for the selected C4MS047120K. Labels corrected; the
  187 pF and every result computed with it are unchanged and now described as overstating the capacitance.

Open for the next release of the example (numbers will move, reference to be regenerated): output capacitance per
bridge from the energy-related value of the selected devices; the engine's own voltage read-out before and during
the gate ramp next to the tool's; the dead time, chosen together with a shoot-through check.
=======
### CI

- **Gmsh is pinned to 4.15.2** in the CI environment and in the install line of `docs/reproducibility.md`. Gmsh was
  not pinned (AIPE-Field-Simulation v0.3.0 asks for `gmsh>=4.11`), and on 2026-12-26 CI installed the new major
  version 5.0.0. It meshes the heat sink differently (36 578 → 32 154 and 82 173 → 73 638 elements on the two mesh
  levels; hotspot thermal resistance 0.562266 → 0.562088 K/W), so 22 values of `fem-heatsink` fell outside the
  comparison with `examples/dab-10kw/results-linux`, which was made with 4.15.2. No tolerance and no check changed.
  The mesher is to be updated deliberately, together with the next regeneration of the reference.
>>>>>>> origin/main

## 0.5.1 — 2026-12-15

A correction of 0.5.0 on the side of the PCB tool, and the first routed boards built from this repository. No task,
model or tolerance of this engine changed.

### Fixed

- **With 0.5.0 a routed board could not be built as documented.** 0.5.0 pinned AIPE-PCB-Agent v0.4.0 and gave its
  install line in `docs/usage.md`. That wheel did not bring Shapely, which its copper stage needs, and its `doctor`
  nevertheless reported that boards could be generated. The first routed builds from this repository (weekly workflow,
  started by hand on 2026-12-15 after the release) therefore ended after a few minutes, all three with
  `failed at stage copper: ... ModuleNotFoundError: No module named 'shapely'`. The engine recorded them as failed
  tasks with that reason; nothing was reported as a board. The partial builds of every push were not affected (they
  stop before that stage), which is why the release checks of 0.5.0 were green. AIPE-PCB-Agent v0.4.1 makes Shapely a
  dependency and lets `doctor`, `build` and `verify` answer `not_executed` when a part is missing. This release pins
  v0.4.1 (`tools/ci/release-tags.json`, the CI setup, `docs/usage.md`); the adapter's input hash also covers the two
  new version fields `host_numpy` and `host_shapely`.

### Results: the three routed boards, built in CI with AIPE-PCB-Agent v0.4.1 and KiCad 10.0.9

One run of `.github/workflows/pcb-boards.yml` on 2026-12-15, one board per job, each for the devices the DAB run
selected. **No board is clean.** Each task is therefore recorded as failed and the gate `cad_pcb` reads `fail` for a
run that includes them: ran, not passed.

| Board | Outcome | Open connections | ERC errors / warnings | DRC errors / warnings | Parity errors | Router stopped by | Job time |
|---|---|---:|---:|---:|---:|---|---:|
| primary-power (C4MS047120K) | `generated_not_clean` | 26 of 757 | 0 / 0 | 0 / 18 (`track_dangling`) | 0 | `completed` | 27 min |
| secondary-power (C3M0025065K) | `generated_not_clean` | 23 of 772 | 0 / 0 | 0 / 18 (`track_dangling`) | 0 | `completed` | 33 min |
| control | `generated_not_clean` | 52 of 553 | 0 / 0 | 0 / 39 (`track_dangling`) | 0 | `wall_time_limit` | 54 min |

The two power boards' routers finished on their own; their open-connection counts equal those AIPE-PCB-Agent reports
from its own builds (26 and 23). The control board's router was stopped by its time limit, so its counts depend on the
speed of the machine (`routing.counts_depend_on_machine_speed` is true; AIPE-PCB-Agent has seen 24 to 61). These are
CAD statements about generated files under the recorded rule set, in AIPE-PCB-Agent's words: not a statement that a
board is correct, complete or manufacturable; nothing was fabricated, energised or measured. The routed boards are
not part of the Linux reference and are not compared with stored values.

### Changed

- `examples/dab-10kw/results-linux` was produced again by CI with AIPE-PCB-Agent v0.4.1 (its version and the two new
  tool fields are part of the partial builds' recorded outputs). Between the two runs behind it, three computed
  values of `control-baseline` (gain crossover frequency and phase margin of the no-load voltage loop) differ by
  2e-11 and 7e-12 relative: the first difference in a computed value seen between runners, five orders of magnitude
  inside the tolerance of 1e-6, which stays. All other computed values are identical; the run records of the PCB
  builds (times, durations, a time-stamped path) differ as before and stay listed as not compared.
- `tools/ci/record_ci_environment.py` also records the KiCad package build.

## 0.5.0 — 2026-12-15

The PCB stage follows the run: boards are generated by AIPE-PCB-Agent v0.4.0 for the devices the run selects, and
the task that checked boards made beforehand is gone. **No board is clean yet, and the `cad_pcb` gate says so.** No
value of the thirteen tasks up to CAD geometry changed. This section also holds what was merged after 0.4.0 without a
release (the thirteen-task Linux reference produced in CI, per-quantity tolerances in `compare`, long-running tasks).

### Added

- **PCB tasks of the DAB workflow through AIPE-PCB-Agent v0.4.0** (KiCad 10; called only through its `aipe-pcb`
  script, installed in an environment of its own). The workflow has 18 tasks (was 14):
  - `pcb-primary-devices`, `pcb-secondary-devices`: a partial build per power board for the device this run selected
    (the selected discrete device, not the top-ranked module; nominal bus voltage of the specification). Schematic,
    ERC and placement, about 80 seconds each in CI. The result is **not a board**: nothing is routed and no DRC is run.
    The task completes when the selected device is on the board and ERC has no error. Executed in every run.
  - `pcb-primary-routed`, `pcb-secondary-routed`, `pcb-control-routed`: a full build of one board each, 40 to 100
    minutes, marked long-running: a normal `run` does not start them and reports them as not executed; `run
    --with-long` does. A task completes only when the board is `generated_clean`. With open connections or any ERC or
    DRC finding it fails, with the counts kept. **Today every board has open connections** (AIPE-PCB-Agent's own
    measurements: 26, 23 and 24 to 61), so with `--with-long` the gate `cad_pcb` reads `fail`: ran, not passed.
    Without it the gate reads `partial`, as before.
  - Only the bridge MOSFETs of the boards follow the run. Track and pour widths, gate drive, spacing classes, heat
    sink and magnetics are AIPE-PCB-Agent's requirement-file values; each result lists them under
    `not_driven_by_the_run` and quotes AIPE-PCB-Agent's statement of what the result is and is not.
- `.github/workflows/pcb-boards.yml`: weekly and on request, one routed board per job, read-only, gating nothing.
  A green job means the build ran and its result was readable, not that the board is clean; the outcome with its
  counts is in the job summary.
- CI installs KiCad 10 (KiCad PPA, 25 seconds on the runner) and AIPE-PCB-Agent v0.4.0; the acceptance check requires
  fifteen executed tasks and checks each partial build (outcome `partial`, selected device on the board, ERC without
  errors, no DRC or routing result, made with the pinned release).

### Removed

- The task `pcb-erc-drc` and its adapter `aipe_workflows.adapters.pcb_agent`. It ran `kicad-cli` on three boards
  generated beforehand in an AIPE-PCB-Agent checkout, not on boards for the run's devices. Its only execution is in
  the Windows record of 2026-10-21, which stays as recorded. Run directories made with it keep their envelope; a
  resumed run no longer has the task.

### Added before this release, unreleased until now

- **The Linux reference `examples/dab-10kw/results-linux` holds all thirteen tasks that CI executes** (was nine: the
  FEM and CAD tasks were missing) **and is produced in CI.** New workflow `.github/workflows/reference.yml`: when
  `tools/ci/reference-request.txt` changes in a push to a branch named `reference/**`, two jobs on separate runners
  execute the DAB workflow; the first run is exported into the reference folder and committed, together with the
  value-by-value comparison of the two runs, to that branch only, with the Actions token. The workflow has no other
  trigger, never writes to main and never forces a push; a test checks these limits. `validate.yml` stays read-only.
- Observed spread: 3 208 values in 13 tasks, identical in four CI runs on 2026-12-14 (two requests, two runners
  each), FEM and CAD values included. No quantity has a tolerance above 1e-6. Two builds of the Elmer nightly package
  (11 and 14 December) gave the same ten headline FEM quantities to ten digits; other images and solver builds were
  not observed.
- `aipe-workflows compare`: per-quantity tolerances from `tolerances.json` next to the reference (a tolerance or
  `not_compared`, each with a reason; an entry that matches no output of the reference is an error, exit 2); the
  report names the tolerance applied to each differing value. Before any value, the differences in recorded tool
  versions, installed AIPE distributions and, where both runs have `ci-environment.json`, package builds and runner
  image are listed. `--rel-tol` now defaults to the file's `default_rel_tol`, or 1e-3 without a file.
- `tools/ci/record_ci_environment.py`: writes the package builds (ngspice, Elmer, Gmsh, FreeCAD) and the runner image
  of a CI run into `RUN/ci-environment.json`.

- **Long-running tasks.** A task of a workflow definition can be marked `long_running: true` (tens of minutes or
  more). `aipe-workflows run` starts such a task only when asked: `--with-long` for all of them, `--with-long TASK ...`
  for those named (written after SPEC). Not asked, the task is recorded as not executed with the reason
  `long-running task not started`, has no envelope, and what depends on it is not executed either; its gate reads
  `partial` or `blocked`, never `pass`, and the run exits 2. A result the task produced earlier in the same run
  directory is reused while its inputs and versions are unchanged; after a change it is not reused and not restarted
  unasked. `plan` shows `long_running` per task. The attribute is written into a task's input hash only when set, so
  existing checkpoints stay valid.

- **Adapter for AIPE-PCB-Agent's command line** (first merged without being part of the DAB workflow; see above). `aipe_workflows.adapters.pcb_boards`
  is written against the interface text agreed between the two repositories (AIPE-PCB-Agent
  `docs/workflows-interface.md`, commit c09fe8d with its announced additions) and calls only the `aipe-pcb` script
  (`PATH` or `AIPE_PCB_CLI`); nothing of that package is imported. It writes the board request in PCB-Agent's format
  (the selected discrete device per side, never the top-ranked one, with the nominal bus voltage of the
  specification), and maps every outcome of the contract: only `generated_clean` completes a routed-board task; a
  board with open connections or any finding fails it with the counts kept; a partial build (devices placed, ERC run)
  completes as what it is and cannot pass a gate; refused, failed, not executed after the start, a timeout and an
  unreadable answer are failed tasks with the reason; without the tool or without KiCad the tasks are not executed.
  PCB-Agent's own statement of what its result is and is not is quoted verbatim as the validity range.
  Its unit tests use a stand-in script (`tests/fake_aipe_pcb.py`, 19 tests, summaries validated against PCB-Agent's
  schemas); against the real tool and KiCad, CI executes the two partial builds on every push and the routed builds
  weekly. Not exercised against the real tool: the paths for a refused request and for a failed build.

### Changed

- The gate ledger no longer reads an envelope left on disk by an earlier execution when the task was not executed in
  the current invocation (for example after an input change that blocked it): such a task appears under the gate of
  the workflow definition, with no verification metrics. Before, the old envelope's gate and metrics were shown next
  to the status `blocked`.
- CI compares every run with the thirteen-task reference at 1e-6; until now the four FEM and CAD tasks were checked
  only through headline quantities against the Windows record. That check stays.
- `aipe-workflows export` also leaves out the node, element and boundary tables of Elmer meshes (13 MB in the DAB
  run) and the KiCad files of generated boards (schematic sheets, board, libraries; 10 MB, different in every run);
  like all omitted files they are listed in `OMITTED.json` with size and SHA-256.
- The CI setup (release checkouts, tools, installed packages) is one composite action,
  `.github/actions/dab-environment`, used by `validate.yml` and `reference.yml`.
- The nine-task Linux run of 2026-11-28 is replaced in the tree by the new reference; it remains in the history
  (last at tag v0.4.0), and `examples/dab-10kw/comparison-windows-vs-linux` still describes that run.

## 0.4.0 — 2026-12-13

Two things: how to start is declared in the manifest and checked in CI, and the DAB workflow is now executed against
the current release of every capability. No model or tolerance changed, and no number moved: all 2911 values of the
nine tasks in `examples/dab-10kw/results-linux` are identical with the new releases, and the FEM and CAD tasks stay
within their tolerances of the recorded run. This section also holds what was merged after 0.3.0 without a release
(the CI gate defect, the moved pins and the history rewrite).

### Added

- `aipe-workflows self-test`: 22 checks of the engine alone on a built-in three-task graph, in a temporary directory
  that is removed (planning order, execution, checkpoint reuse, resuming after an interruption, artifact hashes and
  the detection of a changed artifact, a failed task failing its gate, a task that cannot run reported as not
  executed, an input change recomputing what depends on it, run comparison). 21 results are compared with values
  worked by hand (`independent`), one with a stored digest (`regression`). It needs no specialist package, no
  external tool, no checkout and no network, exits non-zero on a failed check, and ends by saying what it does not
  show: no specialist capability and no circuit, field, CAD or PCB tool is called, and nothing about any result of
  the DAB workflow follows from it.
- `aipe-workflows describe`: the commands, what each needs beyond this package, what it writes, its exit codes and the
  rules for reporting on a run, as JSON.
- `plan --example dab-10kw` and `run --example dab-10kw`: the DAB specification is shipped inside the package, so the
  first plan needs no repository file. `plan --example` without `--run-dir` writes nothing to the working directory.
- `aipe.yaml`: `quickstart` (install line from the release tag, requirements that pip cannot bring, self-test, first
  command, documentation at the tag) and `tasks` (five plain-language tasks). A dependency entry for `aipe.pcb-agent`.
- CI: the manifest is validated with the AIPE-Registry v0.3.5 validator, alone and together with the manifests of its
  ten dependencies (the Registry's snapshots); any diagnostic that is not listed with its reason in
  `tools/ci/manifest-diagnostics.json` fails the job (`tools/ci/check_manifest.py`). A second job builds the wheel,
  installs it on runners with no specialist package and no tool, and runs the self-test, `describe` and
  `plan --example` in an empty directory (Linux with Python 3.10 and 3.12, Windows with 3.12).
- **Release process.** `.github/workflows/release.yml`: after the validation workflow has succeeded for a push to
  main, a version in `pyproject.toml` that has a changelog section and no tag is tagged at the tested commit and
  published as a GitHub Release with that section as notes. Until now the tag and the Release were made by hand. The
  workflow never moves or deletes a tag.

### Changed

- **The releases the DAB workflow is executed against in CI** (`tools/ci/release-tags.json`): AIPE-Core v0.2.3 (was
  v0.1.0), AIPE-Registry v0.3.5 (v0.1.0), AIPE-Electrical-Design v0.6.0 (v0.2.0), AIPE-Thermal-Design v0.3.2 (v0.2.0),
  AIPE-Semiconductor-Database v3.4.1 (v3.2.0), AIPE-Magnetics-Database v0.5.0 (v0.3.0), AIPE-Magnetics-Design v0.8.0
  (v0.3.0), AIPE-Field-Simulation v0.3.0 (v0.2.0), AIPE-CAD-Agent v0.3.0 (v0.2.0). Thirteen tasks execute as before;
  Engineering States validate against AIPE-Core v0.2.3 without errors.
- **AIPE-Simulation-Skills is no longer called.** Its package `aipe_simulation` (ngspice runner, DAB circuit
  generator, waveform analysis, control baseline) moved to AIPE-Electrical-Design in that repository's 0.3.0. The three
  circuit tasks and the control baseline import it from `aipe_electrical.topologies.dab` and `aipe_electrical.ngspice`,
  following the mapping in AIPE-Electrical-Design's changelog, and the analytical task imports
  `aipe_electrical.topologies.dab.sps` (was `aipe_electrical.converters.dab_sps`). Their envelopes now name
  `aipe.electrical-design` as the capability and its repository as the source; the adapter ids are
  `aipe.electrical-design.dab-ngspice` and `aipe.electrical-design.sps-control-baseline`. The doctor records
  `aipe-core` instead of `aipe-simulation-skills` among the installed distributions. Releases of AIPE-Electrical-Design
  before 0.3.0 and of AIPE-Simulation-Skills up to 0.2.1 are no longer supported by these adapters; checkpoints of
  earlier runs are not reused (the adapter ids are part of the input hash).
- `aipe.yaml`: the dependency on `aipe.simulation-skills` is removed and the description corrected; `compatibility.core`
  is `0.2.x` (states are validated by AIPE-Core v0.2.3) while `engineering_state` stays `0.1.x` (the states written
  are Engineering State 0.1.0); the dependency lines of Core, Registry, Electrical-Design, Thermal-Design,
  Semiconductor-Database and Magnetics-Design are `0.2.x`. The Registry validator reports no diagnostic about this
  manifest when the dependencies' manifests are given.
- `aipe.yaml` `type` is `tool` (was `agent`): the engine executes a fixed task graph deterministically and calls no
  language model. `status` stays `experimental` and `maturity` stays `prototype`, re-read against the Registry's
  definitions; the reasons are written next to the fields.
- `aipe.yaml` no longer says that AIPE-PCB-Agent has no tagged release (it has v0.2.1 and v0.3.0). The KiCad task is
  not executed in CI because neither KiCad nor AIPE-PCB-Agent is installed there and the task checks boards generated
  beforehand, not boards derived from the run's design data.
- Between 0.3.0 and this release, `tools/ci/release-tags.json` followed the history rewrites of two repositories (same
  code at the tags): AIPE-CAD-Agent v0.2.0 became commit 4f5bfc3 (was a50d311), AIPE-Field-Simulation v0.2.0 commit
  6ef9a17 (was 8c095c4).

### Fixed

- **The acceptance step of CI could not fail the job from 0.2.0 to 0.3.0.** The step ran
  `python tools/ci/check_dab_run.py ../run | tee ../acceptance.md` under GitHub's default shell, which has no
  `pipefail`, so the step took the exit status of `tee`. The check ran and printed its result, and a violated
  expectation (wrong release tag or commit, a task not executed, a gate status, a headline quantity outside its
  tolerance) would not have stopped a merge. The logs of the CI runs behind v0.2.0, v0.2.1 and v0.3.0 each show
  "All expectations hold", so no released version passed with a violation. The first violation the check ever printed
  was on 2026-12-12 (the moved AIPE-CAD-Agent tag, see below), and the job stayed green. Every step now runs with
  `bash -eo pipefail`, the acceptance step sets `pipefail` itself, and two tests fail if that is undone. The separate
  comparison with `examples/dab-10kw/results-linux` was never piped and has gated throughout.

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
