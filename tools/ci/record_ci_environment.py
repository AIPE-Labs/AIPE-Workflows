"""Write RUN/ci-environment.json: the package builds and the runner image a CI run was made with.

    python tools/ci/record_ci_environment.py RUN

`environment.json` of a run holds the versions the tools report (ngspice 42, Elmer 26.2, ...). Two builds of the same
version can still differ numerically, and the Elmer package is a rolling nightly build, so the reference also records
what the package manager installed and which runner image it ran on. `aipe-workflows compare` lists the differences
between two such records before it lists differences in values. Nothing here is required for a run to be valid.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path


def _output(command: list[str]) -> str | None:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def _dpkg(package: str) -> str | None:
    return _output(["dpkg-query", "-W", "-f=${Version}", package])


def _wheel(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def record() -> dict:
    freecad = None
    exe = os.environ.get("AIPE_FREECADCMD")
    if exe:
        meta = sorted((Path(exe).resolve().parents[1] / "conda-meta").glob("freecad-[0-9]*.json"))
        if meta:
            data = json.loads(meta[-1].read_text(encoding="utf-8"))
            freecad = {"version": data.get("version"), "build": data.get("build"), "channel": data.get("channel")}
    return {
        "schema_version": "0.1.0",
        "recorded_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": {"image_os": os.environ.get("ImageOS"), "image_version": os.environ.get("ImageVersion"),
                   "machine": platform.machine(), "python": platform.python_version()},
        "packages": {"ngspice (apt)": _dpkg("ngspice"), "elmerfem-csc (apt, ElmerCSC PPA)": _dpkg("elmerfem-csc"),
                     "kicad (apt, KiCad PPA)": _dpkg("kicad"),
                     "gmsh (wheel)": _wheel("gmsh"), "numpy (wheel)": _wheel("numpy"), "scipy (wheel)": _wheel("scipy"),
                     "freecad (conda)": freecad},
    }


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not (Path(args[0]) / "run.json").is_file():
        print(__doc__, file=sys.stderr)
        return 2
    data = record()
    (Path(args[0]) / "ci-environment.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
