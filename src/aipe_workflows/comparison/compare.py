"""Compare the task outputs of two runs, value by value.

Each side is either a run directory (``tasks/<task-id>/envelope.json``) or a
flat evidence directory (``<task-id>/envelope.json``), which is how recorded
reference results are kept under ``examples/``. Every envelope's ``outputs``
mapping is flattened to dotted paths and the leaves are compared:

* numbers: relative difference ``|a - b| / max(|a|, |b|)`` (absolute difference
  when both are below ``abs_floor``);
* strings, booleans, null: equality;
* a path present on one side only is reported as ``only_in_reference`` or
  ``only_in_candidate``.

Leaves that describe *where or when* a run happened rather than *what it
computed* (paths, hashes of files that embed paths or timestamps, run ids,
timestamps) are listed separately as ``provenance`` differences and never
counted as numerical disagreement. Nothing is edited on either side.

Tolerances. One relative tolerance applies to every number unless a tolerance
file lists a quantity (``tolerances.json`` next to the reference is read by
default). An entry names a task, a dotted output path (``fnmatch`` pattern)
and either ``rel_tol`` or ``"not_compared": true``, with the reason and the
spread that was observed. An entry that matches no output of its task in the
reference is an error: stale entries must not accumulate.

Environment. Before any value, the result lists how the tool versions (and,
where both sides carry ``ci-environment.json``, the package builds and runner
image) differ between the two runs: a difference in mesh-dependent values
after a solver or image update is expected to show there first.
"""

from __future__ import annotations

import fnmatch
import json
import math
import re
from pathlib import Path
from typing import Any, Optional

# Leaf names (last dotted component) that carry location, identity or time rather than a computed result.
PROVENANCE_KEY = re.compile(
    r"(^|_)(path|paths|dir|file|files|sha256|hash|id|ids|run|created_at|updated_at|started_at|finished_at|timestamp|generated_at|"
    r"elapsed_s|runtime_s|wall_time_s|duration_s|version|command|commands|cwd|executable|hostname|log|figures|dataset|source|sources)$")


_PATH_VALUE = re.compile(r"^(\$\{RUN_DIR\}|file://|[A-Za-z]:[\\/]|/|\\\\)")


def _is_provenance(path: str, a: Any, b: Any) -> bool:
    """True for a leaf that says where or when the run happened: by its key, or because its value is a file location."""
    leaf = re.sub(r"\[\d+\]", "", path.split(".")[-1])
    if PROVENANCE_KEY.search(leaf):
        return True
    return any(isinstance(v, str) and _PATH_VALUE.match(v) for v in (a, b))


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            out.update(flatten(item, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            out.update(flatten(item, f"{prefix}[{index}]"))
    else:
        out[prefix] = value
    return out


def find_envelopes(root: str | Path) -> dict[str, Path]:
    """Map task id to envelope path for a run directory or a flat evidence directory."""
    root = Path(root)
    base = root / "tasks" if (root / "tasks").is_dir() else root
    return {p.parent.name: p for p in sorted(base.glob("*/envelope.json"))}


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


class ToleranceError(ValueError):
    """The tolerance file is malformed or lists a quantity that the reference does not have."""


def load_tolerances(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = data.get("quantities", [])
    for index, entry in enumerate(entries):
        missing = [k for k in ("task", "path", "reason") if not entry.get(k)]
        if missing:
            raise ToleranceError(f"{path}: entry {index} lacks {', '.join(missing)}")
        if bool(entry.get("not_compared")) == ("rel_tol" in entry):
            raise ToleranceError(f"{path}: entry {index} ({entry['task']} {entry['path']}) needs exactly one of rel_tol and not_compared")
    return {"path": str(path), "default_rel_tol": data.get("default_rel_tol"), "quantities": entries}


def _entry_for(entries: list[dict], path: str) -> Optional[dict]:
    """The first listed entry whose pattern matches; the order of the file decides between overlapping patterns."""
    for entry in entries:
        if fnmatch.fnmatchcase(path, entry["path"]):
            return entry
    return None


def compare_outputs(reference: dict, candidate: dict, rel_tol: float, abs_floor: float, entries: Optional[list[dict]] = None) -> dict:
    ref, cand = flatten(reference), flatten(candidate)
    entries = entries or []
    rows, provenance, only_ref, only_cand, not_compared = [], [], [], [], []
    compared = identical = 0
    for path in sorted(set(ref) | set(cand)):
        if path not in cand:
            only_ref.append(path)
            continue
        if path not in ref:
            only_cand.append(path)
            continue
        a, b = ref[path], cand[path]
        if _is_provenance(path, a, b):
            if a != b:
                provenance.append(path)
            continue
        entry = _entry_for(entries, path)
        if entry is not None and entry.get("not_compared"):
            not_compared.append({"path": path, "reference": a, "candidate": b, "pattern": entry["path"], "reason": entry["reason"]})
            continue
        tol = float(entry["rel_tol"]) if entry is not None else rel_tol
        applied = {"rel_tol": tol, "tolerance_pattern": entry["path"] if entry is not None else None}
        compared += 1
        na, nb = _number(a), _number(b)
        if na is not None and nb is not None:
            if na == nb or (math.isnan(na) and math.isnan(nb)):
                identical += 1
                continue
            scale = max(abs(na), abs(nb))
            diff = abs(na - nb)
            rel = diff / scale if scale > abs_floor else 0.0
            if scale <= abs_floor or rel <= 1e-12:
                identical += 1
                continue
            rows.append({"path": path, "reference": na, "candidate": nb, "abs_diff": diff, "rel_diff": rel, "within_tolerance": rel <= tol, **applied})
        elif a == b:
            identical += 1
        else:
            rows.append({"path": path, "reference": a, "candidate": b, "abs_diff": None, "rel_diff": None, "within_tolerance": False, **applied})
    rows.sort(key=lambda r: (-(r["rel_diff"] if r["rel_diff"] is not None else math.inf), r["path"]))
    return {"compared": compared, "identical": identical, "differing": len(rows),
            "outside_tolerance": sum(1 for r in rows if not r["within_tolerance"]),
            "max_rel_diff": max((r["rel_diff"] for r in rows if r["rel_diff"] is not None), default=0.0),
            "differences": rows, "not_compared": not_compared, "provenance_differences": provenance, "only_in_reference": only_ref,
            "only_in_candidate": only_cand}


def _tool_versions(root: str | Path) -> dict[str, Any]:
    """Versions that decide numerical results, as the run recorded them (environment.json, ci-environment.json)."""
    out: dict[str, Any] = {}
    root = Path(root)
    try:
        environment = json.loads((root / "environment.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        environment = {}
    for name, tool in sorted((environment.get("tools") or {}).items()):
        if tool.get("found") and name in ("ngspice", "gmsh", "elmer", "freecad", "kicad-cli", "python"):
            out[f"tool {name}"] = tool.get("version")
    for name, version in sorted((environment.get("aipe_distributions") or {}).items()):
        out[f"distribution {name}"] = version
    try:
        ci = json.loads((root / "ci-environment.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ci = None
    if ci is not None:
        for name, value in sorted(flatten({k: v for k, v in ci.items() if k != "recorded_at"}).items()):
            out[f"ci {name}"] = value
    return out


def environment_differences(reference: str | Path, candidate: str | Path) -> list[dict]:
    """What differs between the recorded environments of two runs; a key that only one side recorded is left out
    when it comes from ci-environment.json (a run made outside CI has none)."""
    ref, cand = _tool_versions(reference), _tool_versions(candidate)
    if not ref or not cand:
        return [{"item": "environment record (environment.json)", "reference": "present" if ref else "absent",
                 "candidate": "present" if cand else "absent"}] if (ref or cand) else []
    rows = []
    for key in sorted(set(ref) | set(cand)):
        if key.startswith("ci ") and (key not in ref or key not in cand):
            continue
        if ref.get(key) != cand.get(key):
            rows.append({"item": key, "reference": ref.get(key), "candidate": cand.get(key)})
    return rows


def compare_runs(reference: str | Path, candidate: str | Path, rel_tol: Optional[float] = None, abs_floor: float = 1e-12,
                 tolerances: Optional[str | Path] = None) -> dict:
    """``rel_tol`` None means: the tolerance file's ``default_rel_tol``, or 1e-3 without a file. ``tolerances`` None means:
    ``tolerances.json`` in the reference directory if there is one; pass ``False`` to use no file."""
    ref_env, cand_env = find_envelopes(reference), find_envelopes(candidate)
    if tolerances is None and (Path(reference) / "tolerances.json").is_file():
        tolerances = Path(reference) / "tolerances.json"
    table = load_tolerances(tolerances) if tolerances else {"path": None, "default_rel_tol": None, "quantities": []}
    if rel_tol is None:
        rel_tol = float(table["default_rel_tol"]) if table["default_rel_tol"] is not None else 1e-3
    known = set(ref_env)
    for entry in table["quantities"]:
        if entry["task"] not in known:
            raise ToleranceError(f"{table['path']}: task {entry['task']} has no envelope in the reference")
    tasks: dict[str, Any] = {}
    for task_id in sorted(set(ref_env) | set(cand_env)):
        if task_id not in cand_env:
            tasks[task_id] = {"status": "only_in_reference"}
            continue
        if task_id not in ref_env:
            tasks[task_id] = {"status": "only_in_candidate"}
            continue
        ref = json.loads(ref_env[task_id].read_text(encoding="utf-8"))
        cand = json.loads(cand_env[task_id].read_text(encoding="utf-8"))
        entries = [e for e in table["quantities"] if e["task"] == task_id]
        result = compare_outputs(ref.get("outputs", {}), cand.get("outputs", {}), rel_tol, abs_floor, entries)
        result["status"] = "compared"
        result["reference_envelope_status"], result["candidate_envelope_status"] = ref.get("status"), cand.get("status")
        result["reference_model"], result["candidate_model"] = ref.get("model"), cand.get("model")
        result["reference_tool"], result["candidate_tool"] = ref.get("tool"), cand.get("tool")
        tasks[task_id] = result
    # A listed quantity must exist in the reference, whether or not the candidate executed the task.
    for entry in table["quantities"]:
        paths = flatten(json.loads(ref_env[entry["task"]].read_text(encoding="utf-8")).get("outputs", {}))
        if not any(fnmatch.fnmatchcase(path, entry["path"]) for path in paths):
            raise ToleranceError(f"{table['path']}: {entry['task']} has no output matching {entry['path']!r}; remove or correct the entry")
    compared = [t for t in tasks.values() if t["status"] == "compared"]
    return {"schema_version": "0.2.0", "reference": str(reference), "candidate": str(candidate), "rel_tol": rel_tol, "abs_floor": abs_floor,
            "tolerances": {"file": table["path"], "quantities": table["quantities"]},
            "environment_differences": environment_differences(reference, candidate),
            "summary": {"tasks_compared": len(compared),
                        "tasks_only_in_reference": sorted(k for k, t in tasks.items() if t["status"] == "only_in_reference"),
                        "tasks_only_in_candidate": sorted(k for k, t in tasks.items() if t["status"] == "only_in_candidate"),
                        "values_compared": sum(t["compared"] for t in compared), "values_identical": sum(t["identical"] for t in compared),
                        "values_differing": sum(t["differing"] for t in compared),
                        "values_outside_tolerance": sum(t["outside_tolerance"] for t in compared),
                        "values_not_compared": sum(len(t["not_compared"]) for t in compared),
                        "max_rel_diff": max((t["max_rel_diff"] for t in compared), default=0.0)},
            "tasks": tasks}


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.6g}"
    text = json.dumps(value, default=str)
    return text if len(text) <= 60 else text[:57] + "..."


def render_markdown(result: dict, top: int = 15) -> str:
    s = result["summary"]
    lines = [f"# Run comparison", "", f"- reference: `{result['reference']}`", f"- candidate: `{result['candidate']}`",
             f"- relative tolerance: {result['rel_tol']:g}" + (f"; listed quantities have their own, from `{result['tolerances']['file']}`"
                                                                if result.get("tolerances", {}).get("file") else ""), ""]
    differences = result.get("environment_differences") or []
    if differences:
        lines += ["The two runs were not made with the same tools. Read the value differences below with this in mind:", "",
                  "| item | reference | candidate |", "|---|---|---|"]
        lines += [f"| {d['item']} | {_fmt(d['reference'])} | {_fmt(d['candidate'])} |" for d in differences]
        lines += [""]
    else:
        lines += ["Recorded tool and package versions are the same on both sides.", ""]
    lines += [
             f"{s['values_compared']} values compared in {s['tasks_compared']} tasks: {s['values_identical']} identical, "
             f"{s['values_differing']} differ, {s['values_outside_tolerance']} outside tolerance; largest relative difference {s['max_rel_diff']:.3g}."
             + (f" {s['values_not_compared']} values are listed as not comparable and were left out." if s.get("values_not_compared") else ""), ""]
    if s["tasks_only_in_reference"]:
        lines += [f"Tasks with an envelope only in the reference (not executed in the candidate): {', '.join(s['tasks_only_in_reference'])}", ""]
    if s["tasks_only_in_candidate"]:
        lines += [f"Tasks with an envelope only in the candidate: {', '.join(s['tasks_only_in_candidate'])}", ""]
    lines += ["| task | compared | identical | differ | outside tolerance | max rel. diff | only in reference | only in candidate |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for task_id, t in result["tasks"].items():
        if t["status"] != "compared":
            continue
        lines.append(f"| {task_id} | {t['compared']} | {t['identical']} | {t['differing']} | {t['outside_tolerance']} | {t['max_rel_diff']:.3g} | "
                     f"{len(t['only_in_reference'])} | {len(t['only_in_candidate'])} |")
    for task_id, t in result["tasks"].items():
        if t["status"] != "compared" or not (t["differences"] or t["only_in_reference"] or t["only_in_candidate"] or t.get("not_compared")):
            continue
        lines += ["", f"## {task_id}", ""]
        if t["differences"]:
            lines += ["| output | reference | candidate | rel. diff | tolerance applied | within |", "|---|---:|---:|---:|---:|:---:|"]
            for row in t["differences"][:top]:
                rel = "n/a" if row["rel_diff"] is None else f"{row['rel_diff']:.3g}"
                lines.append(f"| `{row['path']}` | {_fmt(row['reference'])} | {_fmt(row['candidate'])} | {rel} | "
                             f"{row['rel_tol']:g}{' (listed)' if row.get('tolerance_pattern') else ''} | {'yes' if row['within_tolerance'] else 'no'} |")
            if len(t["differences"]) > top:
                lines.append(f"\n({len(t['differences']) - top} further differing values are in the JSON result.)")
        if t.get("not_compared"):
            patterns = sorted({(n["pattern"], n["reason"]) for n in t["not_compared"]})
            lines += ["", f"Not compared ({len(t['not_compared'])} values): " + "; ".join(f"`{p}` ({r})" for p, r in patterns)]
        for label, key in (("Only in the reference", "only_in_reference"), ("Only in the candidate", "only_in_candidate")):
            if t[key]:
                shown = ", ".join(f"`{p}`" for p in t[key][:12])
                lines += ["", f"{label} ({len(t[key])}): {shown}{' ...' if len(t[key]) > 12 else ''}"]
    return "\n".join(lines) + "\n"
