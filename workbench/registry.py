"""Load and validate the unified experiment registry."""
from __future__ import annotations

from pathlib import Path

from .util import read_json

HERE = Path(__file__).resolve().parent
DEFAULT_REGISTRY = HERE / "registry.json"

REQUIRED = (
    "id",
    "title",
    "question",
    "hypothesis",
    "dataset",
    "dependencies",
    "evidence_class",
    "protocol",
    "execution",
    "acceptance",
    "results",
    "reproducibility",
)


def load(path: Path | str = DEFAULT_REGISTRY) -> dict:
    data = read_json(Path(path))
    errors = validate(data)
    if errors:
        raise ValueError("invalid registry: " + "; ".join(errors))
    return data


def validate(data: dict) -> list[str]:
    errors = []
    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")
    experiments = data.get("experiments")
    if not isinstance(experiments, list) or not experiments:
        return errors + ["experiments must be a non-empty list"]
    seen = set()
    for i, exp in enumerate(experiments):
        for field in REQUIRED:
            if field not in exp:
                errors.append(f"experiments[{i}] missing {field}")
        eid = exp.get("id")
        if eid in seen:
            errors.append(f"duplicate id {eid}")
        seen.add(eid)
        for field in ("dataset", "protocol", "execution", "results", "reproducibility"):
            if field in exp and not isinstance(exp[field], dict):
                errors.append(f"{eid}.{field} must be an object")
    return errors


def get(experiment_id: str) -> dict:
    for exp in load()["experiments"]:
        if exp["id"] == experiment_id:
            return exp
    raise KeyError(f"unknown experiment: {experiment_id}")


def list_experiments() -> list[dict]:
    return load()["experiments"]
