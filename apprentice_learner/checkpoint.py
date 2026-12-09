"""Safe, versioned JSON checkpoints for an upstream Apprentice Learner agent.

Design constraints (see ``APPRENTICE_LEARNER_REPORT.md``):

* No ``pickle``/``dill`` and no arbitrary code execution.  The checkpoint is
  JSON plus a SHA-256 digest.
* Capture the complete *continuation* state that affects future
  ``request``/``train`` behaviour: learned rules (RHS), where-learner match
  tuples, when-learner training history, which-learner counters, rule
  bookkeeping, and the Python/NumPy RNG states used by upstream sorting and
  explanation selection.
* Reject checkpoints whose schema, engine configuration, or learner types are
  incompatible instead of silently loading a partial agent.

The where-learner constraint functions are *regenerated* deterministically from
each RHS by ``ModularAgent.add_rhs``; they are not serialised.  ``bloop`` is an
attribute the upstream when-learner appends for debugging and is never read by
prediction, so it is not part of the behavioural checkpoint.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

import numpy as np

from .config import build_agent, normalize_config

SCHEMA = "iel.apprentice_learner.checkpoint/2"
CHECKPOINT_KIND = "apprentice_learner_modular_agent"


class CheckpointError(Exception):
    """Base class for checkpoint failures."""


class IncompatibleCheckpointError(CheckpointError):
    """Raised when a checkpoint cannot be safely applied to this runtime."""


class UnsupportedCheckpointError(CheckpointError):
    """Raised for learner components this adapter cannot serialise yet."""


# ---------------------------------------------------------------------------
# JSON encoding helpers
# ---------------------------------------------------------------------------


def _encode(value: Any) -> Any:
    """Encode tuples/numpy scalars without losing type information."""
    if isinstance(value, tuple):
        return {"__tuple__": [_encode(v) for v in value]}
    if isinstance(value, list):
        return [_encode(v) for v in value]
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise UnsupportedCheckpointError(
                    "checkpoint dictionaries must have string keys, got %r"
                    % (key,)
                )
            out[key] = _encode(item)
        return out
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return {"__ndarray__": value.tolist(), "dtype": str(value.dtype)}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise UnsupportedCheckpointError(
        "cannot safely encode value of type %s" % type(value).__name__
    )


def _decode(value: Any) -> Any:
    if isinstance(value, dict):
        if set(value) == {"__tuple__"}:
            return tuple(_decode(v) for v in value["__tuple__"])
        if set(value) == {"__ndarray__", "dtype"}:
            return np.asarray(value["__ndarray__"], dtype=value["dtype"])
        return {key: _decode(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_decode(v) for v in value]
    return value


def _rng_state(rng) -> Dict[str, Any]:
    py, npy = rng
    return {
        "python": {
            "version": py[0],
            "internal": list(py[1]),
            "gauss": py[2],
        },
        "numpy": {
            "name": npy[0],
            "keys": np.asarray(npy[1], dtype=np.uint32).tolist(),
            "pos": int(npy[2]),
            "has_gauss": int(npy[3]),
            "cached_gaussian": float(npy[4]),
        },
    }


def _restore_rng(state: Dict[str, Any]):
    py = state["python"]
    npy = state["numpy"]
    return (
        (int(py["version"]), tuple(int(v) for v in py["internal"]), py["gauss"]),
        (
            npy["name"],
            np.asarray(npy["keys"], dtype=np.uint32),
            int(npy["pos"]),
            int(npy["has_gauss"]),
            float(npy["cached_gaussian"]),
        ),
    )


def _digest(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "checksum"}
    canonical = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Agent introspection
# ---------------------------------------------------------------------------


def _learner_kind(sublearner: Any) -> str:
    name = type(sublearner).__name__
    if hasattr(sublearner, "X") and hasattr(sublearner, "y"):
        return "pipeline_examples"
    if name == "MajorityClass":
        return "majority_class"
    if name == "AlwaysTrue":
        return "always_true"
    return name


def _when_state(sublearner: Any) -> Dict[str, Any]:
    kind = _learner_kind(sublearner)
    if kind == "pipeline_examples":
        # DictVectorizer(sort=False) uses feature insertion order. JSON
        # object order is not guaranteed by the storage backend.
        return {
            "kind": kind,
            "X": _encode([list(row.items()) for row in sublearner.X]),
            "y": _encode(list(getattr(sublearner, "y", []))),
        }
    if kind == "majority_class":
        return {
            "kind": kind,
            "pos": int(sublearner.pos),
            "neg": int(sublearner.neg),
        }
    if kind == "always_true":
        return {"kind": kind}
    raise UnsupportedCheckpointError(
        "when-learner component %r has no safe JSON checkpoint. Supported: "
        "CustomPipeline (decisiontree), MajorityClass, AlwaysTrue."
        % type(sublearner).__name__
    )


def _where_state(sublearner: Any) -> Dict[str, Any]:
    name = type(sublearner).__name__
    if name in ("FastMostSpecific", "MostSpecific"):
        return {
            "kind": name,
            "tuples": _encode(sorted([tuple(t) for t in sublearner.tuples])),
        }
    raise UnsupportedCheckpointError(
        "where-learner component %r has no safe JSON checkpoint. Supported: "
        "FastMostSpecific, MostSpecific." % name
    )


def _which_state(sublearner: Any) -> Dict[str, Any]:
    if hasattr(sublearner, "num_correct") and hasattr(sublearner, "num_incorrect"):
        return {
            "kind": type(sublearner).__name__,
            "num_correct": int(sublearner.num_correct),
            "num_incorrect": int(sublearner.num_incorrect),
        }
    raise UnsupportedCheckpointError(
        "which-learner component %r has no safe JSON checkpoint."
        % type(sublearner).__name__
    )


def _rhs_record(rhs: Any, agent: Any) -> Dict[str, Any]:
    return {
        "id": int(rhs._id_num),
        "label": rhs.label,
        "selection_expr": _encode(rhs.selection_expr),
        "action": _encode(rhs.action),
        "input_rule": _encode(rhs.input_rule),
        "selection_var": _encode(rhs.selection_var),
        "input_vars": _encode(list(rhs.input_vars)),
        "input_attrs": _encode(list(rhs.input_attrs)),
        "conditions": _encode(list(rhs.conditions)),
        "is_bad": bool(getattr(rhs, "is_bad", False)),
        "where": _where_state(agent.where_learner.learners[rhs]),
        "when": _when_state(agent.when_learner.sub_learners[rhs]),
        "which": _which_state(agent.which_learner.learners[rhs]),
        "removal_which": (
            None
            if agent.which_learner.removal_learners is agent.which_learner.learners
            else _which_state(agent.which_learner.removal_learners[rhs])
        ),
    }


def _config_record(agent: Any, config: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "agent_config": _encode(config),
        "when_learner": {
            "type": getattr(agent.when_learner, "type"),
            "state_format": getattr(agent.when_learner, "state_format"),
            "cross_rhs_inference": getattr(
                agent.when_learner, "cross_rhs_inference"
            ),
            "learner_name": getattr(agent.when_learner, "learner_name"),
        },
        "where_learner": {
            "name": getattr(agent.where_learner, "learner_name"),
        },
        "which_learner": {
            "utility_type": getattr(agent.which_learner, "utility_type"),
            "remove_utility_type": getattr(
                agent.which_learner, "remove_utility_type"
            ),
        },
        "rhs_counter": int(agent.rhs_counter),
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def checkpoint(agent: Any, config: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Serialise ``agent`` into a checksummed JSON-compatible dictionary."""
    from sklearn import __version__

    cfg = normalize_config(config)
    if getattr(agent, "research_config", None) != cfg:
        raise UnsupportedCheckpointError("agent was not built with the pinned adapter")
    if not agent.remove_low_utility or not agent.one_pos_which_per_sel:
        raise UnsupportedCheckpointError("modified upstream utility settings")
    payload: Dict[str, Any] = {
        "schema": SCHEMA,
        "kind": CHECKPOINT_KIND,
        "sklearn": __version__,
        "config": _config_record(agent, cfg),
        "rhs": [
            _rhs_record(rhs, agent)
            for rhs in sorted(agent.rhs_list, key=lambda r: int(r._id_num))
        ],
        "rng": _rng_state(agent.research_rng),
        "previous_application": (
            None if agent.prev_skill_app is None else {
                "id": agent.prev_skill_app.rhs._id_num,
                "mapping": _encode(list(agent.prev_skill_app.mapping.items())),
            }
        ),
    }
    payload["checksum"] = _digest(payload)
    return payload


def dumps(agent: Any, config: Dict[str, Any] | None = None) -> str:
    return json.dumps(checkpoint(agent, config), sort_keys=True, ensure_ascii=False)


def loads(payload: str | bytes | Dict[str, Any]) -> Any:
    """Restore a full upstream agent from a checkpoint.

    Raises ``IncompatibleCheckpointError`` for schema/config/digest problems and
    ``UnsupportedCheckpointError`` for learner components this adapter cannot
    faithfully reconstruct.
    """
    from sklearn import __version__

    if isinstance(payload, (str, bytes)):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise IncompatibleCheckpointError("checkpoint is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise IncompatibleCheckpointError("checkpoint must be a JSON object")

    if payload.get("schema") != SCHEMA:
        raise IncompatibleCheckpointError(
            "unsupported checkpoint schema %r (expected %r)"
            % (payload.get("schema"), SCHEMA)
        )
    if payload.get("kind") != CHECKPOINT_KIND:
        raise IncompatibleCheckpointError(
            "checkpoint kind %r is not an Apprentice Learner agent"
            % (payload.get("kind"),)
        )
    if payload.get("checksum") != _digest(payload):
        raise IncompatibleCheckpointError(
            "checkpoint checksum mismatch; file is corrupt or was modified"
        )
    if payload.get("sklearn") != __version__:
        raise IncompatibleCheckpointError("scikit-learn version differs from checkpoint")

    cfg = _decode(payload["config"]["agent_config"])
    try:
        agent = build_agent(cfg)
    except Exception as exc:  # configuration/import errors
        raise IncompatibleCheckpointError(
            "cannot build the pinned Apprentice Learner from checkpoint config: %s"
            % exc
        ) from exc

    expected = payload["config"]
    actual_when = {
        "type": getattr(agent.when_learner, "type"),
        "state_format": getattr(agent.when_learner, "state_format"),
        "cross_rhs_inference": getattr(agent.when_learner, "cross_rhs_inference"),
        "learner_name": getattr(agent.when_learner, "learner_name"),
    }
    if actual_when != _decode(expected["when_learner"]):
        raise IncompatibleCheckpointError(
            "when-learner configuration differs from checkpoint: %r != %r"
            % (actual_when, _decode(expected["when_learner"]))
        )
    if getattr(agent.where_learner, "learner_name") != expected["where_learner"]["name"]:
        raise IncompatibleCheckpointError("where-learner configuration mismatch")
    if (
        getattr(agent.which_learner, "utility_type")
        != expected["which_learner"]["utility_type"]
    ):
        raise IncompatibleCheckpointError("which-learner configuration mismatch")

    _restore_rhs(agent, payload["rhs"])
    _restore_learners(agent, payload["rhs"])
    agent.rhs_counter = int(expected["rhs_counter"])
    previous = payload["previous_application"]
    if previous is not None:
        from apprentice.working_memory.representation import Explanation

        agent.prev_skill_app = Explanation(
            _by_id(agent)[previous["id"]], dict(_decode(previous["mapping"]))
        )
    agent.research_rng = _restore_rng(payload["rng"])
    return agent


def _restore_rhs(agent: Any, records: List[Dict[str, Any]]) -> None:
    from apprentice.working_memory.representation import RHS

    for record in sorted(records, key=lambda r: int(r["id"])):
        rhs = RHS(
            selection_expr=_decode(record["selection_expr"]),
            action=_decode(record["action"]),
            input_rule=_decode(record["input_rule"]),
            selection_var=_decode(record["selection_var"]),
            input_vars=list(_decode(record["input_vars"])),
            input_attrs=list(_decode(record["input_attrs"])),
            conditions=list(_decode(record["conditions"])),
            label=record.get("label"),
        )
        rhs._id_num = int(record["id"])
        # ``add_rhs`` increments the counter; align it so the id is preserved.
        agent.rhs_counter = int(record["id"])
        agent.add_rhs(rhs, skill_label=record.get("label") or "DEFAULT_SKILL")
        if agent.rhs_list[-1] is not rhs:  # defensive: upstream always appends
            raise CheckpointError("upstream add_rhs did not append the restored rule")
        rhs.is_bad = bool(record.get("is_bad", False))

    # Match upstream ``ModularAgent.add_rhs``/``train`` bookkeeping: the agent
    # keeps one rule per skill label and a per-label how-index keyed by
    # ``rhs.as_tuple``.
    agent.rhs_by_label = {}
    agent.rhs_by_how = {}
    for rhs in agent.rhs_list:
        agent.rhs_by_label[rhs.label] = rhs
        agent.rhs_by_how.setdefault(rhs.label, {})[rhs.as_tuple] = rhs


def _by_id(agent: Any) -> Dict[int, Any]:
    return {int(rhs._id_num): rhs for rhs in agent.rhs_list}


def _restore_pipeline(sublearner: Any, when: Dict[str, Any]) -> None:
    from sklearn.pipeline import Pipeline

    sublearner.X = [dict(items) for items in _decode(when["X"])]
    sublearner.y = _decode(when["y"])
    if sublearner.X:
        # Upstream ifit uses Pipeline.fit on already transformed examples.
        Pipeline.fit(sublearner, sublearner.X, sublearner.y)


def _restore_learners(agent: Any, records: List[Dict[str, Any]]) -> None:
    by_id = _by_id(agent)
    for record in records:
        rhs = by_id[int(record["id"])]
        where = record["where"]
        if where["kind"] not in ("FastMostSpecific", "MostSpecific"):
            raise UnsupportedCheckpointError(
                "unsupported where-learner checkpoint kind %r" % (where["kind"],)
            )
        agent.where_learner.learners[rhs].tuples.update(
            tuple(_decode(t)) for t in where["tuples"]
        )

        when = record["when"]
        sub = agent.when_learner.sub_learners[rhs]
        kind = when["kind"]
        if kind == "pipeline_examples":
            _restore_pipeline(sub, when)
        elif kind == "majority_class":
            sub.pos = int(when["pos"])
            sub.neg = int(when["neg"])
        elif kind == "always_true":
            pass
        else:
            raise UnsupportedCheckpointError(
                "unsupported when-learner checkpoint kind %r" % (kind,)
            )

        agent.which_learner.learners[rhs].num_correct = int(
            record["which"]["num_correct"]
        )
        agent.which_learner.learners[rhs].num_incorrect = int(
            record["which"]["num_incorrect"]
        )
        removal = record.get("removal_which")
        if removal is not None:
            agent.which_learner.removal_learners[rhs].num_correct = int(
                removal["num_correct"]
            )
            agent.which_learner.removal_learners[rhs].num_incorrect = int(
                removal["num_incorrect"]
            )
