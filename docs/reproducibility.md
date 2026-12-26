# Reproducibility of the 10 kW DAB workflow

Three kinds of evidence exist for `examples/dab-10kw/specification.yaml`.

| | Recorded on Windows | Linux reference, fifteen tasks | CI run, fifteen tasks |
| --- | --- | --- | --- |
| Where | `examples/dab-10kw/results` | `examples/dab-10kw/results-linux` | artifact `dab-10kw-ci-evidence` of every CI run |
| Date, machine | 2026-10-21, owner's Windows 11 workstation | 2026-12-14, GitHub `ubuntu-24.04` runner, produced by `reference.yml` | every push, GitHub `ubuntu-24.04` runner |
| ngspice | 47 | 42 (apt) | 42 (apt) |
| Gmsh / Elmer / FreeCAD | 4.15.2 / 9.0 / 1.1.4 | as in CI; package builds in its `ci-environment.json` | 4.15.2 (wheel) / ElmerCSC PPA nightly, reports 26.2 / 1.1.3 (conda-forge) |
| Specialist code | development checkouts, no tags | tagged releases | tagged releases, listed in `tools/ci/release-tags.json` |
| Tasks with a result | 14 of 14 (the task graph of that date) | 15 of 18 | 15 of 18 (the three routed boards are long-running and not started) |

The first is evidence of what happened on one machine. The third is what anyone can repeat: the CI job in
`.github/workflows/validate.yml` installs every capability from its tag and the tools from public package sources,
runs the workflow, requires all fifteen executed tasks to reproduce `results-linux` within 1e-6
(`examples/dab-10kw/results-linux/tolerances.json` would name any quantity that needs more; it names none), and
checks headline quantities against the Windows record within stated tolerances (`tools/ci/check_dab_run.py`). The whole workflow takes about
90 seconds on the runner.

Since 2026-12-14 the Linux reference holds the FEM and CAD tasks as well, and it is produced in CI, not on a
developer's machine: `.github/workflows/reference.yml` runs the workflow on two separate runners, exports the first
run into `results-linux` and commits it with the comparison of the two (`results-linux/two-run-spread/`) to a
`reference/...` branch, from where it reaches main through a pull request. The two runs, and the two of an earlier
request on the same day, agree in all 3 208 output values, FEM and CAD included. Elmer on the runner is a rolling
nightly package that cannot be pinned: two of its builds (11 and 14 December 2026) gave the same ten headline FEM
quantities to ten digits, but a later build may not. Each run therefore records the package builds and the runner
image (`ci-environment.json`), and `aipe-workflows compare` lists what differs there before it lists any value. If
a solver update moves a value, the reference is produced again or the quantity gets a tolerance with the observed
spread and its reason; no tolerance is set in advance.

## Repeating it

```sh
# in an empty directory, on Ubuntu 24.04 or similar
sudo apt-get install -y ngspice
mkdir releases
for r in AIPE-Core:v0.2.3 AIPE-Registry:v0.3.5 AIPE-Electrical-Design:v0.6.0 AIPE-Thermal-Design:v0.3.2 \
         AIPE-Semiconductor-Database:v3.4.1 AIPE-Magnetics-Database:v0.5.0 AIPE-Magnetics-Design:v0.8.0; do
  git clone --depth 1 --branch "${r##*:}" "https://github.com/AIPE-Labs/${r%%:*}.git" "releases/${r%%:*}"
done
git clone https://github.com/AIPE-Labs/AIPE-Workflows.git
python -m venv venv && . venv/bin/activate
pip install ./releases/AIPE-Core "./releases/AIPE-Electrical-Design[sim]" ./releases/AIPE-Thermal-Design \
            ./releases/AIPE-Semiconductor-Database ./releases/AIPE-Magnetics-Database ./releases/AIPE-Magnetics-Design
pip install -e "./AIPE-Workflows[simulation,plot]" -r releases/AIPE-Core/requirements-dev.txt
export AIPE_SEMICONDUCTOR_DB_DIR="$PWD/releases/AIPE-Semiconductor-Database"   # device data are read from the checkout
cd AIPE-Workflows
aipe-workflows run examples/dab-10kw/specification.yaml --registry ../releases/AIPE-Registry/generated/aipe.json \
    --checkouts ../releases --core ../releases/AIPE-Core --run-dir ../run      # exit code 2: completed_with_blocked
aipe-workflows verify ../run --core ../releases/AIPE-Core
python tools/ci/check_dab_run.py ../run                                         # the acceptance check CI applies
aipe-workflows compare examples/dab-10kw/results-linux ../run                   # exit 0 when it reproduces (tolerances.json: 1e-6)
```

The run takes about one minute. Two consecutive runs in the same container gave identical values for all 2 911
compared outputs.

For the FEM and CAD tasks, before `aipe-workflows run`: clone AIPE-Field-Simulation and AIPE-CAD-Agent at v0.3.0 into
`releases/` and `pip install "./releases/AIPE-Field-Simulation[mesh,plots]" ./releases/AIPE-CAD-Agent "gmsh==4.15.2"` (the
Gmsh version the Linux reference was made with; Gmsh 5 meshes the heat sink differently); install Elmer
(`sudo add-apt-repository -y ppa:elmer-csc-ubuntu/elmer-csc-ppa && sudo apt-get install -y elmerfem-csc`, plus
`libglu1-mesa libxcursor1 libxft2 libxinerama1 libxrender1` for the Gmsh wheel); install FreeCAD 1.1.3 from
conda-forge and set `AIPE_FREECADCMD` to its `freecadcmd`. The CI workflow file is the tested form of these steps.

## Windows record against the Linux run

`aipe-workflows compare examples/dab-10kw/results examples/dab-10kw/results-linux` compares every leaf of every task's
`outputs`; the full result is in `examples/dab-10kw/comparison-windows-vs-linux/`. Of 2 875 values present on both
sides, 1 998 are identical, 819 differ by less than 1e-3 and 58 differ by more.

**Design decisions are identical**: core `tdk-e70-33-32` with 20:10 turns (see the note on the request below); devices C4MS047120K (primary) and
C3M0025065K (secondary), worst-case switches S3 and S8; best cooling option the liquid cold plate; Stage A knee
candidate A-001.

**Headline quantities** (the set `tools/ci/check_dab_run.py` enforces):

| Quantity | Windows, ngspice 47 | Linux, ngspice 42 | Relative difference |
| --- | ---: | ---: | ---: |
| Analytical SPS: power, phase shift, RMS and peak current | 10 000 W, 22.5°, 13.6775 A, 14.2857 A | same | 0 |
| Level 1: output power | 9 996.813 W | 9 996.988 W | 1.7e-5 |
| Level 1: series current RMS | 13.677914 A | 13.677976 A | 4.5e-6 |
| Level 2: input power | 9 694.202 W | 9 694.384 W | 1.9e-5 |
| Level 2: output power | 9 607.835 W | 9 607.951 W | 1.2e-5 |
| Level 2: efficiency | 0.9910908 | 0.9910842 | 6.7e-6 |
| Level 2: series current RMS | 13.299697 A | 13.299809 A | 8.4e-6 |
| Level 2: series current peak | 14.343845 A | 14.344913 A | 7.5e-5 |
| Level 2: total loss | 131.658 W | 131.226 W | 3.3e-3 |
| Control loop crossovers and phase margins | 2 000 Hz / 93.65°, 300 Hz / 60.00° | same | < 1e-12 |
| Transformer core / copper / total loss | 19.1377 / 15.9079 / 35.0457 W | 19.1377 / 15.9079 / 35.0456 W | < 6e-7 |
| Transformer hot-spot rise | 63.08388 K | 63.08385 K | 4.3e-7 |
| Device loss per switch, primary / secondary | 9.0419 / 17.4462 W | 9.0446 / 17.4493 W | 3.0e-4 / 1.8e-4 |
| Semiconductor loss, eight devices | 105.952 W | 105.975 W | 2.2e-4 |
| Junction temperature, best cooling option | 63.040 °C | 63.043 °C | 5.0e-5 |

The transformer numbers come from `aipe_magnetics_design.api.design_transformer_from_waveforms`, called with this
request: the executed Level 1 waveform (primary and secondary current, primary voltage, magnetising current over the
steady-state window), frequency 100 kHz, `turns_ratio_target` 2.0 with `turns_ratio_tolerance` 0.05,
`series_inductance_total` 35 µH, `materials` unset (every catalogue material with sufficient data, in practice N87),
temperature 373.15 K, `loss_density_target` 300 kW/m³, `max_candidates` 12. Of 35 evaluated candidates 12 are
feasible; the selected one is E 70/33/32 with 20:10 turns at 35.05 W. AIPE-Magnetics-Design's other entry points, or
the same one with a different request, give other answers for a 10 kW DAB (its own demonstration reports E 65/32/27
with 21:10 turns at 39.2 W); a number is only comparable with another produced by the same path and request.

### The 58 values that differ by more than 1e-3

| Group | Count | Example | What it is |
| --- | ---: | --- | --- |
| Residuals and steady-state measures of the ngspice runs | 20 | Level 1 `loss_W` 5.176 → 5.082 W (1.8 %); `energy_unaccounted_W` −0.66 → −0.75 W; relative errors against the analytical reference of order 3e-4 | Small differences of two port powers near 10 kW, or already-small error measures. In absolute terms: 0.09 W of 10 kW (9 ppm) at Level 1, 0.43 W of 9.7 kW (45 ppm) at Level 2, both below the solver's relative tolerance of 1e-4. |
| Sampled extremes at commutation, Level 2 | 12 | `switches.S2.i_peak_rev_A` −14.70 → −14.93 A (1.5 %); `conduction_fraction` 0.5003 → 0.5028; `v_ds_max_V` 809.3 → 810.5 V | Maximum or threshold crossing taken on the solver's own time points during the dead-time ringing; depends on where the accepted time steps fall. The same two values reappear as the device-screening stress inputs. |
| Plant-law check of the control baseline | 7 | `plant_verification_max_abs_rel_err_p2` 6.8e-4 → 4.7e-4 | Relative errors between the averaged plant law and short ngspice runs; the powers they are built from agree to 2.3e-4. Limit in the workflow: 3e-2. |
| Text | 17 | `"current 14.2029 A between source points 5 and 25"` → `"14.2066 A"`; method string `HeatSinkOptimisation heatsink_model` → `aipe_thermal.heatsink` | Messages that embed one of the numbers above, three labels renamed when the thermal code moved into `aipe_thermal`, and one reworded assumption in the SPS analysis. |
| Derived from the above | 2 | secondary turn-off loss component 4.265 → 4.272 W (1.6e-3) | Device-loss components evaluated on the Level 2 waveform. |

### Why they differ, and how sure that is

Established:

- The circuits are the same. The recorded and the fresh netlists (`circuit.cir`) for Level 2 and for the convergence run
  are identical line for line except the two comment lines that carry the run id; for Level 1 one further comment
  line differs. Solver options (`reltol` 1e-4, Gear order 2, maximum step T/400) are the same.
- Everything that does not pass through ngspice agrees to rounding: the analytical SPS point exactly, the control
  design to 1e-12, and the magnetics design, which reads the ngspice waveform, to 3e-5.
- On Linux the run is deterministic: a second run reproduced all values exactly.
- The differing quantities are the ones that amplify a small waveform difference: residuals and sampled extremes.
  The quantities they are derived from agree to between 1e-6 and 7.5e-5.

Inferred, not demonstrated: that the remaining waveform difference comes from the ngspice version (42 against 47)
choosing different time steps. The two runs also differ in operating system, Python, NumPy and SciPy versions and in
the release of AIPE-Simulation-Skills (0.2.0 against 0.2.1), and ngspice 47 was not run on Linux here, so the solver
version has not been isolated as the cause. AIPE-Simulation-Skills reports the same order of difference for its own
Level 2 check across the same two solver versions (power and current within 1e-4, loss within 0.4 %).

Neither run is "the right one". Both are within the solver tolerance of each other; where a number is quoted with
more digits than that, the extra digits are not meaningful. The tolerances in `tools/ci/check_dab_run.py` state what
agreement is expected between the two platforms: 1e-4 on powers and currents, 5e-3 on the Level 2 loss.

### Changes of interface between the two runs

- `analytic-sps`: AIPE-Electrical-Design 0.2.0 renamed the ZVS block (`summary.zvs` → `summary.zvs_current_direction_conditions`)
  and `series_inductance_primary_referred` → `series_inductance_total_primary_referred`, and added 25 outputs
  (power-flow direction, model version, inductance-split consistency). Eight old keys are gone. No adapter output that
  a downstream task consumes changed.
- `control-baseline`: 12 new `scenario_results.*` outputs.
- No value of AIPE-Magnetics-Design 0.3.0's new `out_of_range` status occurs in this run; `measurement_requests_count`
  is 10 on both sides.

## FEM and CAD: Windows record against the CI run

Numbers from the CI run of 2026-11-30 on commit 74a11d8 (0eff5dc before the history rewrite of 2026-12-12; Elmer package `9.0-0ppa0-202611281412~31443fb3b`, which
reports 26.2; Gmsh 4.15.2; FreeCAD 1.1.3; AIPE-Field-Simulation v0.2.0; AIPE-CAD-Agent v0.2.0), against the Windows
record (Elmer 9.0, Gmsh 4.15.2, FreeCAD 1.1.4, development checkouts).

| Quantity | Windows record | CI run | Relative difference | Limit in CI |
| --- | ---: | ---: | ---: | ---: |
| Leakage inductance, FEM, fine mesh | 1.483122 µH | 1.488332 µH | 3.5e-3 | 3e-2 |
| Leakage inductance, FEM, coarse mesh | 1.440194 µH | 1.467610 µH | 1.9e-2 | not checked |
| Magnetising inductance, FEM | 5.180328 mH | 5.183395 mH | 5.9e-4 | 3e-2 |
| Leakage inductance, 1-D estimate | 1.550584 µH | 1.550584 µH | 1e-16 | 1e-6 |
| Peak flux density in the window | 4.46701 mT | 4.46912 mT | 4.7e-4 | not checked |
| Heat sink: hot-spot rise | 19.62463 K | 19.62229 K | 1.2e-4 | 1e-2 |
| Heat sink: hot-spot temperature, fine / coarse mesh | 332.7746 / 332.7092 K | 332.772 / 332.709 K | 7.0e-6 / 3.8e-7 | not checked |
| Heat sink: thermal resistance to hot spot | 0.562432 K/W | 0.562266 K/W | 3.0e-4 | 1e-2 |
| Heat sink: thermal resistance, footprint mean | 0.543593 K/W | 0.543492 K/W | 1.8e-4 | 1e-2 |
| Transformer CAD: mass, volume, 16 bodies, STEP re-import | 0.8636961 kg, 194.5944 cm³ | same | 0 | 1e-6 |
| Heat-sink CAD: mass, volume, 19 bodies, STEP re-import | 0.2903080 kg, 106.0851 cm³ | same | 0 | 1e-6 |

**CAD.** All 155 output values of the two CAD tasks (86 and 69) are identical to the Windows record: masses per
material, volumes, bounding boxes, body counts, check summaries, clearance findings and warnings. The geometry is
built from the core record, the winding layout and the knee candidate, which are the same on both sides. The limit
of 1e-6 allows for rounding in the geometry kernel and nothing else.

**FEM.** Of 130 values present on both sides, 73 are identical, 18 differ by less than 1e-3 and 39 by more. The 39
are:

- mesh statistics (24 values). AIPE-Field-Simulation 0.2.0 derives the element size from the winding build and the
  fin thickness instead of using a fixed size: for the transformer window 0.745 mm and 0.373 mm instead of 1 mm and
  0.5 mm (12 892 and 46 570 elements instead of 7 662 and 26 920); for the heat sink 3.04 mm and 2.03 mm instead of
  3 mm and 2 mm (36 578 and 82 173 elements instead of 37 805 and 84 666). These are different meshes, by design of
  that release, not a platform effect;
- the leakage inductance on those meshes (5 values: 1.9 % on the coarse level, 0.35 % on the fine level) and the two
  ratios derived from it (FEM against the 1-D estimate: −4.35 % in the record, −4.01 % now);
- residuals of the tasks' own consistency checks (4 values: three of order 1e-8 or smaller, one 3.3e-3 against
  3.2e-3) and
  the ratio of FEM to correlation thermal resistance (8.55 % in the record, 8.52 % now);
- three reworded texts, one of which now states the actual dissipated power instead of a nominal 40 W.

The finer transformer mesh moves the leakage inductance towards the 1-D estimate, as the convergence trend in the
record already indicated (1.440 → 1.483 µH between its two levels; 1.468 → 1.488 µH now). The spread between the two
levels has shrunk from 2.9 % to 1.4 %.

**How the limits were set.** For the FEM results the limit is the spread between the two mesh levels of the Windows
record, rounded up: 2.9 % for the leakage inductance (limit 3 %), 0.33 % of the hot-spot rise (limit 1 %). That is
the discretisation uncertainty the task itself reports; agreement tighter than that between two different meshes
would be luck, and a limit looser than that would hide a real change. The observed differences use about a tenth of
the limit. Quantities the FEM tasks only pass on (device power, film coefficient, primary current) keep the limits of
the tasks they come from.

**What this does and does not show.** It shows that the FEM and CAD tasks run from released code on a clean machine
and give the same engineering answers as the October record. It does not separate the effect of the Elmer build from
the effect of the changed meshes: both changed at once. AIPE-Field-Simulation's own CI, which runs its models at
their default parameters, reports agreement with its Windows record "to rounding" for the transformer and within
1.6e-4 for the heat sink; that is that repository's statement and was not re-checked here.

## What has not been reproduced

The `reconcile` iteration that feeds the FEM leakage back into the circuit model: its only evidence is the Windows
record; it could now run in CI and does not yet.

The PCB check of the Windows record (KiCad ERC/DRC on three boards generated beforehand, not for that run's devices)
is no longer a task. Since 0.5.0 the boards are generated by AIPE-PCB-Agent (v0.4.1 since 0.5.1) for the devices the run selects:
two partial builds in every run, and three routed boards in a weekly CI workflow (`.github/workflows/pcb-boards.yml`).
The routed boards are not part of the Linux reference and are not compared with stored values: none is clean yet, the
control board's routing counts depend on the speed of the machine, and KiCad gives every track a fresh identifier on
each run. Their outcome is printed in that workflow's job summary.
