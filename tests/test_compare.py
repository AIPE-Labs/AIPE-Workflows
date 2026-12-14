"""Run comparison: numerical differences, provenance leaves and one-sided tasks."""

from __future__ import annotations

import json

import pytest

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


def _two_runs(tmp_path, ref_outputs, cand_outputs, task="fem"):
    for name, outputs in (("ref", ref_outputs), ("cand", cand_outputs)):
        folder = tmp_path / name / "tasks" / task
        folder.mkdir(parents=True)
        (folder / "envelope.json").write_text(json.dumps({"status": "completed", "outputs": outputs}), encoding="utf-8")
    return tmp_path / "ref", tmp_path / "cand"


def _tolerances(ref, quantities, default=1e-6):
    (ref / "tolerances.json").write_text(json.dumps({"default_rel_tol": default, "quantities": quantities}), encoding="utf-8")


def test_listed_quantity_gets_its_own_tolerance_and_everything_else_the_default(tmp_path):
    from aipe_workflows.comparison import compare_runs, render_markdown

    ref, cand = _two_runs(tmp_path, {"mesh": {"nodes": 1000, "t_max_K": 350.0}, "loss_W": 10.0},
                          {"mesh": {"nodes": 1000, "t_max_K": 350.3}, "loss_W": 10.001})
    _tolerances(ref, [{"task": "fem", "path": "mesh.t_max_K", "rel_tol": 2e-3, "observed_spread": 9e-4, "reason": "mesh"}])
    result = compare_runs(ref, cand)
    rows = {r["path"]: r for r in result["tasks"]["fem"]["differences"]}
    assert rows["mesh.t_max_K"]["within_tolerance"] and rows["mesh.t_max_K"]["rel_tol"] == 2e-3
    assert rows["mesh.t_max_K"]["tolerance_pattern"] == "mesh.t_max_K"
    assert not rows["loss_W"]["within_tolerance"] and rows["loss_W"]["rel_tol"] == 1e-6 and rows["loss_W"]["tolerance_pattern"] is None
    assert result["summary"]["values_outside_tolerance"] == 1
    text = render_markdown(result)
    assert "0.002 (listed)" in text and "tolerances.json" in text
    # without the file, one tolerance for every value
    assert compare_runs(ref, cand, rel_tol=1e-6, tolerances=False)["summary"]["values_outside_tolerance"] == 2


def test_a_tolerance_entry_that_matches_nothing_is_an_error(tmp_path):
    from aipe_workflows.comparison import ToleranceError, compare_runs

    ref, cand = _two_runs(tmp_path, {"a": 1.0}, {"a": 1.0})
    _tolerances(ref, [{"task": "fem", "path": "gone.*", "rel_tol": 1e-2, "reason": "was mesh-dependent"}])
    with pytest.raises(ToleranceError, match="no output matching"):
        compare_runs(ref, cand)
    _tolerances(ref, [{"task": "no-such-task", "path": "a", "rel_tol": 1e-2, "reason": "x"}])
    with pytest.raises(ToleranceError, match="no envelope in the reference"):
        compare_runs(ref, cand)
    _tolerances(ref, [{"task": "fem", "path": "a", "reason": "neither tolerance nor not_compared"}])
    with pytest.raises(ToleranceError, match="exactly one"):
        compare_runs(ref, cand)
    _tolerances(ref, [{"task": "fem", "path": "a", "rel_tol": 1e-2}])
    with pytest.raises(ToleranceError, match="lacks reason"):
        compare_runs(ref, cand)


def test_not_compared_values_are_counted_apart_and_named_with_their_reason(tmp_path):
    from aipe_workflows.comparison import compare_runs, render_markdown

    ref, cand = _two_runs(tmp_path, {"elements": 5120, "volume_m3": 1.0}, {"elements": 5131, "volume_m3": 1.0})
    _tolerances(ref, [{"task": "fem", "path": "elements", "not_compared": True, "reason": "mesher output differs between builds"}])
    result = compare_runs(ref, cand)
    task = result["tasks"]["fem"]
    assert task["compared"] == 1 and task["identical"] == 1 and task["outside_tolerance"] == 0
    assert [n["path"] for n in task["not_compared"]] == ["elements"] and result["summary"]["values_not_compared"] == 1
    assert "mesher output differs between builds" in render_markdown(result)


def test_differing_tool_versions_are_reported_before_the_values(tmp_path):
    from aipe_workflows.comparison import compare_runs, render_markdown

    ref, cand = _two_runs(tmp_path, {"a": 1.0}, {"a": 1.1})
    for folder, elmer, build in ((ref, "26.2", "9.0-0ppa0-1"), (cand, "26.3", "9.0-0ppa0-2")):
        (folder / "environment.json").write_text(json.dumps({"tools": {"elmer": {"found": True, "version": elmer}, "node": {"found": True, "version": "1"}},
                                                             "aipe_distributions": {"aipe-fieldsim": "0.3.0"}}), encoding="utf-8")
        (folder / "ci-environment.json").write_text(json.dumps({"recorded_at": elmer, "packages": {"elmerfem-csc": build}}), encoding="utf-8")
    result = compare_runs(ref, cand, rel_tol=1e-6)
    assert result["environment_differences"] == [
        {"item": "ci packages.elmerfem-csc", "reference": "9.0-0ppa0-1", "candidate": "9.0-0ppa0-2"},
        {"item": "tool elmer", "reference": "26.2", "candidate": "26.3"}]
    text = render_markdown(result)
    assert text.index("not made with the same tools") < text.index("values compared in")
    (cand / "environment.json").write_text((ref / "environment.json").read_text(encoding="utf-8"), encoding="utf-8")
    (cand / "ci-environment.json").unlink()   # a run made outside CI has no such record: not a difference
    same = compare_runs(ref, cand, rel_tol=1e-6)
    assert same["environment_differences"] == [] and "are the same on both sides" in render_markdown(same)
