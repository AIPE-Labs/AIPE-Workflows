# Simulation-driven dual-active-bridge converter design — engineering review package

Run `dab-10kw-linux` · workflow `aipe.workflow.converter-dab` · status **completed_with_blocked** · created 2026-11-28T20:35:22Z · specification hash `d38c34a8afa2a50c`

## 1. Requirements and specification

| Quantity | Value |
| --- | --- |
| input_voltage_V | 800 |
| nominal_power_W | 10000 |
| output_voltage_V | 400 |
| power_flow | bidirectional |
| switching_frequency_Hz | 100000 |

### Constraints, ranges and assumptions (with basis)

| Id | Description | Basis |
| --- | --- | --- |
| input-voltage-range | Operating input DC voltage 700 V to 800 V (nominal 800 V); 800 V also the design point for device stress. | source: TIDUES0 Table 1-1 (700-800 V); adopted as AIPE preliminary range |
| output-voltage-range | Operating output DC voltage 350 V to 450 V around the 400 V nominal; wider range requires EPS/DPS modulation study. | assumption (AIPE preliminary range; TI covers 250-500 V with EPS) |
| rated-power-envelope | 10 kW continuous at nominal voltages in both power-flow directions; derated power at the range corners to be established by simulation. | assumption |
| efficiency-target | Full-load efficiency target >= 97.5 % and peak >= 98.5 % at nominal voltages. | assumption informed by source: TIDUES0 Table 1-1 (98.0 % full load, 98.8 % peak measured by TI) |
| device-voltage-derating | Semiconductor DC-bus voltage utilisation <= 70 % of VDS rating at the maximum bus voltage (1200 V class on the 800 V bus, >= 650 V class on the 400 V bus with overshoot margin). | assumption (common industrial derating practice; not a standard citation) |
| junction-temperature-limit | Design maximum junction temperature 125 degC at 40 degC ambient and rated power; absolute maximum per datasheet (150-175 degC) never reached under fault-free operation. | assumption |
| isolation | Transformer and all primary-to-secondary barriers rated for reinforced isolation of an 800 V DC system; transformer dielectric test >= 5 kV DC as in the reference design; creepage/clearance per IEC 60664-1 to be verified in the PCB stage. | assumption; source: TIDUES0 BOM (Payton transformer 5000 VDC) |
| magnetic-saturation-margin | Peak flux density <= 70 % of the core material's saturation flux density at 100 degC under worst-case volt-seconds. | assumption |
| switching-frequency | Fixed 100 kHz switching frequency for the SPS baseline. | task specification; source: TIDUES0 Table 1-1 |
| zvs-at-rated-load | All eight switches must satisfy the ZVS current condition at the nominal operating point; light-load ZVS loss is reported, not required for the SPS baseline. | assumption |

## 2. Environment

Platform: Linux 6.18.44-fc-v880 (x86_64); Python 3.11.18

| Tool | Found | Version | Qualified | Path |
| --- | --- | --- | --- | --- |
| elmer | False |  | not tested | `` |
| freecad | False |  | not tested | `` |
| git | True | 2.43.0 | not tested | `/usr/bin/git` |
| gmsh | False |  | not tested | `` |
| kicad-cli | False |  | not tested | `` |
| ltspice | False |  | not tested | `` |
| ngspice | True | 42 | True | `/usr/bin/ngspice` |
| node | True | 22.23.5 | not tested | `/opt/node22/bin/node` |
| openfoam | False |  | not tested | `` |
| python | True | 3.11.18 | not tested | `/tmp/claude-0/-home-user-AIPE-Workflows/fb8a335d-2e19-5c91-a7dd-4a0ff252083f/scratchpad/ws/venv/bin/python3.11` |
| xyce | False |  | not tested | `` |

Installed AIPE packages: aipe-devices 3.2.0, aipe-electrical 0.2.0, aipe-magnetics-database 0.3.0, aipe-magnetics-design 0.3.0, aipe-simulation-skills 0.2.1, aipe-thermal 0.2.0, aipe-workflows 0.2.0

| Repository checkout | Release tag | Commit | Modified |
| --- | --- | --- | --- |
| AIPE-Core | v0.1.0 | `a8481c60ddfd` | no |
| AIPE-Electrical-Design | v0.2.0 | `3924f7602201` | no |
| AIPE-Magnetics-Database | v0.3.0 | `ea0e6a24838d` | no |
| AIPE-Magnetics-Design | v0.3.0 | `37e17a634e81` | no |
| AIPE-Registry | v0.1.0 | `96426e9d4f2e` | no |
| AIPE-Semiconductor-Database | v3.2.0 | `474ffcaf4ea6` | no |
| AIPE-Simulation-Skills | v0.2.1 | `493b64a986e1` | no |
| AIPE-Thermal-Design | v0.2.0 | `8928b31fdc69` | no |

## 3. Task execution

9 of 14 tasks executed in this run. A task shown as **blocked** was not executed and has no result here; its gate is not passed.

| Task | Gate | Status | Tool | Message |
| --- | --- | --- | --- | --- |
| analytic-sps | analytical | **completed** | aipe.electrical-design.dab-sps 0.2.0 |  |
| cad-heatsink | cad_pcb | **blocked** |   | python package aipe_cad (AIPE-CAD-Agent) is not installed: pip install -e ../AIPE-CAD-Agent; freecad (freecadcmd) not found |
| cad-transformer | cad_pcb | **blocked** |   | python package aipe_cad (AIPE-CAD-Agent) is not installed: pip install -e ../AIPE-CAD-Agent; freecad (freecadcmd) not found |
| circuit-sim-level1 | circuit_simulation | **completed** | tool.ngspice 42 |  |
| circuit-sim-level1-convergence | circuit_simulation | **completed** | tool.ngspice 42 |  |
| circuit-sim-level2 | circuit_simulation | **completed** | tool.ngspice 42 |  |
| control-baseline | analytical | **completed** | aipe.simulation-skills.control 0.2.1 |  |
| fem-heatsink | field_simulation | **blocked** |   | python package aipe_fieldsim (AIPE-Field-Simulation) is not installed: pip install -e ../AIPE-Field-Simulation; gmsh not found; elmer not found |
| fem-transformer-window | field_simulation | **blocked** |   | python package aipe_fieldsim (AIPE-Field-Simulation) is not installed: pip install -e ../AIPE-Field-Simulation; gmsh not found; elmer not found |
| magnetics-transformer-design | analytical | **completed** | aipe.magnetics-design.waveform-informed-design 0.3.0 |  |
| pcb-erc-drc | cad_pcb | **blocked** |   | kicad-cli not found; AIPE-PCB-Agent checkout not found (the generated boards are read from it) |
| requirements | software | **completed** | aipe.core.validate 0.1.0 |  |
| semiconductor-screening | analytical | **completed** | aipe.semiconductor-database.dab-screening 3.2.0 |  |
| thermal-cooling-design | analytical | **completed** | aipe.thermal-design.cooling-screening 0.2.0 |  |

### analytic-sps

| Output | Value |
| --- | --- |
| evidence_id | evidence.analytic-sps-1c932b |
| i_L_at_centre_origin_A | 14.2857 |
| i_L_peak_A | 14.2857 |
| i_L_rms_A | 13.6775 |
| i_dc1_A | 12.5 |
| i_dc2_A | 25 |
| l_total_H | 3.5e-05 |
| n_ratio | 2 |
| phi_deg | 22.5 |
| phi_rad | 0.392699 |
| power_W | 10000 |
| power_flow_direction | port1_to_port2 |

Verification metrics:

- power_deviation_from_request_W: 0
- power_equals_waveform_integral: True
- series_inductance_split_consistent: True

Model: `sps-lossless-ideal-transformer` v0.2.0 — validity: |phi| <= pi/2, stiff DC ports, L_m >> L; magnetising current and losses not modelled; ZVS by current direction only

### circuit-sim-level1

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | a939a137d45efe4b0269654fcb4b5c31a1377238dd606d73ec7e72a4776beaa2 |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level1/ngspice/waveforms.h5 |
| dataset_sha256 | c9518f367fc06488b2d5fbf2264e12f0ff47e2ec3be6ee5e9f680d7c32c14f0b |
| efficiency | 0.999492 |
| energy_unaccounted_W | -0.754456 |
| flux_linkage_pp_Vs | 0.0040004 |
| i_L_peak_A | 14.3151 |
| i_L_rms_A | 13.678 |
| i_dc1_A | 12.5026 |
| i_dc2_A | 24.9925 |
| i_m_peak_A | 2.00074 |
| i_s_peak_A | 32.6275 |
| i_s_rms_A | 27.929 |
| level | 1 |
| loss_W | 5.08152 |
| measured_phase_shift_deg | 22.5 |
| p_in_W | 10002.1 |
| p_out_W | 9996.99 |
| run_dir | ${RUN_DIR}/tasks/circuit-sim-level1/ngspice |
| summary_path | ${RUN_DIR}/tasks/circuit-sim-level1/ngspice/summary.json |
| valid | True |

| Switch | I rms (A) | I avg (A) | I turn-off mean |A| (A) | I peak fwd (A) | I peak rev (A) | V_ds max (V) | ZVS current condition | conduction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 9.669 | 6.249 | 14.256 | 14.310 | -14.257 | 800.0 | True | 0.500 |
| S2 | 9.674 | 6.254 | 14.261 | 14.315 | -14.252 | 800.0 | True | 0.500 |
| S3 | 9.674 | 6.254 | 14.261 | 14.315 | -14.252 | 800.0 | True | 0.500 |
| S4 | 9.669 | 6.249 | 14.256 | 14.310 | -14.257 | 800.0 | True | 0.500 |
| S5 | 19.743 | -12.491 | 32.514 | 32.619 | -32.615 | 400.0 | True | 0.500 |
| S6 | 19.754 | -12.501 | 32.501 | 32.606 | -32.627 | 400.0 | True | 0.500 |
| S7 | 19.754 | -12.501 | 32.501 | 32.606 | -32.627 | 400.0 | True | 0.500 |
| S8 | 19.743 | -12.491 | 32.514 | 32.619 | -32.615 | 400.0 | True | 0.500 |

Comparison with analytical SPS reference (tolerance 1.0%): **pass**

| Quantity | Expected | Simulated | Relative error |
| --- | --- | --- | --- |
| ports.port1.current_avg.value | 12.5 | 12.5026 | 2.07e-04 |
| ports.port2.current_avg.value | 25 | 24.9925 | 3.01e-04 |
| ports.port2.power_avg.value | 10000 | 9996.99 | 3.01e-04 |
| series_path.i_L_peak_abs.value | 14.2857 | 14.3151 | 2.06e-03 |
| series_path.i_L_rms.value | 13.6775 | 13.678 | 3.26e-05 |

Verification metrics:

- comparison_vs_analytic_pass: True
- energy_balance_relative_unaccounted: -7.543e-05
- half_wave_antisymmetry_error_i_L: 0.0003742
- n_solver_warnings: 1
- periodic_steady_state: True
- periodicity_error: 1.696e-06
- volt_second_relative_imbalance: 0.005

Model: `aipe-dab-ngspice-level1` v0.2.1 — validity: ideal switches with resistive on-state, E/F ideal transformer with linear magnetising inductance, stiff or RC ports

### circuit-sim-level1-convergence

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | 0d86a47688f492e8fcfe69c9b127e7651556fe6d1a99cdb8f5276bcab9eec696 |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level1-convergence/ngspice/waveforms.h5 |
| dataset_sha256 | 42667e2f27be90bc18a387ce21e3c4bf4695db34e84411f0affb67d4e78422d4 |
| efficiency | 0.99949 |
| energy_unaccounted_W | -0.731456 |
| flux_linkage_pp_Vs | 0.0040004 |
| i_L_peak_A | 14.3154 |
| i_L_rms_A | 13.6771 |
| i_dc1_A | 12.5026 |
| i_dc2_A | 24.9925 |
| i_m_peak_A | 2.00097 |
| i_s_peak_A | 32.6286 |
| i_s_rms_A | 27.9273 |
| level | 1 |
| loss_W | 5.10381 |
| measured_phase_shift_deg | 22.5 |
| p_in_W | 10002.1 |
| p_out_W | 9997.01 |
| run_dir | ${RUN_DIR}/tasks/circuit-sim-level1-convergence/ngspice |
| summary_path | ${RUN_DIR}/tasks/circuit-sim-level1-convergence/ngspice/summary.json |
| valid | True |

| Switch | I rms (A) | I avg (A) | I turn-off mean |A| (A) | I peak fwd (A) | I peak rev (A) | V_ds max (V) | ZVS current condition | conduction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 9.669 | 6.249 | 14.256 | 14.310 | -14.258 | 800.0 | True | 0.499 |
| S2 | 9.674 | 6.254 | 14.262 | 14.315 | -14.252 | 800.0 | True | 0.499 |
| S3 | 9.674 | 6.254 | 14.262 | 14.315 | -14.252 | 800.0 | True | 0.499 |
| S4 | 9.669 | 6.249 | 14.256 | 14.310 | -14.258 | 800.0 | True | 0.499 |
| S5 | 19.742 | -12.491 | 32.516 | 32.620 | -32.614 | 400.0 | True | 0.499 |
| S6 | 19.753 | -12.502 | 32.501 | 32.605 | -32.629 | 400.0 | True | 0.499 |
| S7 | 19.753 | -12.502 | 32.501 | 32.605 | -32.629 | 400.0 | True | 0.499 |
| S8 | 19.742 | -12.491 | 32.516 | 32.620 | -32.614 | 400.0 | True | 0.499 |

Comparison with analytical SPS reference (tolerance 1.0%): **pass**

| Quantity | Expected | Simulated | Relative error |
| --- | --- | --- | --- |
| ports.port1.current_avg.value | 12.5 | 12.5026 | 2.12e-04 |
| ports.port2.current_avg.value | 25 | 24.9925 | 2.99e-04 |
| ports.port2.power_avg.value | 10000 | 9997.01 | 2.99e-04 |
| series_path.i_L_peak_abs.value | 14.2857 | 14.3154 | 2.08e-03 |
| series_path.i_L_rms.value | 13.6775 | 13.6771 | 2.99e-05 |

Verification metrics:

- comparison_vs_analytic_pass: True
- energy_balance_relative_unaccounted: -7.313e-05
- half_wave_antisymmetry_error_i_L: 0.0004084
- n_solver_warnings: 1
- periodic_steady_state: True
- periodicity_error: 1.879e-06
- volt_second_relative_imbalance: 0.00125

Model: `aipe-dab-ngspice-level1` v0.2.1 — validity: ideal switches with resistive on-state, E/F ideal transformer with linear magnetising inductance, stiff or RC ports

### circuit-sim-level2

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | fd02137d93835982b512fab509f1b68572bebdeafa92a3b37359af47ce9f0d4a |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level2/ngspice/waveforms.h5 |
| dataset_sha256 | 0ba7710b928cc2e6fb924ad991a5acbd5e7377f68cde89cd1fae6011172a21c0 |
| efficiency | 0.991084 |
| energy_unaccounted_W | 4.21248 |
| flux_linkage_pp_Vs | 0.00395159 |
| i_L_peak_A | 14.3449 |
| i_L_rms_A | 13.2998 |
| i_dc1_A | 12.1272 |
| i_dc2_A | 24.505 |
| i_m_peak_A | 2.02676 |
| i_s_peak_A | 31.2122 |
| i_s_rms_A | 27.1088 |
| level | 2 |
| loss_W | 131.226 |
| measured_phase_shift_deg | 22.2084 |
| p_in_W | 9694.38 |
| p_out_W | 9607.95 |
| run_dir | ${RUN_DIR}/tasks/circuit-sim-level2/ngspice |
| summary_path | ${RUN_DIR}/tasks/circuit-sim-level2/ngspice/summary.json |
| valid | True |

| Switch | I rms (A) | I avg (A) | I turn-off mean |A| (A) | I peak fwd (A) | I peak rev (A) | V_ds max (V) | ZVS current condition | conduction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 9.372 | 6.046 | 14.156 | 14.282 | -14.991 | 810.5 | True | 0.502 |
| S2 | 9.415 | 6.081 | 14.218 | 14.344 | -14.931 | 810.5 | True | 0.503 |
| S3 | 9.415 | 6.081 | 14.218 | 14.344 | -14.931 | 810.5 | True | 0.503 |
| S4 | 9.372 | 6.046 | 14.156 | 14.282 | -14.991 | 810.5 | True | 0.502 |
| S5 | 19.185 | -12.212 | 30.516 | 30.647 | -33.798 | 412.3 | True | 0.501 |
| S6 | 19.141 | -12.180 | 30.597 | 30.742 | -33.721 | 412.3 | True | 0.501 |
| S7 | 19.141 | -12.180 | 30.597 | 30.742 | -33.721 | 412.3 | True | 0.501 |
| S8 | 19.185 | -12.212 | 30.516 | 30.647 | -33.798 | 412.3 | True | 0.501 |

Comparison with analytical SPS reference (tolerance 10.0%): **pass**

| Quantity | Expected | Simulated | Relative error |
| --- | --- | --- | --- |
| ports.port1.current_avg.value | 12.5 | 12.1272 | 2.98e-02 |
| ports.port2.current_avg.value | 25 | 24.505 | 1.98e-02 |
| ports.port2.power_avg.value | 10000 | 9607.95 | 3.92e-02 |
| series_path.i_L_peak_abs.value | 14.2857 | 14.3449 | 4.14e-03 |
| series_path.i_L_rms.value | 13.6775 | 13.2998 | 2.76e-02 |

Verification metrics:

- comparison_vs_analytic_pass: True
- energy_balance_relative_unaccounted: 0.0004345
- half_wave_antisymmetry_error_i_L: 0.004405
- n_solver_warnings: 1
- periodic_steady_state: True
- periodicity_error: 0.0001716
- volt_second_relative_imbalance: 0.004955

Model: `aipe-dab-ngspice-level2` v0.2.1 — validity: behavioural switches, dead time, linear Coss, DC-link ESR/ESL; no manufacturer device physics

### control-baseline

| Output | Value |
| --- | --- |
| current_loop_crossover_Hz | 2000 |
| current_loop_gain_margin_dB | 9.98221 |
| current_loop_phase_margin_deg | 93.6483 |
| design_sha256 | 93b5629562950a14f6772664b0dec300642b76a5a22c589a881cf10131d83321 |
| plant_verification_all_valid | True |
| plant_verification_max_abs_rel_err_p2 | 0.000467545 |
| summary_path | ${RUN_DIR}/tasks/control-baseline/control/summary.json |
| voltage_loop_crossover_Hz | 300 |
| voltage_loop_gain_margin_dB | 28.3876 |
| voltage_loop_phase_margin_deg | 60 |
| worst_phase_margin_deg | 55.3609 |

Verification metrics:

- design_valid: True
- min_phase_margin_deg: 40
- phase_margins_ok: True
- plant_verification_max_abs_rel_err_p2: 0.0004675
- plant_verification_ok: True
- plant_verification_rows: 3
- scenario_results: {'fault': {'as_expected': True, 'expected': 'trip', 'final_mode': 'IDLE', 'tripped': True}, 'input_sag': {'as_expected': True, 'expected': 'trip', 'final_mode': 'FAULT', 'tripped': True}, 'nominal': {'as_expected': True, 'expected': 'no_trip', 'final_mode': 'OFF', 'tripped': False}}
- scenarios_as_expected: True

Model: `dab-sps-cycle-averaged-plant-with-discrete-controllers` v0.2.1 — validity: cycle-averaged lossless plant with one computation and one measurement sample of delay; no switching dynamics, sensor, ADC or firmware model

### magnetics-transformer-design

| Output | Value |
| --- | --- |
| copper_loss_W | 15.9079 |
| core_loss_W | 19.1377 |
| external_inductance_required_H | 3.34494e-05 |
| flux_density_peak_T | 0.146428 |
| hot_spot_temperature_rise_K | 63.0839 |
| leakage_inductance_H | 1.55058e-06 |
| magnetising_inductance_H | 0.00391342 |
| measurement_requests_count | 10 |
| result_path | ${RUN_DIR}/tasks/magnetics-transformer-design/magnetics-design-result.json |
| selected_core | core.tdk-e70-33-32 |
| total_loss_W | 35.0456 |
| turns_primary | 20 |
| turns_ratio_actual | 2 |
| turns_secondary | 10 |

Verification metrics:

- core_state_export_valid: True
- evaluated_candidates: 35
- external_inductance_consistent: True
- feasible_candidates: 12

Model: `aipe-magnetics-waveform-informed-transformer` v0.3.0 — validity: analytical: exact harmonics, per-layer Dowell, iGSE on the actual flux, 1-D leakage, lumped/network thermal; no FEA, no insulation design

### requirements

| Output | Value |
| --- | --- |
| operating_point_id | operating-point.nominal |
| state_id | aipe.workflow.dab-10kw-benchmark |

Verification metrics:

- core_schema_validation: {'errors': [], 'passed': True}

### semiconductor-screening

| Output | Value |
| --- | --- |
| dataset_sha256 | 0ba7710b928cc2e6fb924ad991a5acbd5e7377f68cde89cd1fae6011172a21c0 |
| junction_temperature_K | 398.15 |
| preferred_integration | discrete |
| primary_device_id | wolfspeed_c4ms047120k |
| primary_excluded_count | 8 |
| primary_loss_W | 9.04455 |
| primary_part_number | C4MS047120K |
| primary_rth_jc_K_per_W | 0.634779 |
| primary_tj_max_rating_K | 448.15 |
| primary_worst_case_switch | S3 |
| screening_path | ${RUN_DIR}/tasks/semiconductor-screening/screening.json |
| secondary_device_id | wolfspeed_c3m0025065k |
| secondary_excluded_count | 2 |
| secondary_loss_W | 17.4493 |
| secondary_part_number | C3M0025065K |
| secondary_rth_jc_K_per_W | 0.45758 |
| secondary_tj_max_rating_K | 448.15 |
| secondary_worst_case_switch | S8 |
| semiconductor_loss_total_W_at_tj | 105.975 |

Verification metrics:

- loss_evaluation_complete: True
- loss_evaluations: ['primary', 'secondary']
- primary_candidates: 11
- secondary_candidates: 17
- selection_complete: True

Model: `aipe-devices-dab-screening` v3.2.0 — validity: manufacturer PLECS loss tensors (tier A) and datasheet points scaled linearly in V and I (tier B); no Coss/Eoss data, ZVS by current condition only; no measured evidence

### thermal-cooling-design

| Output | Value |
| --- | --- |
| best_option | liquid-cold-plate-Al-100x100-16-minichannels-water-2lpm |
| devices_per_sink | 4 |
| t_ambient_C | 40 |
| tj_max_best_option_C | 63.0435 |
| worst_bridge | secondary |

Verification metrics:

- best_option_within_absolute_limit: True
- best_option_within_design_limit: True
- knee_feasible: True
- stage_a_candidates: 8
- stage_a_feasible: 6

Model: `aipe-thermal-cooling-comparison-and-stage-a` v1.0.0 — validity: analytical correlations (Elenbaas/Bar-Cohen natural convection, Teertstra-Yovanovich-Culham channels, Lee spreading, Shah-London/Gnielinski cold plate) with the validity notes recorded per evaluation; no CFD/FEM/measurement

## 4. Figures

![circuit-sim-level1](figures/circuit-sim-level1-figure-overview.png)

`figures/circuit-sim-level1-figure-overview.png` (sha256 48400fcc455ef787, task circuit-sim-level1)

![circuit-sim-level1](figures/circuit-sim-level1-figure-switches.png)

`figures/circuit-sim-level1-figure-switches.png` (sha256 13e41aa06da90231, task circuit-sim-level1)

![circuit-sim-level1-convergence](figures/circuit-sim-level1-convergence-figure-overview.png)

`figures/circuit-sim-level1-convergence-figure-overview.png` (sha256 2031624f3a7b219f, task circuit-sim-level1-convergence)

![circuit-sim-level1-convergence](figures/circuit-sim-level1-convergence-figure-switches.png)

`figures/circuit-sim-level1-convergence-figure-switches.png` (sha256 d7daa1f176f9754b, task circuit-sim-level1-convergence)

![circuit-sim-level2](figures/circuit-sim-level2-figure-overview.png)

`figures/circuit-sim-level2-figure-overview.png` (sha256 5427607c3c81528b, task circuit-sim-level2)

![circuit-sim-level2](figures/circuit-sim-level2-figure-switches.png)

`figures/circuit-sim-level2-figure-switches.png` (sha256 9a058f45c02cfea2, task circuit-sim-level2)

![control-baseline](figures/control-baseline-closed_loop_fault.png)

`figures/control-baseline-closed_loop_fault.png` (sha256 77af4ef39fb44a23, task control-baseline)

![control-baseline](figures/control-baseline-closed_loop_input_sag.png)

`figures/control-baseline-closed_loop_input_sag.png` (sha256 5c75d85b4660fb24, task control-baseline)

![control-baseline](figures/control-baseline-closed_loop_nominal.png)

`figures/control-baseline-closed_loop_nominal.png` (sha256 e5174b2cb9b1c952, task control-baseline)

![control-baseline](figures/control-baseline-gate_pattern.png)

`figures/control-baseline-gate_pattern.png` (sha256 47667efbe15fd1a1, task control-baseline)

## 5. Verification gates

| Gate | Status | Checks |
| --- | --- | --- |
| analytical | **pass** | analytic-sps:completed, control-baseline:completed, magnetics-transformer-design:completed, semiconductor-screening:completed, thermal-cooling-design:completed  |
| software | **pass** | requirements:completed  |
| circuit_simulation | **pass** | circuit-sim-level1:completed, circuit-sim-level1-convergence:completed, circuit-sim-level2:completed  |
| field_simulation | **blocked** | fem-heatsink:blocked, fem-transformer-window:blocked  |
| cad_pcb | **blocked** | cad-heatsink:blocked, cad-transformer:blocked, pcb-erc-drc:blocked  |
| engineering_review | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |
| experimental | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |
| hardware_qualification | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |

Passing an earlier gate does not imply a later one has passed. Experimental measurement and hardware qualification are outside this software workflow.

## 6. Blocked and failed items

- BLOCKED `cad-heatsink`: python package aipe_cad (AIPE-CAD-Agent) is not installed: pip install -e ../AIPE-CAD-Agent; freecad (freecadcmd) not found
- BLOCKED `cad-transformer`: python package aipe_cad (AIPE-CAD-Agent) is not installed: pip install -e ../AIPE-CAD-Agent; freecad (freecadcmd) not found
- BLOCKED `fem-heatsink`: python package aipe_fieldsim (AIPE-Field-Simulation) is not installed: pip install -e ../AIPE-Field-Simulation; gmsh not found; elmer not found
- BLOCKED `fem-transformer-window`: python package aipe_fieldsim (AIPE-Field-Simulation) is not installed: pip install -e ../AIPE-Field-Simulation; gmsh not found; elmer not found
- BLOCKED `pcb-erc-drc`: kicad-cli not found; AIPE-PCB-Agent checkout not found (the generated boards are read from it)

## 7. Engineering State

Final state id `aipe.workflow.dab-10kw-benchmark`, validation status **simulated**, simulation status **completed**, architecture stage **candidate**; 10 evidence records, 9 state versions (all preserved under `state/`).

- Limitation: Initial state: requested ratings and documented assumptions only; no component, loss, simulation or measurement claimed.

## 8. Reproduction

```
aipe-workflows doctor --qualify
aipe-workflows run <specification.yaml> --run-dir <run-dir>
aipe-workflows verify dab-10kw-linux
aipe-workflows report dab-10kw-linux
```
