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


def test_reference_workflow_writes_only_the_reference_folder_of_the_branch_that_asked():
    """reference.yml is the one workflow with write permission besides release.yml: its limits are checked here."""
    text = (ROOT / ".github" / "workflows" / "reference.yml").read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    trigger = workflow[True] if True in workflow else workflow["on"]   # YAML 1.1 reads the key `on` as a boolean
    assert list(trigger) == ["push"], "no pull_request, schedule or dispatch trigger"
    assert trigger["push"] == {"branches": ["reference/**"], "paths": ["tools/ci/reference-request.txt"]}
    assert workflow["permissions"] == {"contents": "read"}
    writers = {name: job["permissions"] for name, job in workflow["jobs"].items() if job.get("permissions")}
    assert writers == {"commit": {"contents": "write"}}
    assert "github-actions[bot]" in workflow["jobs"]["run"]["if"] and workflow["jobs"]["commit"]["needs"] == "run"
    script = "\n".join(step.get("run", "") for step in workflow["jobs"]["commit"]["steps"])
    pushes = [line.strip() for line in script.splitlines() if "git push" in line]
    assert pushes == ['git push origin "HEAD:${GITHUB_REF}"'], pushes
    adds = [line.strip() for line in script.splitlines() if line.strip().startswith("git add")]
    assert adds == ["git add examples/dab-10kw/results-linux"], adds
    for forbidden in ("--force", "-f ", "+HEAD", "refs/heads/main", "origin main", "git tag", "gh release", "gh pr"):
        assert forbidden not in script, forbidden
    # the request file is not inside the folder the workflow commits, so its own commit cannot ask again
    assert not trigger["push"]["paths"][0].startswith("examples/dab-10kw/results-linux")
    # the workflow that gates main stays read-only
    assert _workflow()["permissions"] == {"contents": "read"}
    assert not any(job.get("permissions") for job in _workflow()["jobs"].values())


def test_shared_setup_action_runs_every_step_with_bash_and_the_pinned_tags():
    import json

    action = yaml.safe_load((ROOT / ".github" / "actions" / "dab-environment" / "action.yml").read_text(encoding="utf-8"))
    steps = action["runs"]["steps"]
    assert all(step.get("shell") == "bash" for step in steps if "run" in step)   # composite `bash` is -e -o pipefail
    pinned = json.loads((ROOT / "tools" / "ci" / "release-tags.json").read_text(encoding="utf-8"))["repositories"]
    checked_out = {step["with"]["repository"].split("/")[1]: step["with"]["ref"] for step in steps
                   if step.get("uses", "").startswith("actions/checkout@") and "repository" in step.get("with", {})}
    assert checked_out == {name: entry["tag"] for name, entry in pinned.items()}
    for name in ("validate.yml", "reference.yml"):
        assert "./AIPE-Workflows/.github/actions/dab-environment" in (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
