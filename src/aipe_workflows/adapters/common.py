"""Shared helpers for adapters: sibling repository lookup, engine version, run-id suffix."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from .. import __version__ as ENGINE_VERSION  # noqa: F401  (recorded as the agent version in evidence provenance)


def find_sibling_repo(name: str, env_var: Optional[str] = None, start: Optional[Path] = None) -> Optional[Path]:
    """Locate a sibling AIPE repository checkout by directory name."""
    candidates = []
    if env_var and os.environ.get(env_var):
        candidates.append(Path(os.environ[env_var]))
    here = (start or Path.cwd()).resolve()
    for parent in [here, *here.parents]:
        candidates.append(parent / name)
        candidates.append(parent / "repos" / name)
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return None


def run_suffix(run_id: str) -> str:
    """Six lowercase hex characters derived from the run id; valid inside Core entity ids."""
    import hashlib

    return hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:6]
