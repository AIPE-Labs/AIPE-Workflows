# Reproducibility of the 10 kW DAB workflow

Two executions of `examples/dab-10kw/specification.yaml` are kept in this repository.

| | Recorded on Windows | Linux, tagged releases |
| --- | --- | --- |
| Folder | `examples/dab-10kw/results` | `examples/dab-10kw/results-linux` |
| Date, machine | 2026-10-21, owner's Windows 11 workstation | 2026-11-28, clean Ubuntu 24.04 container; repeated by CI on every push |
| ngspice | 47 | 42 (apt) |
| Specialist code | development checkouts, no tags | tagged releases, listed in `tools/ci/release-tags.json` |
| Tasks with a result | 14 of 14 | 9 of 14 (FEM, CAD and PCB tasks not executed) |

The first is evidence of what happened on one machine. The second is what anyone can repeat: the CI job in
`.github/workflows/validate.yml` installs every capability from its tag, installs ngspice from apt, runs the workflow
and compares the result with `results-linux`.

## Repeating it

```sh
# in an empty directory, on Ubuntu 24.04 or similar
sudo apt-get install -y ngspice
mkdir releases
for r in AIPE-Core:v0.1.0 AIPE-Registry:v0.1.0 AIPE-Electrical-Design:v0.2.0 AIPE-Thermal-Design:v0.2.0 \
         AIPE-Simulation-Skills:v0.2.1 AIPE-Semiconductor-Database:v3.2.0 AIPE-Magnetics-Database:v0.3.0 AIPE-Magnetics-Design:v0.3.0; do
  git clone --depth 1 --branch "${r##*:}" "https://github.com/AIPE-Labs/${r%%:*}.git" "releases/${r%%:*}"
done
git clone https://github.com/AIPE-Labs/AIPE-Workflows.git
python -m venv venv && . venv/bin/activate
pip install ./releases/AIPE-Electrical-Design ./releases/AIPE-Thermal-Design ./releases/AIPE-Simulation-Skills \
            ./releases/AIPE-Semiconductor-Database ./releases/AIPE-Magnetics-Database ./releases/AIPE-Magnetics-Design
pip install -e "./AIPE-Workflows[simulation,plot]" -r releases/AIPE-Core/requirements-dev.txt
export AIPE_SEMICONDUCTOR_DB_DIR="$PWD/releases/AIPE-Semiconductor-Database"   # device data are read from the checkout
cd AIPE-Workflows
aipe-workflows run examples/dab-10kw/specification.yaml --registry ../releases/AIPE-Registry/generated/aipe.json \
    --checkouts ../releases --core ../releases/AIPE-Core --run-dir ../run      # exit code 2: completed_with_blocked
aipe-workflows verify ../run --core ../releases/AIPE-Core
python tools/ci/check_dab_run.py ../run                                         # the acceptance check CI applies
aipe-workflows compare examples/dab-10kw/results-linux ../run --rel-tol 1e-6    # exit 0 when it reproduces
```

The run takes about one minute. Two consecutive runs in the same container gave identical values for all 2 911
compared outputs.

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

## What has not been reproduced

The FEM (Gmsh + Elmer), CAD (FreeCAD) and PCB (KiCad ERC/DRC) tasks, and the `reconcile` iteration that feeds the FEM
leakage back into the circuit model. Their only evidence is the Windows record. They need AIPE-Field-Simulation,
AIPE-CAD-Agent and AIPE-PCB-Agent at tagged releases and the four tools on the runner.
