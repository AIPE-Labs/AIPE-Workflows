# Run comparison

- reference: `run a (this folder)`
- candidate: `run b (same commit, another runner)`
- relative tolerance: 1e-12

Recorded tool and package versions are the same on both sides.

3370 values compared in 15 tasks: 3358 identical, 12 differ, 12 outside tolerance; largest relative difference 0.0526.

| task | compared | identical | differ | outside tolerance | max rel. diff | only in reference | only in candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| analytic-sps | 82 | 82 | 0 | 0 | 0 | 0 | 0 |
| cad-heatsink | 69 | 69 | 0 | 0 | 0 | 0 | 0 |
| cad-transformer | 86 | 86 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level1 | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level1-convergence | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| circuit-sim-level2 | 115 | 115 | 0 | 0 | 0 | 0 | 0 |
| control-baseline | 212 | 212 | 0 | 0 | 0 | 0 | 0 |
| fem-heatsink | 74 | 74 | 0 | 0 | 0 | 0 | 0 |
| fem-transformer-window | 68 | 68 | 0 | 0 | 0 | 0 | 0 |
| magnetics-transformer-design | 1069 | 1069 | 0 | 0 | 0 | 0 | 0 |
| pcb-primary-devices | 81 | 75 | 6 | 6 | 0.0526 | 0 | 0 |
| pcb-secondary-devices | 81 | 75 | 6 | 6 | 0.022 | 0 | 0 |
| requirements | 39 | 39 | 0 | 0 | 0 | 0 | 0 |
| semiconductor-screening | 861 | 861 | 0 | 0 | 0 | 0 | 0 |
| thermal-cooling-design | 303 | 303 | 0 | 0 | 0 | 0 | 0 |

## pcb-primary-devices

| output | reference | candidate | rel. diff | tolerance applied | within |
|---|---:|---:|---:|---:|:---:|
| `erc.report` | "verification/erc/20261215T161913Z-erc-bee3e688/erc.json" | "verification/erc/20261215T161848Z-erc-ea8ac9da/erc.json" | n/a | 1e-12 | no |
| `timestamps.finished_utc` | "2026-12-15T16:20:34.712011+00:00" | "2026-12-15T16:20:08.536996+00:00" | n/a | 1e-12 | no |
| `timestamps.started_utc` | "2026-12-15T16:19:04.683665+00:00" | "2026-12-15T16:18:39.510697+00:00" | n/a | 1e-12 | no |
| `wall_time_s.schematic` | 9.5 | 9 | 0.0526 | 1e-12 | no |
| `wall_time_s.total` | 90.1 | 89 | 0.0122 | 1e-12 | no |
| `wall_time_s.floorplan` | 80.6 | 80 | 0.00744 | 1e-12 | no |

## pcb-secondary-devices

| output | reference | candidate | rel. diff | tolerance applied | within |
|---|---:|---:|---:|---:|:---:|
| `erc.report` | "verification/erc/20261215T162044Z-erc-8a59e6a6/erc.json" | "verification/erc/20261215T162017Z-erc-6aa31139/erc.json" | n/a | 1e-12 | no |
| `timestamps.finished_utc` | "2026-12-15T16:22:09.490973+00:00" | "2026-12-15T16:21:41.599363+00:00" | n/a | 1e-12 | no |
| `timestamps.started_utc` | "2026-12-15T16:20:35.471376+00:00" | "2026-12-15T16:20:09.139966+00:00" | n/a | 1e-12 | no |
| `wall_time_s.schematic` | 9.1 | 8.9 | 0.022 | 1e-12 | no |
| `wall_time_s.total` | 94.1 | 92.4 | 0.0181 | 1e-12 | no |
| `wall_time_s.floorplan` | 85 | 83.5 | 0.0176 | 1e-12 | no |
