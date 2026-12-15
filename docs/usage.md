# Usage

## Start here: the engine alone

One line installs the engine from its release tag; nothing else is needed for the three commands below.

```sh
python -m pip install "aipe-workflows[simulation,plot] @ git+https://github.com/AIPE-Labs/AIPE-Workflows@v0.5.0"
aipe-workflows self-test                      # 22 checks of the engine on a built-in three-task graph; exit 0 when all hold
aipe-workflows describe                       # every command, what it needs, what it writes, its exit codes (JSON)
aipe-workflows plan --example dab-10kw --json # which of the 18 DAB tasks could run here, and why the others cannot
```

All three run from any directory, write nothing there and need no network. The self-test says at its end what it does
not show: it calls no specialist package and no circuit, field, CAD or PCB tool, and nothing about any DAB result
follows from it. `plan --example` exits 2 as long as a task is blocked; with only the engine installed that is every
task but `requirements`. Running the workflow needs what the next section installs.

## Install the specialists

Python 3.10 or newer. The engine contains no specialist solver or database; every engineering computation
is performed by another AIPE repository behind a thin adapter. Clone the tagged releases into one folder (here
`../releases`) and install them; `docs/reproducibility.md` has the complete command sequence that CI uses.

```sh
python -m pip install "../releases/AIPE-Electrical-Design[sim]" # v0.6.0  aipe_electrical: SPS analysis, ngspice runner, DAB circuit generator, waveform analysis, control baseline
python -m pip install ../releases/AIPE-Thermal-Design           # v0.3.2  aipe_thermal: cooling comparison, heat-sink screening
python -m pip install ../releases/AIPE-Magnetics-Database       # v0.5.0  aipe_magnetics_database: catalogue data
python -m pip install ../releases/AIPE-Magnetics-Design         # v0.8.0  aipe_magnetics_design: waveform-informed transformer design
python -m pip install ../releases/AIPE-Semiconductor-Database   # v3.4.1  aipe_devices; its data are read from this checkout, keep it
python -m pip install -e ".[simulation,plot]"                   # this engine
export AIPE_SEMICONDUCTOR_DB_DIR=../releases/AIPE-Semiconductor-Database
aipe-workflows doctor --qualify --checkouts ../releases         # detect and qualify the tools; record the release tags
```

The FEM and CAD stages need two more releases and three tools:

```sh
python -m pip install "../releases/AIPE-Field-Simulation[mesh,plots]"   # v0.3.0  aipe_fieldsim; brings the Gmsh wheel
python -m pip install ../releases/AIPE-CAD-Agent                        # v0.3.0  aipe_cad
# Elmer FEM: ElmerSolver and ElmerGrid on PATH (Ubuntu 24.04: the ElmerCSC PPA, package elmerfem-csc), or AIPE_ELMERSOLVER
# FreeCAD:   freecadcmd on PATH (conda-forge: freecad=1.1.3), or AIPE_FREECADCMD=/path/to/freecadcmd
```

AIPE-Core v0.2.3 (schemas and validator) and AIPE-Registry v0.3.5 (capability index) are read from their checkouts
(`--core`, `--registry`, or the environment variables `AIPE_CORE_DIR` and `AIPE_REGISTRY_DIR`); they are not
installed.

The PCB tasks need KiCad 10 and AIPE-PCB-Agent v0.4.0 or newer **in an environment of its own** (its wheel installs a
top-level package named `automation`); the engine calls only its `aipe-pcb` script, found on `PATH` or named in
`AIPE_PCB_CLI`:

```sh
python -m venv ../pcb-agent && ../pcb-agent/bin/pip install "aipe-pcb-agent @ git+https://github.com/AIPE-Labs/AIPE-PCB-Agent@v0.4.0"
export AIPE_PCB_CLI="$PWD/../pcb-agent/bin/aipe-pcb"
$AIPE_PCB_CLI doctor --require-kicad      # exit 3 and the missing parts when boards cannot be generated here
```

The workflow definitions ship with the package (`aipe_workflows/definitions/`) and are found by the `workflow` id in
the specification; `--workflow path/to/workflow.yaml` selects another one.

The doctor searches `PATH`, the per-tool environment variables (`AIPE_NGSPICE`, `AIPE_KICAD_CLI`, `AIPE_FREECADCMD`,
`AIPE_ELMERSOLVER`), the portable-tools directory named by `AIPE_TOOLS_DIR` (any directory holding the tool folders, e.g.
`D:\EngineeringTools` with `Spice64\` and `ElmerFEM-nogui-nompi-Windows-AMD64\`), a workspace `tools/` folder with the
same layout, and the usual per-user Windows locations; missing tools are reported with their official download channel
and licence, and nothing is installed automatically. Stages whose tool or package is missing are reported as blocked,
never faked. The CAD stage calls `aipe-cad`, which honours `AIPE_FREECADCMD` itself; the circuit and FEM stages receive
the ngspice and Elmer paths from the doctor's manifest.

## Run the DAB benchmark

```sh
R="--registry ../releases/AIPE-Registry/generated/aipe.json --checkouts ../releases --core ../releases/AIPE-Core"
aipe-workflows capabilities --registry ../releases/AIPE-Registry/generated/aipe.json --checkouts ../releases
aipe-workflows plan examples/dab-10kw/specification.yaml $R       # what would run, what is blocked and why; executes nothing
aipe-workflows run  examples/dab-10kw/specification.yaml $R --run-dir runs/dab
aipe-workflows status runs/dab                                    # executed / not_executed (with reasons) / failed
aipe-workflows verify runs/dab --core ../releases/AIPE-Core       # gates, artifact hashes, Engineering State against Core
aipe-workflows report runs/dab
aipe-workflows compare examples/dab-10kw/results-linux runs/dab   # every output value against the committed reference
aipe-workflows export runs/dab published/dab                      # copy without bulk solver data, for publication
```

Exit codes of `run`: 0 every task executed; 2 the run finished but some tasks were not executed (`blocked`) or an
optional task failed; 1 a required task failed. A blocked task has no result: `status` lists it under `not_executed`
with the reason, its gate shows `blocked` (or `partial` when other tasks of the gate ran), and nothing downstream of
it runs. With the released capabilities and their tools installed the DAB workflow ends with exit code 2:
fifteen tasks executed (thirteen up to CAD geometry and two partial PCB builds), the three routed-board tasks not
started because they are long-running. `run ... --with-long` starts them too (40 to 100 minutes per board); a routed
board that is not clean fails its task, so the run still ends with exit code 2 and the `cad_pcb` gate reads `fail`.
Without Gmsh, Elmer, FreeCAD, KiCad or AIPE-PCB-Agent the corresponding tasks are reported as not executed.

`run` creates `runs/<run-id>/` with the specification, environment manifest, plan, one execution envelope per task,
hashed artifacts (netlists, solver logs, HDF5 waveform datasets, FEM case files, CAD metadata, figures), every
Engineering State version and a verification ledger. Running again reuses completed checkpoints whose inputs are
unchanged and re-executes everything downstream of a changed input; stale results are never reused. A task's input
hash covers its resolved inputs and parameters, the adapter version, the installed version of the engine and of every
specialist package the adapter uses, the commit of a data checkout it reads, and the version of every external tool
it names — so upgrading a package or a solver re-executes the tasks that depend on it (`status` shows the versions
each task was computed with under `dependency_versions`). The environment is inspected again on every invocation;
earlier manifests are kept in `environment-history/`. All paths the engine records are relative to the run directory, so a run can be moved, archived or published
and still be read, verified and resumed. The environment manifest records the installed version of every AIPE
package and, for each checkout given with `--checkouts`, its release tag, commit and whether it was modified. `report` writes JSON, Markdown and an AIPE-Doc styled HTML review package.

## Feedback loops

```sh
aipe-workflows reconcile <run-id>                                  # compare the circuit model with magnetics/FEM results (exit 3 if inconsistent)
aipe-workflows reconcile <run-id> --apply --checkouts ..           # derive the child run that re-simulates with the updated parameters
aipe-workflows iterate <run-id> --set converter.turns_ratio_np_ns=2.1 converter.phase_shift_deg=null \
    --reason "magnetics proposes 21:10 turns"                      # any specification change as a recorded iteration
```

`reconcile` labels every quantity with its source task and evidence id (transformer leakage, external inductor,
magnetising inductance, turns ratio) and writes `reconciliation.json`; `iterate` derives a child run with changed
inputs, re-executes only what the change invalidates, compares the key observables with the parent and records an
accept/reject decision with reasons in `iterations.json`.

## Clean-checkout acceptance

```powershell
powershell -ExecutionPolicy Bypass -File tools\acceptance\run_acceptance.ps1 -Workspace D:\aipe-acceptance -ToolsDir D:\EngineeringTools
```

`tools/acceptance/run_acceptance.ps1` (Windows PowerShell 5.1) clones the official repositories named in
`tools/acceptance/sources.json` into an empty workspace, creates a fresh virtual environment, installs every package with
its README's own command, runs `doctor --qualify`, the Core and Registry contract tests and then `plan`, `run`, `verify`,
`report` and `status`; every command and exit code is logged. The workflow run may end with exit 2
(`completed_with_failed_optional`, e.g. while the PCB boards still have open connections) - that status is recorded and
judged in the report, never hidden; any other failure stops the harness. The executed result of 2026-10-21 is under
`examples/dab-10kw/results/acceptance-2026-10-21/`. The source list was updated to the AIPE-Labs addresses and release
tags on 2026-11-28; the harness has not been executed on Windows since the recorded result. On Linux the equivalent,
for the fifteen tasks of a normal run, is the CI job (`docs/reproducibility.md`).

## Stages of the DAB workflow

| Stage | Specialist | Gate |
| --- | --- | --- |
| Requirements → Engineering State | AIPE-Core validator | software |
| Analytical SPS design | AIPE-Electrical-Design | analytical |
| Level 1 ideal and Level 2 behavioural ngspice simulation, time-step convergence | AIPE-Electrical-Design | circuit_simulation |
| SPS digital control baseline, plant law vs ngspice | AIPE-Electrical-Design | analytical |
| Waveform-informed transformer design | AIPE-Magnetics-Design (catalogue data: AIPE-Magnetics-Database) | analytical |
| Device screening and losses on the executed waveforms | AIPE-Semiconductor-Database | analytical |
| Cooling comparison and Stage A heat-sink screening | AIPE-Thermal-Design | analytical |
| Window magnetostatics and heat-sink conduction FEM | AIPE-Field-Simulation (Gmsh + Elmer) | field_simulation |
| Transformer and heat-sink geometry with checks | AIPE-CAD-Agent (FreeCAD) | cad_pcb |
| Partial PCB builds for the selected devices (placement, ERC); routed boards with ERC, DRC, parity and exports (long-running) | AIPE-PCB-Agent (KiCad 10), through `aipe-pcb` | cad_pcb |

Engineering review, laboratory measurement and hardware qualification are separate gates that no software result
ever sets. See `docs/architecture.md`, `docs/execution-envelope.md`, `src/aipe_workflows/definitions/converter_dab/README.md` and
`examples/dab-10kw/README.md` for the executed results and their reproduction.
