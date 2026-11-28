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
"""

from __future__ import annotations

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


def compare_outputs(reference: dict, candidate: dict, rel_tol: float, abs_floor: float) -> dict:
    ref, cand = flatten(reference), flatten(candidate)
    rows, provenance, only_ref, only_cand = [], [], [], []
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
            rows.append({"path": path, "reference": na, "candidate": nb, "abs_diff": diff, "rel_diff": rel, "within_tolerance": rel <= rel_tol})
        elif a == b:
            identical += 1
        else:
            rows.append({"path": path, "reference": a, "candidate": b, "abs_diff": None, "rel_diff": None, "within_tolerance": False})
    rows.sort(key=lambda r: (-(r["rel_diff"] if r["rel_diff"] is not None else math.inf), r["path"]))
    return {"compared": compared, "identical": identical, "differing": len(rows),
            "outside_tolerance": sum(1 for r in rows if not r["within_tolerance"]),
            "max_rel_diff": max((r["rel_diff"] for r in rows if r["rel_diff"] is not None), default=0.0),
            "differences": rows, "provenance_differences": provenance, "only_in_reference": only_ref, "only_in_candidate": only_cand}


def compare_runs(reference: str | Path, candidate: str | Path, rel_tol: float = 1e-3, abs_floor: float = 1e-12) -> dict:
    ref_env, cand_env = find_envelopes(reference), find_envelopes(candidate)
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
        result = compare_outputs(ref.get("outputs", {}), cand.get("outputs", {}), rel_tol, abs_floor)
        result["status"] = "compared"
        result["reference_envelope_status"], result["candidate_envelope_status"] = ref.get("status"), cand.get("status")
        result["reference_model"], result["candidate_model"] = ref.get("model"), cand.get("model")
        result["reference_tool"], result["candidate_tool"] = ref.get("tool"), cand.get("tool")
        tasks[task_id] = result
    compared = [t for t in tasks.values() if t["status"] == "compared"]
    return {"schema_version": "0.1.0", "reference": str(reference), "candidate": str(candidate), "rel_tol": rel_tol, "abs_floor": abs_floor,
            "summary": {"tasks_compared": len(compared),
                        "tasks_only_in_reference": sorted(k for k, t in tasks.items() if t["status"] == "only_in_reference"),
                        "tasks_only_in_candidate": sorted(k for k, t in tasks.items() if t["status"] == "only_in_candidate"),
                        "values_compared": sum(t["compared"] for t in compared), "values_identical": sum(t["identical"] for t in compared),
                        "values_differing": sum(t["differing"] for t in compared),
                        "values_outside_tolerance": sum(t["outside_tolerance"] for t in compared),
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
             f"- relative tolerance: {result['rel_tol']:g}", "",
             f"{s['values_compared']} values compared in {s['tasks_compared']} tasks: {s['values_identical']} identical, "
             f"{s['values_differing']} differ, {s['values_outside_tolerance']} outside tolerance; largest relative difference {s['max_rel_diff']:.3g}.", ""]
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
        if t["status"] != "compared" or not (t["differences"] or t["only_in_reference"] or t["only_in_candidate"]):
            continue
        lines += ["", f"## {task_id}", ""]
        if t["differences"]:
            lines += ["| output | reference | candidate | rel. diff | within tolerance |", "|---|---:|---:|---:|:---:|"]
            for row in t["differences"][:top]:
                rel = "n/a" if row["rel_diff"] is None else f"{row['rel_diff']:.3g}"
                lines.append(f"| `{row['path']}` | {_fmt(row['reference'])} | {_fmt(row['candidate'])} | {rel} | {'yes' if row['within_tolerance'] else 'no'} |")
            if len(t["differences"]) > top:
                lines.append(f"\n({len(t['differences']) - top} further differing values are in the JSON result.)")
        for label, key in (("Only in the reference", "only_in_reference"), ("Only in the candidate", "only_in_candidate")):
            if t[key]:
                shown = ", ".join(f"`{p}`" for p in t[key][:12])
                lines += ["", f"{label} ({len(t[key])}): {shown}{' ...' if len(t[key]) > 12 else ''}"]
    return "\n".join(lines) + "\n"
