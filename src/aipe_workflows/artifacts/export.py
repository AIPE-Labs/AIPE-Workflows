"""Export a run directory as publishable evidence (``aipe-workflows export``).

Copies everything except bulk solver data (waveform datasets, raw solver
output, meshes, CAD bodies) and writes ``OMITTED.json`` naming every file left
out with its size and SHA-256, so that the published copy stays small while
each omitted file remains identifiable. Nothing in the source run is changed.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .store import sha256_file

# The last three are the node, element and boundary tables of an Elmer mesh directory (written by ElmerGrid from the
# Gmsh mesh): megabytes per case, and reproducible from the case files that stay in the export.
# The KiCad files of a generated board (schematic sheets, board, symbol and footprint libraries) are megabytes per board
# and differ in every run: KiCad gives each item a fresh identifier. The summaries and reports about them stay.
BULK_SUFFIXES = (".h5", ".hdf5", ".raw", ".msh", ".vtu", ".step", ".stp", ".fcstd", ".ep", ".result", ".nodes", ".elements", ".boundary",
                 ".kicad_sch", ".kicad_pcb", ".kicad_sym", ".kicad_mod")
BULK_SIZE_BYTES = 5 * 1024 * 1024


def export_run(run_dir: str | Path, dest: str | Path) -> dict:
    run_dir, dest = Path(run_dir), Path(dest)
    if not (run_dir / "run.json").is_file():
        raise FileNotFoundError(f"not a run directory: {run_dir}")
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"destination is not empty: {dest}")
    copied, omitted = 0, []
    for src in sorted(p for p in run_dir.rglob("*") if p.is_file()):
        rel = src.relative_to(run_dir)
        size = src.stat().st_size
        if src.suffix.lower() in BULK_SUFFIXES or size > BULK_SIZE_BYTES:
            omitted.append({"path": rel.as_posix(), "size_bytes": size, "sha256": sha256_file(src)})
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        copied += 1
    dest.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": "0.1.0",
                "note": "Bulk solver data is not part of this export. Each omitted file is identified by its path below the run directory, "
                        "size and SHA-256; `aipe-workflows verify` on this copy therefore reports them as missing artifacts.",
                "omitted": omitted}
    (dest / "OMITTED.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {"source": str(run_dir), "destination": str(dest), "files_copied": copied, "files_omitted": len(omitted),
            "bytes_omitted": sum(o["size_bytes"] for o in omitted)}
