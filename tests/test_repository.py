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
