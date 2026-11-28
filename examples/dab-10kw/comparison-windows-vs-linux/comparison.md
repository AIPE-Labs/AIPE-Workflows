# Run comparison

- reference: `examples/dab-10kw/results`
- candidate: `examples/dab-10kw/results-linux`
- relative tolerance: 0.001

2875 values compared in 9 tasks: 1998 identical, 877 differ, 58 outside tolerance; largest relative difference 0.508.

Tasks with an envelope only in the reference (not executed in the candidate): cad-heatsink, cad-transformer, fem-heatsink, fem-transformer-window, pcb-erc-drc

| task | compared | identical | differ | outside tolerance | max rel. diff | only in reference | only in candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| analytic-sps | 58 | 57 | 1 | 1 | 0 | 8 | 25 |
| circuit-sim-level1 | 115 | 38 | 77 | 9 | 0.139 | 0 | 0 |
| circuit-sim-level1-convergence | 115 | 42 | 73 | 6 | 0.0933 | 0 | 0 |
| circuit-sim-level2 | 115 | 33 | 82 | 15 | 0.0733 | 0 | 0 |
| control-baseline | 200 | 184 | 16 | 7 | 0.508 | 0 | 12 |
| magnetics-transformer-design | 1069 | 755 | 314 | 0 | 3.44e-05 | 0 | 0 |
| requirements | 39 | 39 | 0 | 0 | 0 | 0 | 0 |
| semiconductor-screening | 861 | 672 | 189 | 17 | 0.0153 | 0 | 0 |
| thermal-cooling-design | 303 | 178 | 125 | 3 | 0.000299 | 0 | 0 |

## analytic-sps

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `summary.assumptions[1]` | "All series inductance (external plus leakage) lumped and... | "All series inductance (external plus leakage) lumped and... | n/a | no |

Only in the reference (8): `summary.inputs.series_inductance_primary_referred.unit`, `summary.inputs.series_inductance_primary_referred.value`, `summary.zvs.limits.both_bridges_min_phi_rad`, `summary.zvs.limits.d`, `summary.zvs.limits.primary_min_phi_rad`, `summary.zvs.limits.secondary_min_phi_rad`, `summary.zvs.primary`, `summary.zvs.secondary`

Only in the candidate (25): `power_flow_direction`, `summary.assumptions[3]`, `summary.derived.power_flow_direction`, `summary.derived.secondary_switching_current_primary_referred.unit`, `summary.derived.secondary_switching_current_primary_referred.value`, `summary.inputs.phase_shift_deg.unit`, `summary.inputs.phase_shift_deg.value`, `summary.inputs.series_inductance_total_primary_referred.unit`, `summary.inputs.series_inductance_total_primary_referred.value`, `summary.inputs.turns_ratio_ns_np.unit`, `summary.inputs.turns_ratio_ns_np.value`, `summary.model_version` ...

## circuit-sim-level1

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `comparison_vs_analytic.items.series_path.i_L_rms.value.relative_error` | 2.81008e-05 | 3.26227e-05 | 0.139 | no |
| `energy_unaccounted_W` | -0.659528 | -0.754456 | 0.126 | no |
| `comparison_vs_analytic.items.ports.port2.current_avg.value.relative_error` | 0.000318656 | 0.000301174 | 0.0549 | no |
| `comparison_vs_analytic.items.ports.port2.power_avg.value.relative_error` | 0.000318656 | 0.000301174 | 0.0549 | no |
| `comparison_vs_analytic.items.ports.port1.current_avg.value.relative_error` | 0.000198983 | 0.000206978 | 0.0386 | no |
| `steady_state.periodicity_error` | 1.75343e-06 | 1.69637e-06 | 0.0325 | no |
| `loss_W` | 5.17639 | 5.08152 | 0.0183 | no |
| `steady_state.max_relative_change_in_window` | 1.57027e-10 | 1.56569e-10 | 0.00292 | no |
| `comparison_vs_analytic.items.series_path.i_L_peak_abs.value.relative_error` | 0.00206103 | 0.00205847 | 0.00124 | no |
| `switches.S1.conduction_fraction` | 0.499789 | 0.499867 | 0.000154 | yes |
| `switches.S4.conduction_fraction` | 0.499789 | 0.499867 | 0.000154 | yes |
| `switches.S5.conduction_fraction` | 0.499789 | 0.499867 | 0.000154 | yes |

(65 further differing values are in the JSON result.)

## circuit-sim-level1-convergence

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `energy_unaccounted_W` | -0.663222 | -0.731456 | 0.0933 | no |
| `comparison_vs_analytic.items.series_path.i_L_rms.value.relative_error` | 3.1555e-05 | 2.9892e-05 | 0.0527 | no |
| `comparison_vs_analytic.items.ports.port2.power_avg.value.relative_error` | 0.000308291 | 0.000298764 | 0.0309 | no |
| `comparison_vs_analytic.items.ports.port2.current_avg.value.relative_error` | 0.000308291 | 0.000298764 | 0.0309 | no |
| `loss_W` | 5.17203 | 5.10381 | 0.0132 | no |
| `comparison_vs_analytic.items.ports.port1.current_avg.value.relative_error` | 0.000208912 | 0.000211618 | 0.0128 | no |
| `steady_state.max_relative_change_in_window` | 1.40856e-10 | 1.40907e-10 | 0.000365 | yes |
| `steady_state.periodicity_error` | 1.87854e-06 | 1.87921e-06 | 0.000355 | yes |
| `switches.S1.conduction_fraction` | 0.499227 | 0.499264 | 7.32e-05 | yes |
| `switches.S4.conduction_fraction` | 0.499227 | 0.499264 | 7.32e-05 | yes |
| `switches.S5.conduction_fraction` | 0.499227 | 0.499264 | 7.32e-05 | yes |
| `switches.S8.conduction_fraction` | 0.499227 | 0.499264 | 7.32e-05 | yes |

(61 further differing values are in the JSON result.)

## circuit-sim-level2

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `energy_unaccounted_W` | 4.54552 | 4.21248 | 0.0733 | no |
| `comparison_vs_analytic.items.series_path.i_L_peak_abs.value.relative_error` | 0.00406914 | 0.00414394 | 0.0181 | no |
| `switches.S2.i_peak_rev_A` | -14.703 | -14.9308 | 0.0153 | no |
| `switches.S3.i_peak_rev_A` | -14.703 | -14.9308 | 0.0153 | no |
| `steady_state.max_relative_change_in_window` | 1.36971e-05 | 1.38259e-05 | 0.00932 | no |
| `switches.S1.i_peak_rev_A` | -14.9095 | -14.9909 | 0.00544 | no |
| `switches.S4.i_peak_rev_A` | -14.9095 | -14.9909 | 0.00544 | no |
| `steady_state.periodicity_error` | 0.000172557 | 0.000171641 | 0.00531 | no |
| `switches.S2.conduction_fraction` | 0.500296 | 0.502767 | 0.00491 | no |
| `switches.S3.conduction_fraction` | 0.500296 | 0.502767 | 0.00491 | no |
| `switches.S1.conduction_fraction` | 0.500148 | 0.502471 | 0.00462 | no |
| `switches.S4.conduction_fraction` | 0.500148 | 0.502471 | 0.00462 | no |

(70 further differing values are in the JSON result.)

## control-baseline

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `plant_verification_rows[2].rel_err_p1` | 0.000195698 | 0.00039742 | 0.508 | no |
| `plant_verification_rows[2].rel_err_p2` | -0.000683626 | -0.000450237 | 0.341 | no |
| `plant_verification_max_abs_rel_err_p2` | 0.000683626 | 0.000467545 | 0.316 | no |
| `plant_verification_rows[0].rel_err_p1` | -6.8858e-06 | -8.44163e-06 | 0.184 | no |
| `plant_verification_rows[1].rel_err_p1` | 9.66815e-05 | 8.86644e-05 | 0.0829 | no |
| `plant_verification_rows[0].rel_err_p2` | -0.000247354 | -0.000259074 | 0.0452 | no |
| `plant_verification_rows[1].rel_err_p2` | -0.000448856 | -0.000467545 | 0.04 | no |
| `plant_verification_rows[2].p2_ngspice_W` | 14311.2 | 14314.5 | 0.000233 | yes |
| `plant_verification_rows[2].p1_ngspice_W` | 14323.8 | 14326.7 | 0.000202 | yes |
| `plant_verification_rows[1].p2_ngspice_W` | 9995.51 | 9995.32 | 1.87e-05 | yes |
| `plant_verification_rows[0].p2_ngspice_W` | 4795.99 | 4795.94 | 1.17e-05 | yes |
| `plant_verification_rows[1].p1_ngspice_W` | 10001 | 10000.9 | 8.02e-06 | yes |

(4 further differing values are in the JSON result.)

Only in the candidate (12): `scenario_results.fault.as_expected`, `scenario_results.fault.expected`, `scenario_results.fault.final_mode`, `scenario_results.fault.tripped`, `scenario_results.input_sag.as_expected`, `scenario_results.input_sag.expected`, `scenario_results.input_sag.final_mode`, `scenario_results.input_sag.tripped`, `scenario_results.nominal.as_expected`, `scenario_results.nominal.expected`, `scenario_results.nominal.final_mode`, `scenario_results.nominal.tripped`

## magnetics-transformer-design

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `square_current_comparison.actual_currents.secondary_peak_A` | 32.6285 | 32.6274 | 3.44e-05 | yes |
| `square_current_comparison.copper_loss_total_W.square_rms_dowell_at_fundamental_v02_method` | 12.9331 | 12.9332 | 5.97e-06 | yes |
| `square_current_comparison.copper_loss_W.square_rms_dowell_at_fundamental_v02_method.primary` | 7.66875 | 7.66879 | 5.97e-06 | yes |
| `square_current_comparison.public_design_transformer.copper_loss_W` | 15.2698 | 15.2699 | 5.97e-06 | yes |
| `square_current_comparison.copper_loss_W.square_rms_dowell_at_fundamental_v02_method.secondary` | 5.26438 | 5.26441 | 5.97e-06 | yes |
| `square_current_comparison.rms_ratio_actual_over_square.secondary` | 1.11725 | 1.11725 | 3.02e-06 | yes |
| `square_current_comparison.rms_ratio_actual_over_square.primary` | 1.09432 | 1.09432 | 3.01e-06 | yes |
| `square_current_comparison.square_currents.primary_rms_A` | 12.4983 | 12.4983 | 2.99e-06 | yes |
| `square_current_comparison.square_currents.secondary_rms_A` | 24.9965 | 24.9966 | 2.99e-06 | yes |
| `excitation.throughput_power_W` | 10000.3 | 10000.3 | 2.98e-06 | yes |
| `square_current_comparison.throughput_power_W` | 10000.3 | 10000.3 | 2.98e-06 | yes |
| `candidates_top[3].magnetising_current_share_of_primary_peak` | 0.0409155 | 0.0409156 | 2.38e-06 | yes |

(302 further differing values are in the JSON result.)

## semiconductor-screening

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `primary_loss_evaluation.coverage_gaps[1].detail` | "gate_resistance_off 2.5 Ohm between source points 2 and ... | "gate_resistance_off 2.5 Ohm between source points 2 and ... | n/a | no |
| `primary_loss_evaluation.coverage_gaps[2].detail` | "gate_resistance_off 2.5 Ohm between source points 2 and ... | "gate_resistance_off 2.5 Ohm between source points 2 and ... | n/a | no |
| `primary_loss_evaluation.coverage_gaps[3].detail` | "gate_resistance_off 2.5 Ohm between source points 2 and ... | "gate_resistance_off 2.5 Ohm between source points 2 and ... | n/a | no |
| `primary_loss_evaluation.coverage_gaps[4].detail` | "gate_resistance_off 2.5 Ohm between source points 2 and ... | "gate_resistance_off 2.5 Ohm between source points 2 and ... | n/a | no |
| `secondary_loss_evaluation.coverage_gaps[2].detail` | "dc_bus_voltage 392.077 V between source points 0 and 400... | "dc_bus_voltage 392.08 V between source points 0 and 400;... | n/a | no |
| `secondary_loss_evaluation.coverage_gaps[3].detail` | "dc_bus_voltage 392.077 V between source points 0 and 400... | "dc_bus_voltage 392.08 V between source points 0 and 400;... | n/a | no |
| `secondary_loss_evaluation.coverage_gaps[4].detail` | "dc_bus_voltage 392.077 V between source points 0 and 400... | "dc_bus_voltage 392.08 V between source points 0 and 400;... | n/a | no |
| `secondary_loss_evaluation.coverage_gaps[5].detail` | "dc_bus_voltage 392.077 V between source points 0 and 400... | "dc_bus_voltage 392.08 V between source points 0 and 400;... | n/a | no |
| `secondary_loss_evaluation.warnings[1]` | "Waveform v_ds_max 412.269 V exceeds the bus by >5 %" | "Waveform v_ds_max 412.26 V exceeds the bus by >5 %" | n/a | no |
| `secondary_ranked[6].loss_flags[4]` | "Eoff:datasheet_point_linear_scaling_from_470V_40A_to_392... | "Eoff:datasheet_point_linear_scaling_from_470V_40A_to_392... | n/a | no |
| `secondary_ranked[7].loss_flags[4]` | "Eoff:datasheet_point_linear_scaling_from_600V_50A_to_392... | "Eoff:datasheet_point_linear_scaling_from_600V_50A_to_392... | n/a | no |
| `secondary_ranked[8].loss_flags[4]` | "Eoff:datasheet_point_linear_scaling_from_400V_20A_to_392... | "Eoff:datasheet_point_linear_scaling_from_400V_20A_to_392... | n/a | no |

(177 further differing values are in the JSON result.)

## thermal-cooling-design

| output | reference | candidate | rel. diff | within tolerance |
|---|---:|---:|---:|:---:|
| `comparison.primary.method` | "analytical correlations (HeatSinkOptimisation heatsink_m... | "analytical correlations (aipe_thermal.heatsink correlati... | n/a | no |
| `comparison.secondary.method` | "analytical correlations (HeatSinkOptimisation heatsink_m... | "analytical correlations (aipe_thermal.heatsink correlati... | n/a | no |
| `stage_a_summary.method` | "analytical screening: HeatSinkOptimisation heatsink_mode... | "analytical screening: aipe_thermal.heatsink Pareto (seed... | n/a | no |
| `comparison.primary.summary_table[0].total_power_W` | 36.1674 | 36.1782 | 0.000299 | yes |
| `comparison.primary.summary_table[1].total_power_W` | 36.1674 | 36.1782 | 0.000299 | yes |
| `comparison.primary.summary_table[2].total_power_W` | 36.1674 | 36.1782 | 0.000299 | yes |
| `device_powers_W.primary` | 9.04185 | 9.04455 | 0.000299 | yes |
| `stage_a_flagged[1].performance_summary.delta_T_base_K` | 30.0082 | 30.0135 | 0.000177 | yes |
| `best_option_row.total_power_W` | 69.7849 | 69.7972 | 0.000176 | yes |
| `comparison.secondary.summary_table[0].total_power_W` | 69.7849 | 69.7972 | 0.000176 | yes |
| `comparison.secondary.summary_table[1].total_power_W` | 69.7849 | 69.7972 | 0.000176 | yes |
| `comparison.secondary.summary_table[2].total_power_W` | 69.7849 | 69.7972 | 0.000176 | yes |

(113 further differing values are in the JSON result.)
