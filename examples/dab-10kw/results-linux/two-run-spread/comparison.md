# Run comparison

- reference: `run a (this folder)`
- candidate: `run b (same commit, another runner)`
- relative tolerance: 1e-12

Recorded tool and package versions are the same on both sides.

3374 values compared in 15 tasks: 3359 identical, 15 differ, 15 outside tolerance; largest relative difference 0.353.

| task | compared | identical | differ | outside tolerance | max rel. diff | only in reference | only in candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| analytic-sps | 82 | 82 | 0 | 0 | 0 | 0 | 0 |
| cad-heatsink | 69 | 69 | 0 | 0 | 0 | 0 | 0 |
| cad-transformer | 86 | 86 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level1 | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level1-convergence | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level2 | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| control-baseline | 212 | 209 | 3 | 3 | 1.97e-11 | 0 | 0 |
| fem-heatsink | 74 | 74 | 0 | 0 | 0 | 0 | 0 |
| fem-transformer-window | 68 | 68 | 0 | 0 | 0 | 0 | 0 |
| magnetics-transformer-design | 1069 | 1069 | 0 | 0 | 0 | 0 | 0 |
| pcb-primary-devices | 83 | 77 | 6 | 6 | 0.353 | 0 | 0 |
| pcb-secondary-devices | 83 | 77 | 6 | 6 | 0.342 | 0 | 0 |
| requirements | 39 | 39 | 0 | 0 | 0 | 0 | 0 |
| semiconductor-screening | 861 | 861 | 0 | 0 | 0 | 0 | 0 |
| thermal-cooling-design | 303 | 303 | 0 | 0 | 0 | 0 | 0 |

## control-baseline

| output | reference | candidate | rel. diff | tolerance applied | within |
|---|---:|---:|---:|---:|:---:|
| `loop_margins.voltage_loop_no_load.gain_crossover_hz` | 300.725 | 300.725 | 1.97e-11 | 1e-12 | no |
| `loop_margins.voltage_loop_no_load.phase_margin_deg` | 55.3609 | 55.3609 | 6.79e-12 | 1e-12 | no |
| `worst_phase_margin_deg` | 55.3609 | 55.3609 | 6.79e-12 | 1e-12 | no |

## pcb-primary-devices

| output | reference | candidate | rel. diff | tolerance applied | within |
|---|---:|---:|---:|---:|:---:|
| `erc.report` | "verification/erc/20261215T214741Z-erc-ec6168d0/erc.json" | "verification/erc/20261215T214741Z-erc-e866f365/erc.json" | n/a | 1e-12 | no |
| `timestamps.finished_utc` | "2026-12-15T21:49:20.010185+00:00" | "2026-12-15T21:48:50.621608+00:00" | n/a | 1e-12 | no |
| `timestamps.started_utc` | "2026-12-15T21:47:30.529500+00:00" | "2026-12-15T21:47:34.010527+00:00" | n/a | 1e-12 | no |
| `wall_time_s.schematic` | 11.9 | 7.7 | 0.353 | 1e-12 | no |
| `wall_time_s.total` | 109.5 | 76.6 | 0.3 | 1e-12 | no |
| `wall_time_s.floorplan` | 97.6 | 68.9 | 0.294 | 1e-12 | no |

## pcb-secondary-devices

| output | reference | candidate | rel. diff | tolerance applied | within |
|---|---:|---:|---:|---:|:---:|
| `erc.report` | "verification/erc/20261215T214932Z-erc-0289dbbc/erc.json" | "verification/erc/20261215T214858Z-erc-b352eda9/erc.json" | n/a | 1e-12 | no |
| `timestamps.finished_utc` | "2026-12-15T21:51:14.361334+00:00" | "2026-12-15T21:50:10.904172+00:00" | n/a | 1e-12 | no |
| `timestamps.started_utc` | "2026-12-15T21:49:20.831337+00:00" | "2026-12-15T21:48:51.196825+00:00" | n/a | 1e-12 | no |
| `wall_time_s.schematic` | 12 | 7.9 | 0.342 | 1e-12 | no |
| `wall_time_s.total` | 113.5 | 79.7 | 0.298 | 1e-12 | no |
| `wall_time_s.floorplan` | 101.5 | 71.8 | 0.293 | 1e-12 | no |
