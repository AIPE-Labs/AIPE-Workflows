"""Validate aipe.yaml with the AIPE-Registry validator and fail on every diagnostic that is not listed and explained.

    python tools/ci/check_manifest.py REGISTRY_CHECKOUT [--manifest aipe.yaml]

Two validations: the manifest alone, and together with the manifests of its dependencies taken from the Registry's
snapshots (sources/snapshots/<id>.yaml) at the checked-out Registry tag. The diagnostics that may occur, with the
reason each is left standing, are in tools/ci/manifest-diagnostics.json. Exit 1 when a diagnostic is not listed
there, when a listed one no longer occurs (the list must not outlive its reasons), or when the validator itself
fails for another reason.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def _validate(registry: Path, manifests: list[Path]) -> list[dict]:
    done = subprocess.run([sys.executable, str(registry / "scripts" / "validate.py"), *map(str, manifests)],
                          capture_output=True, text=True, check=False)
    try:
        return json.loads(done.stdout)["diagnostics"]
    except (ValueError, KeyError):
        raise SystemExit(f"the validator gave no result (exit {done.returncode}):\n{done.stdout}\n{done.stderr}")


def unexplained(diagnostics: list[dict], allowed: list[dict], own_id: str) -> list[str]:
    """Problems: diagnostics without a listed reason, and listed reasons without a diagnostic."""
    problems, used = [], set()
    for diagnostic in diagnostics:
        scope = diagnostic["id"] if diagnostic["id"] == own_id else "*dependencies*"
        for index, entry in enumerate(allowed):
            if entry["id"] == scope and entry["code"] == diagnostic["code"] and (
                    "messages" not in entry or diagnostic["message"] in entry["messages"]):
                used.add((index, diagnostic["message"]))
                break
        else:
            problems.append(f"not listed: {diagnostic['severity']} {diagnostic['code']} {diagnostic['id']}: {diagnostic['message']}")
    for index, entry in enumerate(allowed):
        seen = {message for i, message in used if i == index}
        for message in entry.get("messages", []):
            if message not in seen:
                problems.append(f"listed but no longer reported: {entry['code']} {entry['id']}: {message}")
        if "count" in entry and len(seen) != entry["count"]:
            problems.append(f"listed {entry['count']} times but reported {len(seen)} times: {entry['code']} {entry['id']}")
        if "messages" not in entry and "count" not in entry and not seen:
            problems.append(f"listed but no longer reported: {entry['code']} {entry['id']}")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("registry", type=Path, help="checkout of AIPE-Registry at the tag whose validator is used")
    parser.add_argument("--manifest", type=Path, default=HERE.parents[1] / "aipe.yaml")
    args = parser.parse_args(argv)
    allowed = json.loads((HERE / "manifest-diagnostics.json").read_text(encoding="utf-8"))
    manifest = yaml.safe_load(args.manifest.read_text(encoding="utf-8"))
    # The Registry's own manifest is taken from the checkout itself: at v0.3.5 its snapshot of itself is older than
    # the manifest of that tag (compatibility.core 0.1.x in the snapshot, 0.2.x in the manifest).
    snapshots = [args.registry / "aipe.yaml" if d["id"] == "aipe.registry" else args.registry / "sources" / "snapshots" / f"{d['id']}.yaml"
                 for d in manifest["dependencies"]]
    failed = False
    for title, manifests, key in (("alone", [args.manifest], "alone"),
                                  (f"with the snapshots of its {len(snapshots)} dependencies", [args.manifest, *snapshots], "with_dependency_snapshots")):
        diagnostics = _validate(args.registry, manifests)
        problems = unexplained(diagnostics, allowed[key], manifest["id"])
        own = [d for d in diagnostics if d["id"] == manifest["id"]]
        print(f"{manifest['id']} {title}: {len(diagnostics)} diagnostics, {len(own)} about this manifest, {len(problems)} unexplained")
        for diagnostic in own:
            print(f"  {diagnostic['severity']} {diagnostic['code']}: {diagnostic['message']}")
        for problem in problems:
            print(f"  FAIL {problem}")
        failed = failed or bool(problems)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
