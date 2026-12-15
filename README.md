# AIPE — Workflows

AIPE-Workflows is the system-level engineering workflow engine of the AIPE ecosystem. It runs a task graph in which
every computation is done by a specialist AIPE repository behind a thin adapter (electrical, thermal and magnetics
design, circuit and field simulation, device and magnetics data, CAD and PCB), and it
records each result with provenance in the AIPE-Core Engineering State. It owns how the work is sequenced, checked
and recorded, not what a specialist computes. The benchmark is a simulation-driven 10 kW dual active bridge
(800 V → 400 V, 100 kHz, single phase shift).

## What runs today

| | Tasks | Evidence |
| --- | --- | --- |
| Reproducible: clean Linux runner, every capability at a tagged release | 15 of 18: requirements, analytical SPS, ngspice Level 1 and Level 2 with a time-step check, control baseline, transformer design, device screening and losses, cooling comparison and heat-sink screening, window and heat-sink FEM (Gmsh + Elmer), transformer and heat-sink CAD (FreeCAD), and two partial PCB builds for the selected devices (AIPE-PCB-Agent with KiCad: devices placed, ERC run; not a board) | CI on every push; [how to repeat it and how it compares with the Windows record](docs/reproducibility.md) |
| Long-running, not part of a normal run | 3 of 18: one routed board each (primary, secondary, control; 40 to 100 minutes per board), started only with `run --with-long` | a weekly CI workflow builds them and prints each outcome; **no board is clean yet** (open connections), so each task fails and the `cad_pcb` gate is not passed |

Where a package or tool is missing the engine records the task as `blocked` — not executed, with the reason — and its
verification gate does not pass. The PCB boards follow this run only in their bridge MOSFETs (the selected device per
side, checked against the board's bus voltage); track widths, gate drive, spacing classes, heat sink and magnetics on
the boards come from AIPE-PCB-Agent's own requirement files, and every board result says so. A partial build is not a
board, and a routed board counts only when it is generated without open connections and without any ERC or DRC
finding, which none is today. No measurement or hardware qualification exists; the engine never asserts
those gates.

## Features

- Versioned `workflow.yaml` task graphs with bindings between tasks, dependency ordering and JSON-Schema validation
- Checkpointed execution: a task is reused when its input hash is unchanged and re-executed, with everything
  downstream, when it is not. The hash covers inputs, parameters and the installed versions of the packages and tools
  the task uses; artifacts are hashed; every task returns one execution envelope
- Engineering State proposals validated with AIPE-Core's own validator; every state version is kept
- Honest outcomes: `executed`, `not_executed` (with reasons) and `failed` are reported separately, and a gate passes
  only if every task of that gate executed
- Portable run records: no machine paths; the release tag, commit and installed version of every capability used
- `compare`: every output value of two runs side by side, for regression and cross-platform checks
- Local tool detection and numerical qualification (ngspice, KiCad, FreeCAD, Gmsh, Elmer)
- Feedback loops (`iterate`, `reconcile`) and JSON, Markdown and HTML review packages

## Quick start

The engine alone, from its release tag (no specialist package, no solver, no checkout needed for these three):

```sh
python -m pip install "aipe-workflows[simulation,plot] @ git+https://github.com/AIPE-Labs/AIPE-Workflows@v0.5.0"
aipe-workflows self-test                       # is the installation working? says what a pass does not show
aipe-workflows describe                        # every command, what it needs and its exit codes, as JSON
aipe-workflows plan --example dab-10kw --json  # which DAB tasks could run on this machine, and why the others cannot
```

Running the DAB workflow needs the specialist packages at their release tags ([docs/usage.md](docs/usage.md)):

```sh
aipe-workflows plan   examples/dab-10kw/specification.yaml --checkouts ../releases   # what would run, what is blocked and why
aipe-workflows run    examples/dab-10kw/specification.yaml --checkouts ../releases --run-dir runs/dab
aipe-workflows status runs/dab        # executed / not_executed / failed, as JSON
aipe-workflows verify runs/dab && aipe-workflows report runs/dab
aipe-workflows compare examples/dab-10kw/results-linux runs/dab
```

Installation of the engine and the tagged capabilities: [docs/usage.md](docs/usage.md). The complete, tested command
sequence from an empty directory: [docs/reproducibility.md](docs/reproducibility.md). Agents: start with
[AGENTS.md](AGENTS.md).

## Project information

- Version: 0.5.0 ([changelog](CHANGELOG.md))
- Status: prototype. Software, analytical, circuit-simulation and field-simulation gates and the CAD tasks are
  reproduced in CI; PCB boards are generated for the run's devices but none is clean yet; no measurement or hardware qualification
- Developer: Fulong Li
- Organisation: Spirit Connect / AIPE Labs
- License: MIT ([LICENSE](LICENSE))

## Documentation

- [Usage](docs/usage.md) · [Reproducibility and the Windows/Linux comparison](docs/reproducibility.md) · [Agent guide](AGENTS.md)
- [Architecture](docs/architecture.md) · [Execution envelope](docs/execution-envelope.md)
- [DAB workflow definition](src/aipe_workflows/definitions/converter_dab/README.md) · [10 kW DAB example](examples/dab-10kw/README.md)
- [Review of the engine against the AIPE goals, November 2026](docs/review-2026-11.md)
- Historical records of 2026-10-21: [capability matrix](docs/capability-matrix.md) · [status report](docs/status-report-2026-10-21.md) · [stabilisation report](docs/integration-stabilisation-v0.1.md)
