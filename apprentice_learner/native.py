"""Native IdentityOS persistence for Apprentice Learner checkpoints.

The Apprentice Learner is *not* reimplemented on top of IdentityOS memory.
Its complete continuation state is serialised by
``apprentice_learner.checkpoint`` and stored as a versioned, checksummed blob
inside a dedicated research identity store.

Design:

* A synthetic identity ID ``al-<32 hex>`` owns a dedicated namespace.
* The store is marked with a sentinel file and refuses to use an arbitrary
  directory, so research state cannot be written into a production store.
* Every envelope carries the engine schema, the pinned IdentityOS SDK revision,
  a parent pointer and a SHA-256 digest of the checkpoint.
* The IdentityOS SDK is pinned to
  ``91ae328e69b3edf14491ac85c8e3b27ed5fd661f``.  Nothing here imports the
  production IdentityOS repository.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from fcntl import LOCK_EX, flock
from pathlib import Path
from typing import Any, Dict, Optional

from .checkpoint import checkpoint, loads
from .config import build_agent, normalize_config

NAMESPACE = "iel:apprentice_learner:1"
IDENTITYOS_PIN = "91ae328e69b3edf14491ac85c8e3b27ed5fd661f"
MARKER_NAME = ".iel-al-research-store-v1"
MARKER_CONTENT = "IEL synthetic Apprentice Learner research only\n"
_ID_RE = re.compile(r"al-[0-9a-f]{32}")


class NativeStoreError(Exception):
    """Raised for unsafe or inconsistent native stores."""


class StaleCheckpointError(NativeStoreError):
    """Raised when a commit is based on an out-of-date checkpoint."""


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def valid_identity_id(identity_id: str) -> str:
    if not isinstance(identity_id, str) or not _ID_RE.fullmatch(identity_id):
        raise NativeStoreError("not a synthetic Apprentice Learner identity ID")
    return identity_id


class ApprenticeIdentityPopulation:
    """A dedicated, versioned store of Apprentice Learner identities."""

    def __init__(
        self,
        root: str | Path,
        *,
        create: bool = False,
        identity_api: Any = None,
        backend_factory: Any = None,
    ):
        self.root = Path(root).resolve()
        if create:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            if any(self.root.iterdir()):
                raise NativeStoreError("new research store must be empty")
            with (self.root / MARKER_NAME).open("x", encoding="utf-8") as marker:
                marker.write(MARKER_CONTENT)
        else:
            marker = self.root / MARKER_NAME
            if not marker.is_file() or marker.read_text(encoding="utf-8") != MARKER_CONTENT:
                raise NativeStoreError(
                    "%s is not a dedicated IEL Apprentice Learner store" % self.root
                )

        if identity_api is None and backend_factory is None:
            try:
                from identityos import Identity
                from runtime.persistence import JSONFileBackend
            except ImportError as exc:  # pragma: no cover - environment dependent
                raise NativeStoreError(
                    "IdentityOS SDK (pinned %s) is not importable" % IDENTITYOS_PIN
                ) from exc
            identity_api = Identity
            backend_factory = JSONFileBackend
        elif identity_api is None or backend_factory is None:
            raise NativeStoreError(
                "identity_api and backend_factory must be provided together"
            )

        self._identity_api = identity_api
        self._backend = backend_factory(root_dir=str(self.root))

    # -- envelopes ----------------------------------------------------------

    def _envelope(
        self,
        identity_id: str,
        agent_checkpoint: Dict[str, Any],
        parent: Optional[Dict[str, Any]],
        agent_config: Dict[str, Any],
    ) -> Dict[str, Any]:
        body = {
            "schema": NAMESPACE,
            "identityos_pin": IDENTITYOS_PIN,
            "identity": identity_id,
            "parent": parent,
            "agent_config": agent_config,
            "checkpoint_sha256": digest(agent_checkpoint),
            "checkpoint": agent_checkpoint,
        }
        return dict(body, envelope_sha256=digest(body))

    def _write(
        self,
        identity_id: str,
        agent_checkpoint: Dict[str, Any],
        parent,
        agent_config: Dict[str, Any],
    ) -> None:
        envelope = self._envelope(identity_id, agent_checkpoint, parent, agent_config)
        self._backend.save(identity_id, NAMESPACE, envelope)

    def read(self, identity_id: str) -> Dict[str, Any]:
        valid_identity_id(identity_id)
        envelope = self._backend.load(identity_id, NAMESPACE)
        if not envelope:
            raise NativeStoreError("no Apprentice Learner checkpoint for %s" % identity_id)
        if envelope.get("schema") != NAMESPACE:
            raise NativeStoreError("unexpected checkpoint namespace schema")
        if envelope.get("identityos_pin") != IDENTITYOS_PIN:
            raise NativeStoreError(
                "checkpoint was written against a different IdentityOS revision"
            )
        if envelope.get("identity") != identity_id:
            raise NativeStoreError("checkpoint identity mismatch")
        body = {k: v for k, v in envelope.items() if k != "envelope_sha256"}
        if envelope.get("envelope_sha256") != digest(body):
            raise NativeStoreError("envelope digest mismatch; store is corrupt")
        if envelope.get("checkpoint_sha256") != digest(envelope.get("checkpoint")):
            raise NativeStoreError("checkpoint digest mismatch")
        return envelope

    # -- lifecycle ----------------------------------------------------------

    def create(self, config: Dict[str, Any] | None = None) -> str:
        cfg = normalize_config(config)
        initial = checkpoint(build_agent(cfg), cfg)
        identity_id = "al-" + uuid.uuid4().hex
        self._identity_api.create(
            name="Synthetic Apprentice Learner",
            identity_id=identity_id,
            identity_class="agent",
            role="research learner (synthetic Apprentice Learner)",
            storage_path=str(self.root),
        )
        self._write(identity_id, initial, parent=None, agent_config=cfg)
        return identity_id

    def _require_native_identity(self, identity_id: str) -> None:
        native = self._identity_api.load(identity_id, storage_path=str(self.root))
        if getattr(native, "id", None) != identity_id:
            raise NativeStoreError("IdentityOS native identity mismatch")

    def load(self, identity_id: str) -> Any:
        envelope = self.read(identity_id)
        self._require_native_identity(identity_id)
        return loads(envelope["checkpoint"])

    def checkpoint_of(self, identity_id: str) -> Dict[str, Any]:
        return self.read(identity_id)["checkpoint"]

    def commit(
        self,
        identity_id: str,
        agent: Any,
        *,
        expected_checkpoint: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Serialize local commits and optionally reject stale writers."""
        valid_identity_id(identity_id)
        with (self.root / f".{identity_id}.lock").open("a") as lock:
            flock(lock, LOCK_EX)
            envelope = self.read(identity_id)
            if (
                expected_checkpoint is not None
                and digest(expected_checkpoint) != envelope["checkpoint_sha256"]
            ):
                raise StaleCheckpointError(
                    "commit is based on a stale Apprentice Learner checkpoint"
                )
            agent_checkpoint = checkpoint(agent, envelope["agent_config"])
            self._write(
                identity_id,
                agent_checkpoint,
                envelope["parent"],
                envelope["agent_config"],
            )
            return agent_checkpoint

    def fork(self, identity_id: str) -> str:
        """Create a new identity that starts from the same checkpoint."""
        envelope = self.read(identity_id)
        self._require_native_identity(identity_id)
        loads(envelope["checkpoint"])
        child = "al-" + uuid.uuid4().hex
        self._identity_api.create(
            name="Synthetic Apprentice Learner (fork)",
            identity_id=child,
            identity_class="agent",
            role="research learner (synthetic Apprentice Learner fork)",
            storage_path=str(self.root),
        )
        parent = {
            "identity": identity_id,
            "checkpoint_sha256": envelope["checkpoint_sha256"],
        }
        self._write(
            child, envelope["checkpoint"], parent, envelope["agent_config"]
        )
        return child
