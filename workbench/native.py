"""Bridge to the pinned IdentityOS native persistence layer.

The workbench uses ``runtime.persistence.JSONFileBackend`` directly. It never
imports an agent runtime, opens a browser profile, contacts a provider or
touches a production identity store. Synthetic learner identities are explicit
``iel-<32 hex>`` IDs and stores must live outside the repository.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

PINNED_SDK_COMMIT = "9e12b149b76a5c1ee57c694e3d5571194f2c56a6"
SDK_REPOSITORY = "https://github.com/IdentityOS/IdentityOS.git"


class MissingNativeSDK(RuntimeError):
    """Raised when the pinned IdentityOS persistence layer is unavailable."""


def _git_head(directory: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(directory), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=10,
        ).strip()
        return out or None
    except Exception:
        return None


def require_native_backend():
    """Return ``JSONFileBackend`` and provenance info for the pinned SDK."""
    try:
        from runtime.persistence import JSONFileBackend  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on environment
        raise MissingNativeSDK(
            "IdentityOS native persistence is required. Clone "
            f"{SDK_REPOSITORY}, check out {PINNED_SDK_COMMIT}, and set "
            "PYTHONPATH to that checkout."
        ) from exc

    path = Path(JSONFileBackend.__module__.replace(".", "/") + ".py").resolve()
    repo = path.parents[2]
    commit = _git_head(repo)
    if commit is not None and commit != PINNED_SDK_COMMIT:
        raise MissingNativeSDK(
            "IdentityOS checkout commit differs from the pinned revision: "
            f"{commit} != {PINNED_SDK_COMMIT}"
        )
    info = {
        "module": "runtime.persistence.JSONFileBackend",
        "file": str(path),
        "pinned_commit": PINNED_SDK_COMMIT,
        "commit": commit or "unknown",
        "layer": "native-persistence",
    }
    return JSONFileBackend, info


def native_available() -> bool:
    try:
        require_native_backend()
        return True
    except MissingNativeSDK:
        return False


def load_json(path: Path, *, label: str = "file") -> Any:
    """Read JSON while rejecting duplicate keys and non-finite values."""
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError(f"duplicate JSON key in {label}")
        return obj

    data = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)
    json.dumps(data, allow_nan=False)
    return data
