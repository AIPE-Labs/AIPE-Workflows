# Provenance of this folder

**Recorded evidence. Not regenerated.** Edited once, on 2026-12-12: the account directory of absolute Windows
paths was replaced by `user` in 61 places and 12 recorded hash strings were recomputed to match; no number changed
(`CHANGELOG.md`, "History rewrite of 2026-12-12").

| | |
| --- | --- |
| Produced | 2026-10-21, on the project owner's Windows 11 workstation (`DESKTOP-BISO8AK`), Python 3.10.11 |
| Engine | AIPE-Workflows 0.1.0 (before any tagged release) |
| Tools | ngspice 47, Gmsh 4.15.2, Elmer 9.0, FreeCAD 1.1.4, KiCad 10.0.6 |
| Specialist packages | `pea` / `aipe_electrical` 0.1.0, `aipe_simulation` 0.2.0, `aipe_magnetics` 0.2.0, `aipe_devices` 3.1.0, thermal model 1.0.0 — development checkouts from the personal account, none at a tagged release |
| Tasks with a result | all 14, including the FEM (Gmsh/Elmer), CAD (FreeCAD) and PCB (KiCad ERC/DRC) tasks |

What to keep in mind when reading it:

- The files contain absolute paths of that machine (`D:/Cursor Workspace/...`). They are part of the record and are
  left as written, apart from the account directory named above. `aipe-workflows` 0.2.0 and later can still read such run records (paths are
  looked up relative to the run directory), and writes new records without machine paths.
- Thirteen of the fourteen tasks are re-executed on a clean Linux runner in continuous integration against tagged
  releases. The nine up to heat-sink screening are in [`../results-linux`](../results-linux), with a value-by-value
  comparison in [`../comparison-windows-vs-linux`](../comparison-windows-vs-linux); the FEM and CAD tasks are checked
  against this folder in every CI run (summary of all of it: [`docs/reproducibility.md`](../../../docs/reproducibility.md)).
- The PCB result in this folder (`pcb-erc-drc`) exists **only here**, and so does the iteration example
  `iteration-reconcile-it03`. Nobody has reproduced them on another machine. Treat them as one recorded execution,
  not as a verified result.
- `acceptance-2026-10-21/` is the log of a clean-checkout run on the same machine on the same day; its
  `sources-used.json` names the repository commits that were used.
