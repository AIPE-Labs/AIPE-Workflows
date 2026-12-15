"""What aipe.yaml promises a newcomer: the self-test, `describe` and the packaged example, with nothing but the engine."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

import aipe_workflows
from aipe_workflows import cli, selftest

ROOT = Path(__file__).resolve().parents[1]


def _in_empty_directory(tmp_path, monkeypatch):
    work = tmp_path / "empty"
    work.mkdir()
    monkeypatch.chdir(work)
    return work


def test_self_test_passes_writes_nothing_and_says_what_it_does_not_show(tmp_path, monkeypatch, capsys):
    work = _in_empty_directory(tmp_path, monkeypatch)
    assert cli.main(["self-test"]) == 0
    out = capsys.readouterr().out
    assert list(work.iterdir()) == []
    lines = out.splitlines()
    checks = [line for line in lines if line.startswith("ok ")]
    assert len(checks) >= 20 and not any(line.startswith("FAIL") for line in lines)
    assert all("[independent]" in line or "[regression]" in line for line in checks)
    assert any(line.startswith("PASS: ") for line in lines)
    not_shown = next(line for line in lines if line.startswith("NOT shown: "))
    assert "no specialist capability was called" in not_shown and "DAB" in not_shown


def test_self_test_fails_when_the_engine_gives_a_wrong_result(tmp_path, monkeypatch, capsys):
    """A real defect must give a non-zero exit: here the built-in task that doubles its input triples it instead."""
    _in_empty_directory(tmp_path, monkeypatch)

    def tripled(self, ctx):
        return selftest._envelope(ctx, {"value": 3 * ctx.inputs["value"]})

    monkeypatch.setattr(selftest.DoubleTask, "execute", tripled)
    assert cli.main(["self-test"]) == 1
    out = capsys.readouterr().out
    assert "FAIL [independent]" in out and "PASS:" not in out


def test_describe_is_json_and_names_every_command_with_its_needs_and_exit_codes(tmp_path, monkeypatch, capsys):
    work = _in_empty_directory(tmp_path, monkeypatch)
    assert cli.main(["describe"]) == 0
    described = json.loads(capsys.readouterr().out)
    assert list(work.iterdir()) == []
    assert described["version"] == aipe_workflows.__version__
    commands = {entry["command"].split()[1] for entry in described["commands"]}
    assert {"describe", "self-test", "doctor", "plan", "run", "status", "verify", "compare", "report", "iterate", "export"} <= commands
    for entry in described["commands"]:
        assert entry["purpose"] and entry["exit_codes"] and set(entry["needs"]) >= {"specialist_packages", "external_tools", "checkout"}
    assert described["packaged"]["examples"] == ["dab-10kw"]


def test_packaged_example_is_the_repository_example_and_plans_without_writing(tmp_path, monkeypatch, capsys):
    packaged = Path(aipe_workflows.__file__).parent / "definitions" / "converter_dab" / "example-specification.yaml"
    assert packaged.read_bytes() == (ROOT / "examples" / "dab-10kw" / "specification.yaml").read_bytes()
    work = _in_empty_directory(tmp_path, monkeypatch)
    code = cli.main(["plan", "--example", "dab-10kw", "--json"])
    plan = json.loads(capsys.readouterr().out)
    assert list(work.iterdir()) == []
    assert len(plan["tasks"]) == 18
    assert code in (0, 2)   # 2 while a required task has a blocker here; the plan itself is always produced


def test_manifest_quickstart_names_this_version_and_commands_that_exist():
    manifest = yaml.safe_load((ROOT / "aipe.yaml").read_text(encoding="utf-8"))
    version = aipe_workflows.__version__
    quick = manifest["quickstart"]
    assert quick["install"].endswith(f'git+https://github.com/AIPE-Labs/AIPE-Workflows@v{version}"')
    assert quick["self_test"] == "aipe-workflows self-test" and quick["first_command"] == "aipe-workflows describe"
    for entry in quick["entry_points"]:
        prefix = f"https://github.com/AIPE-Labs/AIPE-Workflows/blob/v{version}/"
        assert entry["url"].startswith(prefix) and (ROOT / entry["url"][len(prefix):]).is_file()
    assert 2 <= len(manifest["tasks"]) <= 5
    for task in manifest["tasks"]:
        assert task["capability"] in manifest["capabilities"] and 8 <= len(task["task"]) <= 160 and "|" not in task["task"]
    for path in manifest["validation"]["evidence"] + manifest["documentation"]:
        assert (ROOT / path).exists(), path


def test_release_workflow_waits_for_the_validation_workflow_and_never_moves_a_tag():
    validate = yaml.safe_load((ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    release = yaml.safe_load(text)
    trigger = release[True] if True in release else release["on"]   # YAML 1.1 reads the key `on` as a boolean
    assert trigger["workflow_run"]["workflows"] == [validate["name"]]
    assert trigger["workflow_run"]["branches"] == ["main"]
    script = "\n".join(step.get("run", "") for step in release["jobs"]["release"]["steps"])
    assert "set -euo pipefail" in script and "git ls-remote --exit-code --tags" in script
    for forbidden in ("--force", "git push", "tag -d", "tag -f", "release delete", "--cleanup-tag"):
        assert forbidden not in script, forbidden


def test_manifest_check_fails_on_an_unlisted_diagnostic_and_on_a_stale_entry():
    sys.path.insert(0, str(ROOT / "tools" / "ci"))
    try:
        import check_manifest
    finally:
        sys.path.pop(0)
    allowed = [{"id": "aipe.workflows", "code": "contract_line_mismatch", "messages": ["a is consumed as 0.1.x"], "reason": "r"},
               {"id": "*dependencies*", "code": "documentation_drift", "reason": "r"}]
    listed = [{"severity": "warning", "code": "contract_line_mismatch", "id": "aipe.workflows", "message": "a is consumed as 0.1.x"},
              {"severity": "error", "code": "documentation_drift", "id": "aipe.core", "message": "missing file: README.md"}]
    assert check_manifest.unexplained(listed, allowed, "aipe.workflows") == []
    own_drift = {"severity": "error", "code": "documentation_drift", "id": "aipe.workflows", "message": "missing file: x"}
    assert len(check_manifest.unexplained(listed + [own_drift], allowed, "aipe.workflows")) == 1
    assert len(check_manifest.unexplained(listed[1:], allowed, "aipe.workflows")) == 1   # the mismatch no longer occurs
