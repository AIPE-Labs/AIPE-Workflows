# Provenance of this folder

**Recorded evidence. Not regenerated, not edited.**

| | |
| --- | --- |
| Produced | 2026-10-21, on the project owner's Windows 11 workstation (`DESKTOP-BISO8AK`), Python 3.10.11 |
| Engine | AIPE-Workflows 0.1.0 (before any tagged release) |
| Tools | ngspice 47, Gmsh 4.15.2, Elmer 9.0, FreeCAD 1.1.4, KiCad 10.0.6 |
| Specialist packages | `pea` / `aipe_electrical` 0.1.0, `aipe_simulation` 0.2.0, `aipe_magnetics` 0.2.0, `aipe_devices` 3.1.0, thermal model 1.0.0 — development checkouts from the personal account, none at a tagged release |
| Tasks with a result | all 14, including the FEM (Gmsh/Elmer), CAD (FreeCAD) and PCB (KiCad ERC/DRC) tasks |

What to keep in mind when reading it:

- The files contain absolute paths of that machine (`D:/Cursor Workspace/...`, 185 occurrences). They are part of
  the record and are left as written. `aipe-workflows` 0.2.0 and later can still read such run records (paths are
  looked up relative to the run directory), and writes new records without machine paths.
- It has been reproduced only in part. Nine of the fourteen tasks are re-executed on a clean Linux runner in
  continuous integration against tagged releases; that run is in [`../results-linux`](../results-linux) and the
  value-by-value comparison in [`../comparison-windows-vs-linux`](../comparison-windows-vs-linux)
  (summary: [`docs/reproducibility.md`](../../../docs/reproducibility.md)).
- The five FEM, CAD and PCB results in this folder (`fem-*`, `cad-*`, `pcb-erc-drc`, and the iteration example
  `iteration-reconcile-it03` that depends on the FEM result) exist **only here**. Nobody has reproduced them on
  another machine. Treat them as one recorded execution, not as a verified result.
- `acceptance-2026-10-21/` is the log of a clean-checkout run on the same machine on the same day; its
  `sources-used.json` names the repository commits that were used.
