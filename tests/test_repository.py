from __future__ import annotations

import json
from pathlib import Path

from scripts.paths import MANIFESTS, RAW, ROOT
from scripts.provenance import sha256_of


def _resolve_manifest_path(recorded: str) -> Path:
    """Resolve a manifest path portably.

    Historical manifest entries record absolute paths from the capture
    machine (e.g. /home/kali/gsmgiopuzzle/raw/...). If such a path does not
    exist locally, re-anchor its `raw/...` suffix at this repository root.
    Relative entries are resolved against the repository root as well.
    """
    path = Path(recorded)
    if path.exists():
        return path
    parts = path.parts
    if "raw" in parts:
        return ROOT.joinpath(*parts[parts.index("raw"):])
    if not path.is_absolute():
        return ROOT / path
    return path


def test_manifest_hashes_match_files() -> None:
    manifest = MANIFESTS / "raw_manifest.jsonl"
    if not manifest.exists():
        return
    with manifest.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            # One historical entry records a __pycache__/*.pyc build artifact
            # from the capture machine. Such files are gitignored ephemeral
            # outputs (see .gitignore), never tracked evidence, so they cannot
            # exist in a fresh checkout and are skipped here.
            if "__pycache__" in Path(record["path"]).parts or record["path"].endswith((".pyc", ".pyo")):
                continue
            path = _resolve_manifest_path(record["path"])
            assert path.exists(), f"missing {path}"
            assert sha256_of(path) == record["sha256"], f"hash mismatch {path}"


def test_raw_directory_contains_artifacts() -> None:
    files = [p for p in RAW.rglob("*") if p.is_file()]
    assert files, "no raw artifacts captured"
