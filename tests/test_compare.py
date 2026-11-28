"""Run comparison: numerical differences, provenance leaves and one-sided tasks."""

from __future__ import annotations

import json

from aipe_workflows.comparison import compare_runs, render_markdown


def _envelope(path, outputs):
    path.mkdir(parents=True)
    (path / "envelope.json").write_text(json.dumps({"status": "completed", "outputs": outputs}), encoding="utf-8")


def test_compare_reports_numbers_strings_provenance_and_missing_tasks(tmp_path):
    reference, candidate = tmp_path / "recorded", tmp_path / "run"
    # Recorded evidence is flat (<task>/envelope.json); a run keeps envelopes below tasks/.
    _envelope(reference / "sim", {"p_out_W": 10000.0, "loss_W": 5.0, "series_path": {"i_rms_A": 13.0}, "core": "E70", "valid": True,
                                  "summary_path": "D:/Cursor Workspace/runs/x/summary.json", "dataset_sha256": "aa", "only_old": 1})
    _envelope(candidate / "tasks" / "sim", {"p_out_W": 10000.5, "loss_W": 5.5, "series_path": {"i_rms_A": 13.0}, "core": "E71", "valid": True,
                                            "summary_path": "${RUN_DIR}/tasks/sim/summary.json", "dataset_sha256": "bb", "only_new": 2})
    _envelope(reference / "fem", {"t_max_K": 350.0})
    result = compare_runs(reference, candidate, rel_tol=1e-3)
    assert result["summary"]["tasks_only_in_reference"] == ["fem"]
    sim = result["tasks"]["sim"]
    rows = {r["path"]: r for r in sim["differences"]}
    assert rows["p_out_W"]["within_tolerance"] and abs(rows["p_out_W"]["rel_diff"] - 5e-5) < 1e-6
    assert not rows["loss_W"]["within_tolerance"]
    assert rows["core"]["rel_diff"] is None and not rows["core"]["within_tolerance"]
    assert "series_path.i_rms_A" not in rows  # identical, and a key that merely ends in _path is still a result
    assert sim["compared"] == 5 and sim["identical"] == 2 and sim["outside_tolerance"] == 2
    # Where and when a run happened is listed, never counted as numerical disagreement.
    assert sim["provenance_differences"] == ["dataset_sha256", "summary_path"]
    assert sim["only_in_reference"] == ["only_old"] and sim["only_in_candidate"] == ["only_new"]
    text = render_markdown(result)
    assert "not executed in the candidate): fem" in text and "`loss_W`" in text
