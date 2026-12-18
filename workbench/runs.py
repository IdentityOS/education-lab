"""Shared helpers for study run artifacts, manifests and reproducibility."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .util import sha256_file

STUDY_RUN_FORMAT = "iel.workbench.study-run.v1"
STUDY_RUN_SCHEMA = "1.0"
# Environment and timing metadata legitimately vary between machines/runs.
NON_SCIENTIFIC_TOP_LEVEL_KEYS = (
    "environment", "elapsed", "elapsed_sec", "runtime_sec", "elapsed_analysis_wall_sec",
    "job_id", "generated_at"
)


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def scientific_result_copy(result: dict[str, Any]) -> dict[str, Any]:
    """Return the scientific content of a study result.

    Excludes environment/elapsed metadata and the informational local population
    store path. Every estimate, interval, gate, configuration and seed remains.
    """
    out = copy.deepcopy(result)
    for key in NON_SCIENTIFIC_TOP_LEVEL_KEYS:
        out.pop(key, None)
    population = out.get("population")
    if isinstance(population, dict):
        population.pop("store", None)
    return out


def scientific_result_sha256(result: dict[str, Any]) -> str:
    return canonical_sha256(scientific_result_copy(result))


def scientific_diff_keys(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """List top-level keys whose scientific content differs."""
    aa = scientific_result_copy(a)
    bb = scientific_result_copy(b)
    keys = sorted(set(aa) | set(bb))
    return [key for key in keys if canonical_sha256(aa.get(key)) != canonical_sha256(bb.get(key))]


def tree_digest(root: Path | str) -> dict[str, Any]:
    """Hash a directory tree without listing every file in the manifest."""
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"tree not found: {root}")
    h = hashlib.sha256()
    files = 0
    total_bytes = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        digest = sha256_file(path)
        size = path.stat().st_size
        h.update(f"{rel}\0{digest}\n".encode("utf-8"))
        files += 1
        total_bytes += size
    return {"sha256": h.hexdigest(), "files": files, "bytes": total_bytes}


def atomic_write_text(path: Path | str, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_write_json(path: Path | str, value: Any) -> None:
    text = json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
    atomic_write_text(path, text)


__all__ = [
    "STUDY_RUN_FORMAT", "STUDY_RUN_SCHEMA", "NON_SCIENTIFIC_TOP_LEVEL_KEYS",
    "canonical_json_bytes", "canonical_sha256", "scientific_result_copy",
    "scientific_result_sha256", "scientific_diff_keys", "tree_digest",
    "atomic_write_text", "atomic_write_json",
]
