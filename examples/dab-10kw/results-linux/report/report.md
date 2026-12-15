# Simulation-driven dual-active-bridge converter design — engineering review package

Run `dab-10kw-linux-reference` · workflow `aipe.workflow.converter-dab` · status **completed_with_blocked** · created 2026-12-15T21:46:25Z · specification hash `d38c34a8afa2a50c`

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

Platform: Linux 7.0.0-1020-azure (x86_64); Python 3.11.18

| Tool | Found | Version | Qualified | Path |
| --- | --- | --- | --- | --- |
| elmer | True | 26.2 | True | `/usr/bin/ElmerSolver` |
| freecad | True | 1.1.3 | True | `/home/runner/micromamba/envs/freecad/bin/freecadcmd` |
| git | True | 2.56.1 | not tested | `/usr/bin/git` |
| gmsh | True | 4.15.2 | True | `/opt/hostedtoolcache/Python/3.11.18/x64/lib/python3.11/site-packages/gmsh.py` |
| kicad-cli | True | 10.0.9 | True | `/usr/bin/kicad-cli` |
| ltspice | False |  | not tested | `` |
| ngspice | True | 42 | True | `/usr/bin/ngspice` |
| node | True | 22.23.5 | not tested | `/usr/local/bin/node` |
| openfoam | False |  | not tested | `` |
| python | True | 3.11.18 | not tested | `/opt/hostedtoolcache/Python/3.11.18/x64/bin/python` |
| xyce | False |  | not tested | `` |

Installed AIPE packages: aipe-cad 0.3.0, aipe-core 0.2.3, aipe-devices 3.4.1, aipe-electrical 0.6.0, aipe-fieldsim 0.3.0, aipe-magnetics-database 0.5.0, aipe-magnetics-design 0.8.0, aipe-thermal 0.3.2, aipe-workflows 0.5.1

| Repository checkout | Release tag | Commit | Modified |
| --- | --- | --- | --- |
| AIPE-CAD-Agent | v0.3.0 | `fc5f8980e93d` | no |
| AIPE-Core | v0.2.3 | `d1d2de7c0327` | no |
| AIPE-Electrical-Design | v0.6.0 | `31d76ee03737` | no |
| AIPE-Field-Simulation | v0.3.0 | `692243102100` | no |
| AIPE-Magnetics-Database | v0.5.0 | `59bd6138d39e` | no |
| AIPE-Magnetics-Design | v0.8.0 | `ee9d704fedd6` | no |
| AIPE-PCB-Agent | v0.4.1 | `b20ae9ebc4bc` | no |
| AIPE-Registry | v0.3.5 | `7dca1c1155c9` | no |
| AIPE-Semiconductor-Database | v3.4.1 | `1812ed13b1f5` | no |
| AIPE-Thermal-Design | v0.3.2 | `8d3d846d7bf9` | no |

## 3. Task execution

15 of 18 tasks executed in this run. A task shown as **blocked** was not executed and has no result here; its gate is not passed.

| Task | Gate | Status | Tool | Message |
| --- | --- | --- | --- | --- |
| analytic-sps | analytical | **completed** | aipe.electrical-design.dab-sps 0.6.0 |  |
| cad-heatsink | cad_pcb | **completed** | tool.freecad 1.1.3 |  |
| cad-transformer | cad_pcb | **completed** | tool.freecad 1.1.3 |  |
| circuit-sim-level1 | circuit_simulation | **completed** | tool.ngspice 42 |  |
| circuit-sim-level1-convergence | circuit_simulation | **completed** | tool.ngspice 42 |  |
| circuit-sim-level2 | circuit_simulation | **completed** | tool.ngspice 42 |  |
| control-baseline | analytical | **completed** | aipe.electrical-design.dab-control 0.6.0 |  |
| fem-heatsink | field_simulation | **completed** | tool.elmer 26.2 |  |
| fem-transformer-window | field_simulation | **completed** | tool.elmer 26.2 |  |
| magnetics-transformer-design | analytical | **completed** | aipe.magnetics-design.waveform-informed-design 0.8.0 |  |
| pcb-control-routed | cad_pcb | **blocked** |   | long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-control-routed) |
| pcb-primary-devices | cad_pcb | **completed** | aipe.pcb-agent 0.4.1 |  |
| pcb-primary-routed | cad_pcb | **blocked** |   | long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-primary-routed) |
| pcb-secondary-devices | cad_pcb | **completed** | aipe.pcb-agent 0.4.1 |  |
| pcb-secondary-routed | cad_pcb | **blocked** |   | long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-secondary-routed) |
| requirements | software | **completed** | aipe.core.validate 0.1.0 |  |
| semiconductor-screening | analytical | **completed** | aipe.semiconductor-database.dab-screening 3.4.1 |  |
| thermal-cooling-design | analytical | **completed** | aipe.thermal-design.cooling-screening 0.3.2 |  |

### analytic-sps

| Output | Value |
| --- | --- |
| evidence_id | evidence.analytic-sps-4e6680 |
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

Model: `sps-lossless-ideal-transformer` v0.6.0 — validity: |phi| <= pi/2, stiff DC ports, L_m >> L; magnetising current and losses not modelled; ZVS by current direction only

### cad-heatsink

| Output | Value |
| --- | --- |
| body_count | 19 |
| bridge | secondary |
| candidate_id | A-001 |
| check_status | review |
| device_part_number | C3M0025065K |
| mass_kg | 0.290308 |
| sink_mass_analytical_kg | 0.278254 |
| sink_mass_cad_kg | 0.274753 |
| sink_mass_cad_vs_analytical_relative | -0.0125814 |
| volume_m3 | 0.000106085 |

Verification metrics:

- build_ok: True
- check_status: review
- no_hard_failures: True
- sink_mass_cad_vs_analytical_relative: -0.01258

Model: `aipe-cad-plate-fin-heatsink` v0.3.0 — validity: illustrative parametric geometry of the Stage A candidate with two TO-247 devices on isolation pads; no DFM or thermal claim

### cad-transformer

| Output | Value |
| --- | --- |
| barrier_m | 0.0002 |
| body_count | 16 |
| check_status | review |
| core | core.tdk-e70-33-32 |
| core_name | E 70/33/32 |
| magnetics_copper_mass_kg | 0.182137 |
| magnetics_mass_kg | 0.696137 |
| margin_m | 0 |
| mass_kg | 0.863696 |
| volume_m3 | 0.000194594 |

Verification metrics:

- build_ok: True
- check_status: review
- clearance_pairs: {'fail': 0, 'no_bodies': 0, 'pass': 2, 'review': 1}
- interference_count: 0
- no_hard_failures: True

Model: `aipe-cad-parametric-transformer` v0.3.0 — validity: illustrative parametric geometry: homogenised concentric windings, plain pin terminals, no DFM, thermal or EM claim; clearance checks use straight/one-bend air paths with caller-supplied required values

### circuit-sim-level1

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | c991ac25a9b35e3cde604a3f65f587ad7d84afb8df99f6ef8ba52769ccb27274 |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level1/ngspice/waveforms.h5 |
| dataset_sha256 | 87c8daae2a7485ccd770046cf87a73f82a4eb58ab0fb7b79ec18bcdfcdb8d9de |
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

Model: `aipe-dab-ngspice-level1` v0.6.0 — validity: ideal switches with resistive on-state, E/F ideal transformer with linear magnetising inductance, stiff or RC ports

### circuit-sim-level1-convergence

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | c0eee15f542eb26cc689f19270fab3ad7f18ec125ecfe719c698cfd17407423a |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level1-convergence/ngspice/waveforms.h5 |
| dataset_sha256 | 638e52ad218be530ce92a95599f8f16d284773a2913374fc0aeb04520956c4a7 |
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

Model: `aipe-dab-ngspice-level1` v0.6.0 — validity: ideal switches with resistive on-state, E/F ideal transformer with linear magnetising inductance, stiff or RC ports

### circuit-sim-level2

| Output | Value |
| --- | --- |
| circuit_spec_sha256 | bee393a8362fc00f63fa031af179711a071263b871a50deffd6a236e2434fc75 |
| dataset | ${RUN_DIR}/tasks/circuit-sim-level2/ngspice/waveforms.h5 |
| dataset_sha256 | b52684138392e68f0614cc19f784300eeeec552e51fb3c6a16ffdfe698f34b80 |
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

Model: `aipe-dab-ngspice-level2` v0.6.0 — validity: behavioural switches, dead time, linear Coss, DC-link ESR/ESL; no manufacturer device physics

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

Model: `dab-sps-cycle-averaged-plant-with-discrete-controllers` v0.6.0 — validity: cycle-averaged lossless plant with one computation and one measurement sample of delay; no switching dynamics, sensor, ADC or firmware model

### fem-heatsink

| Output | Value |
| --- | --- |
| Q_convective_W | 34.8986 |
| R_th_analytical_candidate_K_per_W | 0.51813 |
| R_th_fem_vs_analytical_relative | 0.0851829 |
| R_th_footprint_mean_K_per_W | 0.543492 |
| R_th_hotspot_K_per_W | 0.562266 |
| T_ambient_K | 313.15 |
| T_max_K | 332.772 |
| T_rise_hotspot_K | 19.6223 |
| candidate_id | A-001 |
| convective_area_m2 | 0.0726742 |
| device_power_W | 17.4493 |
| geometry_note | Stage A knee candidate A-001 (Al-6063-T5, forced cooling); two TO-247 footprints at the model's fixed positions; film coefficient is the Stage A correlation value, not a CFD result |
| geometry_source | Stage A knee candidate A-001 (Al-6063-T5, forced cooling) |
| h_W_per_m2_K | 31.1347 |
| summary_path | ${RUN_DIR}/tasks/fem-heatsink/fem/summary.json |

Verification metrics:

- R_th_fem_vs_analytical_relative: 0.08518
- checks_passed: True
- convergence: [{'elements': 36578, 'h_m': 0.003038557476, 'level': 0, 'nodes': 12048, 'value': 332.7091153767}, {'elements': 82173, 'h_m': 0.002025704984, 'level': 1, 'nodes': 25964, 'rel_change_vs_previous': 0.00018988393187979483, 'value': 332.7722914917}]
- energy_balance_ok: True
- status: executed

Model: `fieldsim-heatsink-3d-conduction` v0.3.0 — validity: 3-D steady conduction in a plate-fin sink with a uniform convective film coefficient supplied as input (from the Stage A correlation); no CFD, no TIM, no package spreading; two footprints only

### fem-transformer-window

| Output | Value |
| --- | --- |
| F_R_litz_proximity_estimate | 1.29145 |
| I1_A | 14.3151 |
| L_leakage_primary_H_1d_estimate | 1.55058e-06 |
| L_leakage_primary_H_fem | 1.48833e-06 |
| L_leakage_primary_H_magnetics_design | 1.55058e-06 |
| L_magnetising_primary_H_fem | 0.0051834 |
| L_magnetising_primary_H_reluctance_estimate | 0.00417668 |
| geometry_note | core window from catalogue record core.tdk-e70-33-32 (E 70/33/32): centre leg 22.0 mm, window 13.0 x 43.8 mm, depth 32.0 mm; homogenised rectangular winding blocks (no individual turns); 2-D planar approximation of the E-core window |
| geometry_source | core window from catalogue record core.tdk-e70-33-32 (E 70/33/32): centre leg 22.0 mm, window 13.0 x 43.8 mm, depth 32.0 mm |
| interleaved | True |
| leakage_fem_vs_1d_relative | -0.0401475 |
| leakage_fem_vs_magnetics_relative | -0.0401475 |
| max_B_window_T | 0.00446912 |
| summary_path | ${RUN_DIR}/tasks/fem-transformer-window/fem/summary.json |

Verification metrics:

- checks_passed: True
- finest_level_relative_change: 0.01412
- leakage_fem_vs_magnetics_relative: -0.04015
- mesh_levels: 2
- status: executed

Model: `fieldsim-transformer-window-2d` v0.3.0 — validity: 2-D planar window magnetostatics with homogenised winding blocks on the selected core's window and the magnetics parametric layout (package default window when the record is unavailable); no 3-D end effects, no core loss; proximity factor is a strand-level estimate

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

Model: `aipe-magnetics-waveform-informed-transformer` v0.8.0 — validity: analytical: exact harmonics, per-layer Dowell, iGSE on the actual flux, 1-D leakage, lumped/network thermal; no FEA, no insulation design

### pcb-primary-devices

| Output | Value |
| --- | --- |
| board | primary-power |
| expected_bridge_mpn | C4MS047120K |
| failed_stage | None |
| outcome | partial |
| reason | only the stages schematic, floorplan were asked for; nothing was routed and no DRC was run; ERC: 0 errors, 0 warnings |
| routing | None |
| selection_applied | True |
| what_this_is | partial build: the run's devices are placed and ERC was executed; nothing was routed and no DRC was run; not a board |

Verification metrics:

- clean: False
- drc_errors: None
- drc_executed: False
- drc_warnings: None
- erc_errors: 0
- erc_executed: True
- erc_warnings: 0
- open_connections: None
- outcome: partial
- routing_counts_depend_on_machine_speed: None
- routing_stopped_by: None
- schematic_parity_errors: None
- selection_applied: True
- task_checks_passed: True

Model: `aipe-pcb-board-build` v10.0.9 — validity: A CAD statement about the generated files under the recorded rule set: ERC and DRC counts, pad/net equality, export hashes. Not a statement that the board is correct, complete or manufacturable. Nothing was fabricated, energised or measured.

### pcb-secondary-devices

| Output | Value |
| --- | --- |
| board | secondary-power |
| expected_bridge_mpn | C3M0025065K |
| failed_stage | None |
| outcome | partial |
| reason | only the stages schematic, floorplan were asked for; nothing was routed and no DRC was run; ERC: 0 errors, 0 warnings |
| routing | None |
| selection_applied | True |
| what_this_is | partial build: the run's devices are placed and ERC was executed; nothing was routed and no DRC was run; not a board |

Verification metrics:

- clean: False
- drc_errors: None
- drc_executed: False
- drc_warnings: None
- erc_errors: 0
- erc_executed: True
- erc_warnings: 0
- open_connections: None
- outcome: partial
- routing_counts_depend_on_machine_speed: None
- routing_stopped_by: None
- schematic_parity_errors: None
- selection_applied: True
- task_checks_passed: True

Model: `aipe-pcb-board-build` v10.0.9 — validity: A CAD statement about the generated files under the recorded rule set: ERC and DRC counts, pad/net equality, export hashes. Not a statement that the board is correct, complete or manufacturable. Nothing was fabricated, energised or measured.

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
| dataset_sha256 | b52684138392e68f0614cc19f784300eeeec552e51fb3c6a16ffdfe698f34b80 |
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

Model: `aipe-devices-dab-screening` v3.4.1 — validity: manufacturer PLECS loss tensors (tier A) and datasheet points scaled linearly in V and I (tier B); no Coss/Eoss data, ZVS by current condition only; no measured evidence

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

![cad-heatsink](figures/cad-heatsink-dab_heatsink.png)

`figures/cad-heatsink-dab_heatsink.png` (sha256 6076ee21b438a43d, task cad-heatsink)

![cad-transformer](figures/cad-transformer-dab_transformer.png)

`figures/cad-transformer-dab_transformer.png` (sha256 9e4705bb0f202178, task cad-transformer)

![circuit-sim-level1](figures/circuit-sim-level1-figure-overview.png)

`figures/circuit-sim-level1-figure-overview.png` (sha256 5fb0537e149d9d76, task circuit-sim-level1)

![circuit-sim-level1](figures/circuit-sim-level1-figure-switches.png)

`figures/circuit-sim-level1-figure-switches.png` (sha256 50ae983d13237951, task circuit-sim-level1)

![circuit-sim-level1-convergence](figures/circuit-sim-level1-convergence-figure-overview.png)

`figures/circuit-sim-level1-convergence-figure-overview.png` (sha256 d7a52f3c642ca3e2, task circuit-sim-level1-convergence)

![circuit-sim-level1-convergence](figures/circuit-sim-level1-convergence-figure-switches.png)

`figures/circuit-sim-level1-convergence-figure-switches.png` (sha256 6379297420612002, task circuit-sim-level1-convergence)

![circuit-sim-level2](figures/circuit-sim-level2-figure-overview.png)

`figures/circuit-sim-level2-figure-overview.png` (sha256 25a3d855258215fc, task circuit-sim-level2)

![circuit-sim-level2](figures/circuit-sim-level2-figure-switches.png)

`figures/circuit-sim-level2-figure-switches.png` (sha256 82529baf2bd99a40, task circuit-sim-level2)

![control-baseline](figures/control-baseline-closed_loop_fault.png)

`figures/control-baseline-closed_loop_fault.png` (sha256 9020c08001e4a430, task control-baseline)

![control-baseline](figures/control-baseline-closed_loop_input_sag.png)

`figures/control-baseline-closed_loop_input_sag.png` (sha256 8a00988c3fa764b9, task control-baseline)

![control-baseline](figures/control-baseline-closed_loop_nominal.png)

`figures/control-baseline-closed_loop_nominal.png` (sha256 c9d088233f3f6aa3, task control-baseline)

![control-baseline](figures/control-baseline-gate_pattern.png)

`figures/control-baseline-gate_pattern.png` (sha256 6f266c82a768a68b, task control-baseline)

![fem-heatsink](figures/fem-heatsink-base_bottom_temperature.png)

`figures/fem-heatsink-base_bottom_temperature.png` (sha256 d05026d6e4435315, task fem-heatsink)

![fem-heatsink](figures/fem-heatsink-base_bottom_temperature.png)

`figures/fem-heatsink-base_bottom_temperature.png` (sha256 dc2ba258f5a1a2e7, task fem-heatsink)

![fem-transformer-window](figures/fem-transformer-window-convergence_L_leakage.png)

`figures/fem-transformer-window-convergence_L_leakage.png` (sha256 a413cc9975a21a10, task fem-transformer-window)

![fem-transformer-window](figures/fem-transformer-window-B_leakage.png)

`figures/fem-transformer-window-B_leakage.png` (sha256 26d8d9f74ec43b2f, task fem-transformer-window)

![fem-transformer-window](figures/fem-transformer-window-B_leakage.png)

`figures/fem-transformer-window-B_leakage.png` (sha256 88ff792c6e105493, task fem-transformer-window)

![fem-transformer-window](figures/fem-transformer-window-B_magnetising.png)

`figures/fem-transformer-window-B_magnetising.png` (sha256 37d4db08b77c2f11, task fem-transformer-window)

## 5. Verification gates

| Gate | Status | Checks |
| --- | --- | --- |
| analytical | **pass** | analytic-sps:completed, control-baseline:completed, magnetics-transformer-design:completed, semiconductor-screening:completed, thermal-cooling-design:completed  |
| software | **pass** | requirements:completed  |
| circuit_simulation | **pass** | circuit-sim-level1:completed, circuit-sim-level1-convergence:completed, circuit-sim-level2:completed  |
| field_simulation | **pass** | fem-heatsink:completed, fem-transformer-window:completed  |
| cad_pcb | **partial** | cad-heatsink:completed, cad-transformer:completed, pcb-control-routed:blocked, pcb-primary-devices:completed, pcb-primary-routed:blocked, pcb-secondary-devices:completed, pcb-secondary-routed:blocked  |
| engineering_review | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |
| experimental | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |
| hardware_qualification | **not_run** | — no record: requires human review / laboratory measurement / hardware qualification outside this workflow |

Passing an earlier gate does not imply a later one has passed. Experimental measurement and hardware qualification are outside this software workflow.

## 6. Blocked and failed items

- BLOCKED `pcb-control-routed`: long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-control-routed)
- BLOCKED `pcb-primary-routed`: long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-primary-routed)
- BLOCKED `pcb-secondary-routed`: long-running task not started: it runs only when asked (run --with-long, or --with-long pcb-secondary-routed)

## 7. Engineering State

Final state id `aipe.workflow.dab-10kw-benchmark`, validation status **simulated**, simulation status **completed**, architecture stage **candidate**; 14 evidence records, 13 state versions (all preserved under `state/`).

- Limitation: Initial state: requested ratings and documented assumptions only; no component, loss, simulation or measurement claimed.

## 8. Reproduction

```
aipe-workflows doctor --qualify
aipe-workflows run <specification.yaml> --run-dir <run-dir>
aipe-workflows verify dab-10kw-linux-reference
aipe-workflows report dab-10kw-linux-reference
```
