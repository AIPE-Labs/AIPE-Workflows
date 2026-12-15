# Guide for agents

How to start, inspect and judge a workflow run from the command line, without reading the source. Every command
prints JSON on standard output; progress goes to standard error.

## Commands

| Step | Command | What you get |
| --- | --- | --- |
| Is the installation working | `aipe-workflows self-test` | 22 checks of the engine alone (text, one line per check). Exit 0 all hold, 1 otherwise. Needs no specialist, tool or checkout; shows nothing about any DAB result |
| What commands exist | `aipe-workflows describe` | every command, what it needs, what it writes, its exit codes |
| What would run, without any file | `aipe-workflows plan --example dab-10kw --json` | the plan of the packaged DAB specification; writes nothing |
| What tools and releases are present | `aipe-workflows doctor --qualify --checkouts DIR --json` | tools found and qualified, installed AIPE package versions, tag and commit of every checkout in `DIR` |
| What would run | `aipe-workflows plan SPEC --checkouts DIR --json` | task order, capability and Registry entry per task, `blockers` per task. Executes nothing. Exit 0 all runnable, 2 some blocked |
| Run | `aipe-workflows run SPEC --checkouts DIR --run-dir RUN` | `status`, `executed`, `not_executed` (task → reason), `failed` (task → reason), `gates` |
| Run the long tasks too | `aipe-workflows run SPEC ... --with-long [TASK ...]` | the same; tasks marked `long_running` (tens of minutes or more) are started only with this option, all of them or those named. Without it each is in `not_executed` with the reason `long-running task not started`, and its gate is not passed |
| Inspect later | `aipe-workflows status RUN` | the same, plus per-task timestamps, input hashes and envelope paths |
| Check integrity | `aipe-workflows verify RUN --core CORE` | gate statuses, artifacts whose hash no longer matches, Engineering State errors. Exit 1 on any problem |
| Compare two runs | `aipe-workflows compare REFERENCE RUN --out DIR` | first what differs in tool and package versions, then per task: values compared, identical, differing, outside tolerance. `REFERENCE/tolerances.json` gives the tolerance (per quantity where listed, each with its reason); `--rel-tol X` without such a file. Exit 3 if any value is outside its tolerance, 2 if the tolerance file lists a quantity the reference does not have |
| Review package | `aipe-workflows report RUN` | `RUN/report/report.{json,md,html}` |
| Change an input | `aipe-workflows iterate RUN --set converter.phase_shift_deg=20 --reason "..."` | a child run that re-executes only what the change invalidates |

`SPEC` is a specification file such as `examples/dab-10kw/specification.yaml`. `DIR` holds checkouts of the specialist
repositories at their release tags; add `--registry DIR/AIPE-Registry/generated/aipe.json --core DIR/AIPE-Core`.
Setting everything up from an empty directory: `docs/reproducibility.md`.

## Exit codes of `run`

| Code | Run status | Meaning |
| --- | --- | --- |
| 0 | `completed` | every task executed |
| 2 | `completed_with_blocked` or `completed_with_failed_optional` | finished; some tasks were not executed, or an optional task failed |
| 1 | `failed` | a required task failed |

## Reading a run directory

```
RUN/run.json                    task statuses and messages; paths relative to RUN
RUN/plan.json                   the plan the run started from
RUN/environment.json            tools, python packages, aipe_distributions, checkouts (tag, commit, dirty) of the
                                latest invocation; earlier ones in RUN/environment-history/
RUN/tasks/<task>/envelope.json  outputs, tool and model version, verification metrics, artifacts with SHA-256
RUN/tasks/<task>/log.txt        the task's log, including the traceback when an adapter raised
RUN/state/state-NNN.json        Engineering State after each task; the highest number is the final state
RUN/verification.json           gate ledger
```

Inside envelopes and states, a file below the run directory is written as `${RUN_DIR}/tasks/...`.

## Rules for reporting on a run

- A task with status `blocked` was **not executed**. It has no envelope and no result. Report it as not executed and
  give the reason from `not_executed`; never count it as passed, and never fill in a value for it.
- A long-running task that was not started is not executed like any other: no envelope, no result, gate not passed. A
  result it produced earlier in the same run directory is kept only while its inputs and tool versions are unchanged.
- A gate is passed only when `gates.<gate>` is `pass`. `blocked` and `partial` mean tasks of that gate did not run;
  `not_run` for `engineering_review`, `experimental` and `hardware_qualification` is permanent until a person records
  a review or a measurement. No software result sets those three.
- Exit code 2 is the expected result of the DAB workflow with every capability and tool installed: fifteen tasks
  executed, the three routed-board tasks `pcb-*-routed` not started (long-running); gate `cad_pcb` is then `partial`.
  Without Gmsh, Elmer, FreeCAD, KiCad or AIPE-PCB-Agent the `fem-*`, `cad-*` and `pcb-*` tasks are not executed either
  and say so.
- The two `pcb-*-devices` tasks are partial builds: the selected devices are placed and ERC was run. They are not
  boards; report them with the words of their `what_this_is` output. A routed board counts only with outcome
  `generated_clean`; `generated_not_clean` is a failed task, to be reported with its open connections and ERC/DRC
  counts, and with AIPE-PCB-Agent's own statement (`model.validity_range`) of what the result is and is not.
- Every number is a model result (analytical correlation, manufacturer data or executed simulation) with the validity
  range stated in the envelope's `model.validity_range`. None is a measurement.
- `examples/dab-10kw/results` is a record from one Windows machine and is not to be edited or regenerated in place.
  New evidence goes into its own folder, produced with `aipe-workflows export`.

## Changing this repository

- `python -m pytest -q` must pass; the tests need no solver.
- A new adapter lists the distributions it calls in `distributions` (and overrides `dependency_versions` if it reads
  data from a checkout); a test fails otherwise. This is what keeps a checkpoint from being reused after an upgrade.
- `python tools/ci/check_dab_run.py RUN` is the acceptance check CI applies to a DAB run.
- If a change alters numerical outputs on purpose, have CI produce `examples/dab-10kw/results-linux` again: add a line
  to `tools/ci/reference-request.txt` on a branch named `reference/<topic>` and push; `reference.yml` commits the new
  reference and the two-run comparison to that branch. State in the pull request which values moved and why, and keep
  the Windows record as it is. Do not edit the reference by hand, and do not add a tolerance without an observed spread.
- The release tags CI runs against are in `tools/ci/release-tags.json` and `.github/workflows/validate.yml`; change
  both together.
