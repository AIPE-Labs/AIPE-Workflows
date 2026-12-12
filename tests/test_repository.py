"""Repository-level facts that a release depends on."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_licence_file_exists_and_agrees_with_the_declarations():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License") and "Permission is hereby granted, free of charge" in text
    assert "Copyright (c)" in text
    assert yaml.safe_load((ROOT / "aipe.yaml").read_text(encoding="utf-8"))["license"] == "MIT"
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'license = "MIT"' in pyproject and 'license-files = ["LICENSE"]' in pyproject


def test_version_is_stated_once_per_place_and_has_a_changelog_entry():
    import aipe_workflows

    version = aipe_workflows.__version__
    assert f'version = "{version}"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f"## {version} " in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"Version: {version} " in (ROOT / "README.md").read_text(encoding="utf-8")


def _workflow():
    return yaml.safe_load((ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))


def test_ci_steps_cannot_hide_a_failing_command_behind_a_pipe():
    """From 0.2.0 to 0.3.0 the acceptance step was `check_dab_run.py ... | tee file` under GitHub's default shell,
    which has no pipefail: the step took tee's exit status, so the check printed violations and the job stayed green."""
    workflow = _workflow()
    # `shell: bash` makes GitHub run every step with `bash --noprofile --norc -eo pipefail`.
    assert workflow.get("defaults", {}).get("run", {}).get("shell") == "bash"
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            script = step.get("run")
            if not script:
                continue
            assert step.get("shell", "bash") == "bash", f"step {step.get('name')!r} overrides the shell"
            if "check_dab_run.py" in script:
                # The gate of the whole job: pipefail is written in the step itself, before the check runs.
                assert "set -o pipefail" in script.split("check_dab_run.py")[0], step.get("name")
                assert "|| true" not in script and "set +e" not in script, step.get("name")
            for line in script.splitlines():
                assert not line.rstrip().endswith("|| true") or "cp -n" in line, f"{step.get('name')!r}: {line.strip()}"


def test_acceptance_check_exits_non_zero_on_a_violated_expectation(tmp_path):
    """The other half of the gate: the script itself must report failure through its exit status."""
    import json
    import subprocess
    import sys

    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"status": "failed", "tasks": {}}), encoding="utf-8")
    (run / "verification.json").write_text(json.dumps({"gates": {}}), encoding="utf-8")
    (run / "environment.json").write_text(json.dumps({"checkouts": [], "aipe_distributions": {}}), encoding="utf-8")
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "ci" / "check_dab_run.py"), str(run),
                           "--recorded", str(ROOT / "examples" / "dab-10kw" / "results"),
                           "--tags", str(ROOT / "tools" / "ci" / "release-tags.json")], capture_output=True, text=True)
    assert done.returncode == 1 and "expectation(s) violated" in done.stdout, done.stdout[-400:] + done.stderr[-400:]
    # and through a pipe with pipefail, as the workflow step runs it
    piped = subprocess.run(["bash", "-eo", "pipefail", "-c", f'"{sys.executable}" "{ROOT}/tools/ci/check_dab_run.py" "{run}" '
                            f'--recorded "{ROOT}/examples/dab-10kw/results" --tags "{ROOT}/tools/ci/release-tags.json" | tee /dev/null'],
                           capture_output=True, text=True)
    assert piped.returncode != 0
