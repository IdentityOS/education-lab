"""Small, dependency-free utilities shared by the workbench."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_json(value), encoding="utf-8")


def read_json(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def git_commit(repo: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def git_dirty(repo: Path) -> bool:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(repo), "status", "--porcelain"], text=True, stderr=subprocess.DEVNULL
        )
        return bool(out.strip())
    except (OSError, subprocess.CalledProcessError):
        return False


def package_versions() -> dict:
    versions = {"python": platform.python_version(), "platform": platform.platform()}
    for name in ("numpy", "scipy", "pandas", "sklearn", "pyBKT"):
        try:
            module = __import__(name)
            versions[name] = getattr(module, "__version__", "unknown")
        except Exception:
            versions[name] = None
    return versions


def run_command(command, cwd: Path, env: dict | None = None, timeout: int | None = None):
    """Run a command, returning stdout/stderr/returncode/runtime/peak RSS."""
    merged = os.environ.copy()
    merged.update(env or {})
    start = time.monotonic()
    proc = subprocess.run(
        command,
        cwd=str(cwd),
        env=merged,
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    elapsed = time.monotonic() - start
    # ru_maxrss for children is in KiB on Linux, bytes on macOS.
    try:
        import resource

        peak_kb = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        if sys.platform == "darwin":
            peak_kb //= 1024
    except Exception:
        peak_kb = None
    return {
        "command": command if isinstance(command, list) else [command],
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "runtime_sec": round(elapsed, 3),
        "peak_memory_kb": peak_kb,
    }


def copy_tree(src: Path, dst: Path, patterns: tuple[str, ...]) -> None:
    """Copy selected files, preserving relative paths."""
    for pattern in patterns:
        for path in src.glob(pattern):
            if path.is_file():
                target = dst / path.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())


def ensure_clean_dir(path: Path) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing directory: {path}")
    path.mkdir(parents=True)
