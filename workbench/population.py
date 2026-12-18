"""Persistent synthetic learner populations backed by native IdentityOS snapshots.

Each learner state version is a native IdentityOS snapshot stored by the pinned
``JSONFileBackend`` under an explicit synthetic identity. The population
manifest is itself a snapshot under a separate synthetic population identity.
Lineage, checkpoints, forks, restores and virtual time are all explicit; no
wall clock enters the scientific state and no production store is touched.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .learners import practice
from .native import PINNED_SDK_COMMIT, MissingNativeSDK, require_native_backend

POP_FORMAT = "iel.synthetic.population.v1"
SNAPSHOT_FORMAT = "iel.synthetic.learner.snapshot.v1"
POP_SCHEMA_VERSION = 1
LEARNER_ID_RE = re.compile(r"iel-[0-9a-f]{32}")
POPULATION_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def _sha256_json(value: Any) -> str:
    return practice.sha256_json(value)


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def learner_identity(population_id: str, seed: int, index: int) -> str:
    payload = f"iel-population-v1|{population_id}|{seed}|{index}".encode("utf-8")
    return "iel-" + hashlib.sha256(payload).hexdigest()[:32]


def population_identity(population_id: str) -> str:
    payload = f"iel-population-identity-v1|{population_id}".encode("utf-8")
    return "iel-pop-" + hashlib.sha256(payload).hexdigest()[:32]


def _validate_population_id(population_id: str) -> str:
    if not isinstance(population_id, str) or not POPULATION_ID_RE.fullmatch(population_id):
        raise ValueError("population_id must match [A-Za-z0-9][A-Za-z0-9._-]{0,63}")
    return population_id


def _validate_learner_id(learner_id: str) -> str:
    if not isinstance(learner_id, str) or not LEARNER_ID_RE.fullmatch(learner_id):
        raise ValueError("not a synthetic IEL learner identity")
    return learner_id


class Population:
    """A persistent, branchable population of synthetic learners."""

    def __init__(self, store: Path | str, population_id: str, config: dict[str, Any],
                 manifest: dict[str, Any], backend, native_info: dict[str, Any]):
        self.store = Path(store)
        self.population_id = _validate_population_id(population_id)
        self.config = practice.validate_model_config(config)
        self.model_fingerprint = practice.model_fingerprint(self.config)
        self.manifest = manifest
        self.db = backend
        self.native_info = native_info
        self.population_identity = population_identity(self.population_id)
        self.repairs: list[dict[str, Any]] = []
        self._manifest_snapshot_id: str | None = None
        self._defer_depth = 0
        self._manifest_dirty = False

    # ------------------------------------------------------------------
    # Initialization / opening
    # ------------------------------------------------------------------

    @classmethod
    def initialize(cls, store: Path | str, population_id: str, *,
                   seeds: list[int] | None = None,
                   population_size: int | None = None,
                   seed: int = 2026,
                   config: dict[str, Any] | None = None) -> "Population":
        store_path = Path(store)
        if population_id is not None:
            _validate_population_id(population_id)
        if seeds is None:
            if population_size is None:
                raise ValueError("provide seeds or population_size")
            if type(population_size) is not int or population_size < 1:
                raise ValueError("population_size must be a positive integer")
            if type(seed) is not int:
                raise ValueError("seed must be an integer")
            seeds = [seed + i for i in range(population_size)]
        if (not isinstance(seeds, list) or not seeds
                or any(type(s) is not int for s in seeds)
                or len(set(seeds)) != len(seeds)):
            raise ValueError("seeds must be a non-empty list of unique integers")
        cfg = practice.validate_model_config(config or {})
        backend_cls, native_info = require_native_backend()
        store_path.mkdir(parents=True, exist_ok=True)
        try:
            store_path.chmod(0o700)
        except OSError:
            pass
        backend = backend_cls(root_dir=str(store_path))
        pop_identity = population_identity(population_id)
        if backend.load(pop_identity, "latest") is not None:
            raise FileExistsError(f"population already exists: {population_id}")

        manifest = {
            "format": POP_FORMAT,
            "schema_version": POP_SCHEMA_VERSION,
            "population_id": population_id,
            "created_at": _utc(),
            "seed": seed,
            "seeds": seeds,
            "model_config": cfg,
            "model_config_sha256": practice.model_fingerprint(cfg),
            "model_version": cfg["model_version"],
            "native": native_info,
            "learners": {},
            "checkpoints": [],
            "forks": {},
            "manifest_seq": 0,
        }
        self = cls(store_path, population_id, cfg, manifest, backend, native_info)
        for index, learner_seed in enumerate(seeds):
            identity = learner_identity(population_id, learner_seed, index)
            state = practice.initial_state(learner_seed, cfg)
            lineage = {
                "branch": "initial",
                "generation": 0,
                "parent_learner_id": None,
                "parent_snapshot_id": None,
                "checkpoint_label": None,
                "restored_from_snapshot_id": None,
                "revision": 0,
            }
            sid, data = self._save_learner_snapshot(identity, state, lineage)
            manifest["learners"][identity] = self._learner_record(
                state, lineage, sid, data, base_seed=learner_seed, index=index
            )
        self._save_manifest()
        return self

    @classmethod
    def open(cls, store: Path | str, population_id: str | None = None) -> "Population":
        """Reopen a population, repairing latest aliases from the manifest.

        A damaged ``latest`` alias is recoverable because manifest snapshots
        record the expected snapshot ID. A missing/corrupt snapshot itself is
        not silently replaced.
        """
        backend_cls, native_info = require_native_backend()
        store_path = Path(store)
        if not store_path.exists():
            raise FileNotFoundError(f"population store not found: {store_path}")
        backend = backend_cls(root_dir=str(store_path))
        if population_id is None:
            found = []
            for identity in backend.list_identities():
                if identity.startswith("iel-pop-"):
                    latest = backend.load(identity, "latest")
                    data = latest.get("data") if latest else None
                    if isinstance(data, dict) and data.get("format") == POP_FORMAT:
                        found.append(data["population_id"])
            if len(found) != 1:
                raise ValueError(
                    "store must contain exactly one population when population_id is omitted; "
                    f"found {sorted(found)}"
                )
            population_id = found[0]
        _validate_population_id(population_id)
        pop_identity = population_identity(population_id)
        envelope = backend.load(pop_identity, "latest")
        repaired_manifest = False
        manifest = None
        if envelope is not None:
            try:
                manifest = cls._verify_manifest(envelope, population_id)
            except ValueError:
                manifest = None
        if manifest is None:
            envelope = cls._recover_manifest_envelope(backend, pop_identity, population_id)
            manifest = cls._verify_manifest(envelope, population_id)
            backend.save(pop_identity, "latest", envelope)
            repaired_manifest = True
        self = cls(store_path, population_id, manifest["model_config"], manifest,
                   backend, native_info)
        self._manifest_snapshot_id = envelope.get("snapshot_id")
        if repaired_manifest:
            self.repairs.append({"type": "population_latest_recovered",
                                 "snapshot_id": envelope.get("snapshot_id")})
        self._verify_and_repair_learners()
        return self

    @staticmethod
    def _verify_manifest(envelope: dict[str, Any], population_id: str) -> dict[str, Any]:
        data = envelope.get("data")
        if not isinstance(data, dict) or data.get("format") != POP_FORMAT:
            raise ValueError("not a synthetic population manifest")
        if data.get("schema_version") != POP_SCHEMA_VERSION:
            raise ValueError("unsupported population manifest schema_version")
        if data.get("population_id") != population_id:
            raise ValueError("population manifest ID mismatch")
        expected = data.get("content_sha256")
        payload = {k: v for k, v in data.items() if k != "content_sha256"}
        if not isinstance(expected, str) or _sha256_json(payload) != expected:
            raise ValueError("population manifest content hash mismatch")
        try:
            cfg = practice.validate_model_config(data.get("model_config"))
        except Exception as exc:
            raise ValueError("population manifest model_config is invalid") from exc
        if data.get("model_config_sha256") != practice.model_fingerprint(cfg):
            raise ValueError("population manifest model_config_sha256 mismatch")
        if data.get("model_version") != cfg["model_version"]:
            raise ValueError("population manifest model_version mismatch")
        learners = data.get("learners")
        if not isinstance(learners, dict):
            raise ValueError("population manifest learners must be an object")
        if not isinstance(data.get("checkpoints"), list) or not isinstance(data.get("forks"), dict):
            raise ValueError("population manifest checkpoints/forks malformed")
        return data

    @staticmethod
    def _recover_manifest_envelope(backend, pop_identity: str, population_id: str) -> dict[str, Any]:
        best = None
        best_seq = -1
        for sid in backend.list_snapshots(pop_identity):
            env = backend.load(pop_identity, "snapshot:" + sid)
            if not env:
                continue
            data = env.get("data")
            if not isinstance(data, dict) or data.get("format") != POP_FORMAT:
                continue
            try:
                Population._verify_manifest(env, population_id)
            except ValueError:
                continue
            if data.get("manifest_seq", 1) > best_seq:
                best, best_seq = env, data.get("manifest_seq", 1)
        if best is None:
            raise ValueError("no valid population manifest snapshot found")
        return best

    def _verify_and_repair_learners(self) -> None:
        for learner_id, record in self.manifest["learners"].items():
            if not isinstance(record, dict):
                raise ValueError("learner manifest record must be an object")
            _validate_learner_id(learner_id)
            expected_sid = record.get("current_snapshot_id")
            if not isinstance(expected_sid, str) or not expected_sid:
                raise ValueError(f"missing current snapshot for {learner_id}")
            data = self._load_snapshot_data(learner_id, expected_sid)
            state = data["state"]
            lineage = data["lineage"]
            if data["state_sha256"] != record.get("state_sha256"):
                raise ValueError(f"manifest state hash mismatch for {learner_id}")
            if data["content_sha256"] != record.get("content_sha256"):
                raise ValueError(f"manifest content hash mismatch for {learner_id}")
            if state["virtual_time"] != record.get("tick"):
                raise ValueError(f"manifest tick mismatch for {learner_id}")
            if state["learner_seed"] != record.get("learner_seed"):
                raise ValueError(f"manifest learner seed mismatch for {learner_id}")
            if lineage.get("branch") != record.get("branch"):
                raise ValueError(f"manifest branch mismatch for {learner_id}")
            if lineage.get("generation") != record.get("generation"):
                raise ValueError(f"manifest generation mismatch for {learner_id}")
            if lineage.get("parent_learner_id") != record.get("parent_learner_id"):
                raise ValueError(f"manifest parent mismatch for {learner_id}")
            latest = self.db.load(learner_id, "latest")
            if not latest or latest.get("snapshot_id") != expected_sid:
                env = self.db.load(learner_id, "snapshot:" + expected_sid)
                if env is None:
                    raise ValueError(f"snapshot envelope missing for {learner_id}")
                self.db.save(learner_id, "latest", env)
                self.repairs.append({"type": "learner_latest_recovered",
                                     "learner_id": learner_id, "snapshot_id": expected_sid})

    # ------------------------------------------------------------------
    # Native snapshot helpers
    # ------------------------------------------------------------------

    def _snapshot_payload(self, identity: str, state: dict[str, Any],
                          lineage: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "format": SNAPSHOT_FORMAT,
            "schema_version": POP_SCHEMA_VERSION,
            "population_id": self.population_id,
            "identity_id": identity,
            "state": copy.deepcopy(state),
            "lineage": copy.deepcopy(lineage),
            "model_config": copy.deepcopy(self.config),
            "model_config_sha256": self.model_fingerprint,
            "model_version": self.config["model_version"],
            "state_sha256": _sha256_json(state),
        }
        payload["content_sha256"] = _sha256_json(payload)
        return payload

    def _save_learner_snapshot(self, identity: str, state: dict[str, Any],
                               lineage: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        _validate_learner_id(identity)
        practice.validate_state(state, self.config)
        payload = self._snapshot_payload(identity, state, lineage)
        sid = self.db.save_snapshot(identity, payload)
        return sid, payload

    def _load_snapshot_envelope(self, identity: str, snapshot_id: str) -> dict[str, Any]:
        if not isinstance(snapshot_id, str) or not snapshot_id:
            raise ValueError("snapshot_id must be a non-empty string")
        env = self.db.load(identity, "snapshot:" + snapshot_id)
        if env is None:
            raise ValueError(f"snapshot not found for {identity}: {snapshot_id}")
        if env.get("identity_id") != identity or env.get("snapshot_id") != snapshot_id:
            raise ValueError("native snapshot envelope identity mismatch")
        return env

    def _load_snapshot_data(self, identity: str, snapshot_id: str) -> dict[str, Any]:
        env = self._load_snapshot_envelope(identity, snapshot_id)
        data = env.get("data")
        if not isinstance(data, dict) or data.get("format") != SNAPSHOT_FORMAT:
            raise ValueError("snapshot payload is not a learner snapshot")
        if data.get("identity_id") != identity or data.get("population_id") != self.population_id:
            raise ValueError("snapshot payload identity/population mismatch")
        if data.get("schema_version") != POP_SCHEMA_VERSION:
            raise ValueError("unsupported learner snapshot schema_version")
        if data.get("model_config_sha256") != self.model_fingerprint:
            raise ValueError("learner snapshot model config differs from population")
        if data.get("model_config") != self.config:
            raise ValueError("learner snapshot model config is corrupted")
        expected = data.get("content_sha256")
        payload = {k: v for k, v in data.items() if k != "content_sha256"}
        if not isinstance(expected, str) or _sha256_json(payload) != expected:
            raise ValueError("learner snapshot content hash mismatch")
        state = practice.validate_state(data["state"], self.config)
        if _sha256_json(state) != data.get("state_sha256"):
            raise ValueError("learner snapshot state hash mismatch")
        return data

    @contextlib.contextmanager
    def batch(self):
        """Defer manifest snapshots while preserving every learner snapshot.

        On an exception the in-memory manifest rolls back to its last committed
        state; already-written learner snapshots are immutable orphans and are
        not referenced. This gives one atomic manifest commit per batch and
        avoids rewriting a growing manifest for every learner operation.
        """
        backup = copy.deepcopy(self.manifest)
        self._defer_depth += 1
        try:
            yield self
        except BaseException:
            self._defer_depth -= 1
            self.manifest = backup
            self._manifest_dirty = False
            if self._defer_depth == 0:
                # preserve previous committed pointer
                pass
            raise
        else:
            self._defer_depth -= 1
            if self._defer_depth == 0 and self._manifest_dirty:
                self._flush_manifest()

    def _save_manifest(self) -> str | None:
        if self._defer_depth > 0:
            self._manifest_dirty = True
            return None
        return self._flush_manifest()

    def _flush_manifest(self) -> str:
        self.manifest["manifest_seq"] = int(self.manifest.get("manifest_seq", 0)) + 1
        payload = {k: v for k, v in self.manifest.items() if k != "content_sha256"}
        payload["branches"] = sorted({r["branch"] for r in self.manifest["learners"].values()})
        payload["content_sha256"] = _sha256_json(payload)
        self.manifest = payload
        sid = self.db.save_snapshot(self.population_identity, payload)
        self._manifest_snapshot_id = sid
        self._manifest_dirty = False
        return sid

    def _learner_record(self, state: dict[str, Any], lineage: dict[str, Any],
                        snapshot_id: str, data: dict[str, Any], *,
                        base_seed: int | None = None, index: int | None = None) -> dict[str, Any]:
        record = {
            "current_snapshot_id": snapshot_id,
            "branch": lineage["branch"],
            "generation": lineage["generation"],
            "parent_learner_id": lineage["parent_learner_id"],
            "tick": state["virtual_time"],
            "state_sha256": data["state_sha256"],
            "content_sha256": data["content_sha256"],
            "learner_seed": state["learner_seed"],
        }
        if base_seed is not None:
            record["base_seed"] = base_seed
        if index is not None:
            record["index"] = index
        return record

    def _require_learner(self, learner_id: str) -> str:
        _validate_learner_id(learner_id)
        if learner_id not in self.manifest["learners"]:
            raise KeyError(f"unknown learner in population: {learner_id}")
        return learner_id

    def _current(self, learner_id: str) -> tuple[str, dict[str, Any]]:
        self._require_learner(learner_id)
        sid = self.manifest["learners"][learner_id]["current_snapshot_id"]
        return sid, self._load_snapshot_data(learner_id, sid)

    # ------------------------------------------------------------------
    # Public evolution API
    # ------------------------------------------------------------------

    @property
    def population_size(self) -> int:
        return len(self.manifest["learners"])

    def learner_ids(self) -> list[str]:
        return sorted(self.manifest["learners"])

    def _commit_state(self, learner_id: str, state: dict[str, Any],
                      lineage: dict[str, Any], **manifest_extra) -> dict[str, Any]:
        sid, data = self._save_learner_snapshot(learner_id, state, lineage)
        record = self.manifest["learners"][learner_id]
        old = record["current_snapshot_id"]
        record.update(
            current_snapshot_id=sid,
            tick=state["virtual_time"],
            state_sha256=data["state_sha256"],
            content_sha256=data["content_sha256"],
            branch=lineage["branch"],
            generation=lineage["generation"],
            parent_learner_id=lineage["parent_learner_id"],
        )
        self.manifest["learners"][learner_id] = record
        self._save_manifest()
        return {
            "learner_id": learner_id,
            "previous_snapshot_id": old,
            "snapshot_id": sid,
            "tick": state["virtual_time"],
            "state_sha256": data["state_sha256"],
            "content_sha256": data["content_sha256"],
            "state": copy.deepcopy(state),
            "lineage": copy.deepcopy(lineage),
            **manifest_extra,
        }

    def apply(self, learner_id: str, event: dict[str, Any]) -> dict[str, Any]:
        """Apply one practice/advance event and persist a new native snapshot."""
        return self.apply_many(learner_id, [event])

    def apply_many(self, learner_id: str, events: list[dict[str, Any]]) -> dict[str, Any]:
        """Apply a sequence of events deterministically, saving one new version."""
        if not isinstance(events, list) or not events:
            raise ValueError("events must be a non-empty list")
        _sid, data = self._current(learner_id)
        state = copy.deepcopy(data["state"])
        for event in events:
            state = practice.apply_event(state, event, self.config)
        lineage = copy.deepcopy(data["lineage"])
        lineage["parent_snapshot_id"] = _sid
        lineage["revision"] = int(lineage.get("revision", 0)) + 1
        lineage["checkpoint_label"] = None
        lineage["restored_from_snapshot_id"] = None
        return self._commit_state(learner_id, state, lineage)

    def advance(self, learner_id: str, ticks: int) -> dict[str, Any]:
        return self.apply(learner_id, {"type": "advance", "ticks": ticks})

    def practice(self, learner_id: str, items: int, mode: str) -> dict[str, Any]:
        return self.apply(learner_id, {"type": "practice", "items": items, "mode": mode})

    def state(self, learner_id: str) -> dict[str, Any]:
        _sid, data = self._current(learner_id)
        return copy.deepcopy(data["state"])

    def lineage(self, learner_id: str) -> dict[str, Any]:
        _sid, data = self._current(learner_id)
        return copy.deepcopy(data["lineage"])

    def checkpoints(self, learner_id: str | None = None) -> list[dict[str, Any]]:
        rows = self.manifest.get("checkpoints", [])
        if learner_id is not None:
            self._require_learner(learner_id)
            rows = [r for r in rows if r["learner_id"] == learner_id]
        return copy.deepcopy(rows)

    def assess(self, learner_id: str, skill: str, items: int | None = None) -> dict[str, Any]:
        """Return a deterministic item-level assessment at the current tick."""
        state = self.state(learner_id)
        return practice.assess(state, skill, items, self.config)

    def expected_score(self, learner_id: str, skill: str) -> float:
        return practice.expected_score(self.state(learner_id), skill, self.config)

    def checkpoint(self, learner_id: str, label: str | None = None) -> dict[str, Any]:
        self._require_learner(learner_id)
        if label is not None:
            if not isinstance(label, str) or not label.strip():
                raise ValueError("checkpoint label must be a non-empty string")
            if any(c["learner_id"] == learner_id and c.get("label") == label
                   for c in self.manifest.get("checkpoints", [])):
                raise ValueError(f"checkpoint label already exists for learner: {label}")
        sid, data = self._current(learner_id)
        lineage = copy.deepcopy(data["lineage"])
        lineage["parent_snapshot_id"] = sid
        lineage["revision"] = int(lineage.get("revision", 0)) + 1
        lineage["checkpoint_label"] = label
        lineage["restored_from_snapshot_id"] = None
        receipt = self._commit_state(learner_id, copy.deepcopy(data["state"]), lineage)
        record = {
            "learner_id": learner_id,
            "snapshot_id": receipt["snapshot_id"],
            "label": label,
            "tick": receipt["tick"],
            "state_sha256": receipt["state_sha256"],
            "content_sha256": receipt["content_sha256"],
        }
        self.manifest.setdefault("checkpoints", []).append(record)
        self._save_manifest()
        return record

    def restore(self, learner_id: str, snapshot_id: str) -> dict[str, Any]:
        """Restore a learner to a prior snapshot as a new version (history kept)."""
        self._require_learner(learner_id)
        target = self._load_snapshot_data(learner_id, snapshot_id)
        current_sid, current = self._current(learner_id)
        lineage = copy.deepcopy(current["lineage"])
        lineage["parent_snapshot_id"] = current_sid
        lineage["revision"] = int(lineage.get("revision", 0)) + 1
        lineage["checkpoint_label"] = None
        lineage["restored_from_snapshot_id"] = snapshot_id
        receipt = self._commit_state(learner_id, copy.deepcopy(target["state"]), lineage)
        receipt["restored_from_snapshot_id"] = snapshot_id
        return receipt

    def fork(self, learner_id: str, branch: str, *, snapshot_id: str | None = None) -> dict[str, Any]:
        """Fork a branch from a learner's current or specified snapshot.

        The new branch is a distinct synthetic identity; later mutations are
        isolated from the parent and sibling branches.
        """
        self._require_learner(learner_id)
        if (not isinstance(branch, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", branch)):
            raise ValueError("branch must match [A-Za-z0-9][A-Za-z0-9._-]{0,31}")
        source_sid = snapshot_id or self.manifest["learners"][learner_id]["current_snapshot_id"]
        source = self._load_snapshot_data(learner_id, source_sid)
        counter_key = f"{learner_id}|{branch}"
        counter = int(self.manifest.setdefault("forks", {}).get(counter_key, 0)) + 1
        new_id = "iel-" + hashlib.sha256(
            f"iel-fork-v1|{learner_id}|{branch}|{counter}".encode("utf-8")
        ).hexdigest()[:32]
        if new_id in self.manifest["learners"]:
            raise RuntimeError("deterministic branch identity collision")
        lineage = {
            "branch": branch,
            "generation": int(source["lineage"]["generation"]) + 1,
            "parent_learner_id": learner_id,
            "parent_snapshot_id": source_sid,
            "checkpoint_label": None,
            "restored_from_snapshot_id": None,
            "revision": 0,
        }
        state = copy.deepcopy(source["state"])
        sid, data = self._save_learner_snapshot(new_id, state, lineage)
        self.manifest["forks"][counter_key] = counter
        self.manifest["learners"][new_id] = self._learner_record(state, lineage, sid, data)
        self.manifest["learners"][new_id]["forked_from"] = learner_id
        self._save_manifest()
        return {
            "learner_id": new_id,
            "branch": branch,
            "forked_from": learner_id,
            "source_snapshot_id": source_sid,
            "snapshot_id": sid,
            "tick": state["virtual_time"],
            "state_sha256": data["state_sha256"],
            "content_sha256": data["content_sha256"],
            "lineage": copy.deepcopy(lineage),
        }

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    def inspect(self) -> dict[str, Any]:
        learners = []
        branches: dict[str, int] = {}
        for learner_id in self.learner_ids():
            record = self.manifest["learners"][learner_id]
            _sid, data = self._current(learner_id)
            state = data["state"]
            branches[record["branch"]] = branches.get(record["branch"], 0) + 1
            learners.append({
                "learner_id": learner_id,
                "branch": record["branch"],
                "generation": record["generation"],
                "parent_learner_id": record["parent_learner_id"],
                "forked_from": record.get("forked_from"),
                "tick": state["virtual_time"],
                "snapshot_id": record["current_snapshot_id"],
                "state_sha256": record["state_sha256"],
                "state": {
                    "mastery": state["mastery"],
                    "durability": state["durability"],
                    "cost": state["cost"],
                    "practice": state["practice"],
                },
                "lineage": data["lineage"],
            })
        return {
            "population_id": self.population_id,
            "population_identity": self.population_identity,
            "store": str(self.store),
            "schema_version": POP_SCHEMA_VERSION,
            "model_version": self.config["model_version"],
            "model_fingerprint": self.model_fingerprint,
            "native": self.native_info,
            "learners_count": len(learners),
            "branches": branches,
            "ticks": sorted({row["tick"] for row in learners}),
            "checkpoints": copy.deepcopy(self.manifest.get("checkpoints", [])),
            "manifest_snapshot_id": self._manifest_snapshot_id,
            "repairs": copy.deepcopy(self.repairs),
            "learners": learners,
        }


def init_population(store: Path | str, population_id: str, *,
                    size: int = 8, seed: int = 2026,
                    config: dict[str, Any] | None = None) -> Population:
    return Population.initialize(store, population_id, population_size=size,
                                 seed=seed, config=config)


def open_population(store: Path | str, population_id: str | None = None) -> Population:
    return Population.open(store, population_id)


def demo_cli(args) -> int:
    """Small helper used by ``python -m workbench population``."""
    import json

    action = args.population_action
    try:
        if action == "init":
            pop = init_population(args.store, args.population, size=args.size,
                                  seed=args.seed)
            print(json.dumps({"population_id": pop.population_id,
                              "learners_count": pop.population_size,
                              "model_fingerprint": pop.model_fingerprint,
                              "native": pop.native_info}, indent=2, sort_keys=True))
            return 0
        if action == "inspect":
            pop = open_population(args.store, getattr(args, "population", None))
            data = pop.inspect()
            if args.verbose:
                print(json.dumps(data, indent=2, sort_keys=True))
            else:
                print(json.dumps({k: data[k] for k in
                                  ("population_id", "learners_count", "branches", "ticks",
                                   "model_version", "model_fingerprint", "repairs")},
                                 indent=2, sort_keys=True))
            return 0
        if action == "step":
            pop = open_population(args.store, getattr(args, "population", None))
            if args.kind == "advance":
                result = pop.advance(args.learner, args.ticks)
            else:
                result = pop.practice(args.learner, args.items, args.mode)
            print(json.dumps({k: result[k] for k in ("learner_id", "snapshot_id", "tick",
                                                     "state_sha256", "state")},
                             indent=2, sort_keys=True))
            return 0
        if action == "fork":
            pop = open_population(args.store, getattr(args, "population", None))
            result = pop.fork(args.learner, args.branch, snapshot_id=args.snapshot)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if action == "checkpoint":
            pop = open_population(args.store, getattr(args, "population", None))
            result = pop.checkpoint(args.learner, args.label)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if action == "restore":
            pop = open_population(args.store, getattr(args, "population", None))
            result = pop.restore(args.learner, args.snapshot)
            print(json.dumps({k: result[k] for k in ("learner_id", "snapshot_id", "tick",
                                                     "state_sha256", "restored_from_snapshot_id")},
                             indent=2, sort_keys=True))
            return 0
    except Exception as exc:
        print(f"population error: {type(exc).__name__}: {exc}", file=__import__("sys").stderr)
        return 2
    return 2


__all__ = [
    "POP_FORMAT", "SNAPSHOT_FORMAT", "POP_SCHEMA_VERSION", "PINNED_SDK_COMMIT",
    "MissingNativeSDK", "Population", "init_population", "open_population",
    "learner_identity", "population_identity", "demo_cli",
]
