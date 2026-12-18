"""Verify original run directories against an externally recorded manifest digest."""
from pathlib import Path

from .config import verify_frozen
from .util import read_json, sha256_file


def verify(directory, expected=None):
    root = Path(directory)
    path = root / "manifest.json"
    actual = sha256_file(path)
    if expected is not None and actual != expected:
        raise ValueError("manifest differs from receipt")
    manifest = read_json(path)
    hashes = manifest["outputs"]
    required = {"config.json", "config.frozen.json", "config.sha256", "report.md"}
    if manifest["status"] == "completed" and manifest["experiment_id"] in {"IEL-009", "IEL-010", "IEL-011", "ETRIALS-RETRO-1"}:
        required.add("results.json")
    if not required.issubset(hashes):
        raise ValueError("missing required run artifacts")
    for name, wanted in hashes.items():
        artifact = root / name
        if (Path(name).is_absolute() or ".." in Path(name).parts
                or not artifact.resolve().is_relative_to(root.resolve())
                or artifact.is_symlink() or not artifact.is_file()
                or sha256_file(artifact) != wanted):
            raise ValueError("artifact mismatch: " + name)
    digest = verify_frozen(root)
    config = read_json(root / "config.json")
    config["freeze"] = dict(algorithm="sha256", digest=digest, canonical_sha256=digest)
    if (digest != manifest["config_sha256"] or config != read_json(root / "config.frozen.json")
            or config["experiment_id"] != manifest["experiment_id"]
            or manifest["status"] != manifest["outcome"]["status"]):
        raise ValueError("manifest and frozen configuration disagree")
    return actual
