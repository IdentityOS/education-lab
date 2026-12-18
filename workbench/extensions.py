"""Documented extension interfaces for the IEL Research Workbench.

A scientific extension is a Python object (usually a module-level ``PLUGIN``)
implementing the small ``ExperimentPlugin`` contract below.  The core owns
protocol freezing, job execution, manifests, integrity verification, recovery,
export, the HTTP API and the interface.  A plugin owns only scientific
definitions: default protocol parameters, validation, deterministic execution,
gates and report text.

Built-in plugins come from ``workbench.plugins``.  Additional plugins are
discovered from:

* ``IEL_PLUGIN_PATH`` (an ``os.pathsep``-separated list of ``.py`` files or
  directories containing plugin modules), and
* Python entry points in the ``iel.workbench.plugins`` group.

No plugin is allowed to claim human validation.  The interface has version 1;
changes that break existing plugins require a new API version.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterable, Protocol

EXTENSION_API_VERSION = "1"
ENTRY_POINT_GROUP = "iel.workbench.plugins"
PLUGIN_PATH_ENV = "IEL_PLUGIN_PATH"
PLUGIN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")


class ExtensionError(ValueError):
    """Raised when a plugin or one of its protocol payloads is invalid."""


class PluginContractError(ExtensionError):
    pass


class ExperimentPlugin(Protocol):
    """Structural contract implemented by built-in and external plugins."""

    plugin_id: str
    api_version: str
    title: str
    version: str
    description: str
    evidence_class: str
    not_human_validation: bool
    limitations: tuple[str, ...] | list[str]
    arms: dict[str, str]
    outcomes: list[str] | tuple[str, ...]
    option_fields: list[dict[str, Any]]

    def default_protocol(self, study_id: str, title: str, description: str,
                         options: dict[str, Any]) -> dict[str, Any]: ...

    def validate_protocol(self, protocol: dict[str, Any], *,
                          require_frozen: bool = False) -> dict[str, Any]: ...

    def freeze_protocol(self, protocol: dict[str, Any],
                        frozen_at: str | None = None) -> dict[str, Any]: ...

    def code_hashes(self) -> dict[str, str]: ...

    def run_split(self, protocol: dict[str, Any], split: str, *,
                  store_root: Path, protocol_path: Path | None = None,
                  progress=None) -> dict[str, Any]: ...

    def build_report(self, result: dict[str, Any], protocol: dict[str, Any],
                     run_meta: dict[str, Any]) -> str: ...


REQUIRED_ATTRIBUTES = (
    "plugin_id", "api_version", "title", "version", "description",
    "evidence_class", "not_human_validation", "limitations", "arms",
    "outcomes", "option_fields",
)
REQUIRED_METHODS = (
    "default_protocol", "validate_protocol", "freeze_protocol",
    "code_hashes", "run_split", "build_report",
)


def validate_plugin_manifest(obj: Any) -> dict[str, Any]:
    """Validate the metadata contract of a plugin object.

    Returns a JSON-serialisable public manifest.  Raises ``PluginContractError``
    for missing fields, wrong API version, empty limitations or a false human
    validation declaration.
    """
    for attr in REQUIRED_ATTRIBUTES:
        if not hasattr(obj, attr):
            raise PluginContractError(f"plugin missing required attribute {attr!r}")
    for method in REQUIRED_METHODS:
        if not callable(getattr(obj, method, None)):
            raise PluginContractError(f"plugin missing required method {method!r}")
    plugin_id = getattr(obj, "plugin_id")
    if not isinstance(plugin_id, str) or not PLUGIN_ID_RE.fullmatch(plugin_id):
        raise PluginContractError("plugin_id must match [a-z0-9][a-z0-9._-]{1,63}")
    if getattr(obj, "api_version") != EXTENSION_API_VERSION:
        raise PluginContractError(
            f"plugin {plugin_id} api_version must be {EXTENSION_API_VERSION!r}"
        )
    for field in ("title", "version", "description", "evidence_class"):
        value = getattr(obj, field)
        if not isinstance(value, str) or not value.strip():
            raise PluginContractError(f"plugin {plugin_id} {field} must be non-empty")
    if getattr(obj, "not_human_validation") is not True:
        raise PluginContractError(
            f"plugin {plugin_id} must explicitly set not_human_validation = True"
        )
    limitations = list(getattr(obj, "limitations") or [])
    if not limitations or any(not isinstance(x, str) or not x.strip() for x in limitations):
        raise PluginContractError(f"plugin {plugin_id} must declare limitations")
    arms = getattr(obj, "arms")
    if not isinstance(arms, dict) or not arms or any(
            not isinstance(k, str) or not isinstance(v, str) for k, v in arms.items()):
        raise PluginContractError(f"plugin {plugin_id} arms must be a non-empty string map")
    outcomes = list(getattr(obj, "outcomes") or [])
    if not outcomes or any(not isinstance(x, str) or not x.strip() for x in outcomes):
        raise PluginContractError(f"plugin {plugin_id} outcomes must be non-empty strings")
    option_fields = list(getattr(obj, "option_fields") or [])
    if not isinstance(option_fields, list):
        raise PluginContractError(f"plugin {plugin_id} option_fields must be a list")
    for field in option_fields:
        if not isinstance(field, dict) or not field.get("name") or not field.get("label"):
            raise PluginContractError(f"plugin {plugin_id} has malformed option field")
    return {
        "plugin_id": plugin_id,
        "api_version": getattr(obj, "api_version"),
        "title": getattr(obj, "title"),
        "version": getattr(obj, "version"),
        "description": getattr(obj, "description"),
        "evidence_class": getattr(obj, "evidence_class"),
        "not_human_validation": True,
        "limitations": limitations,
        "arms": dict(arms),
        "outcomes": outcomes,
        "option_fields": [dict(f) for f in option_fields],
    }


def _plugin_from_module(module: Any, source: str) -> Any:
    obj = getattr(module, "PLUGIN", None)
    if obj is None and callable(getattr(module, "get_plugin", None)):
        obj = module.get_plugin()
    if isinstance(obj, type):
        obj = obj()
    if obj is None:
        raise PluginContractError(
            f"module {source} must expose PLUGIN or a get_plugin() function"
        )
    return obj


def _load_file_plugins(path: Path, errors: list[dict[str, str]]) -> list[tuple[Any, str]]:
    loaded: list[tuple[Any, str]] = []
    if path.is_dir():
        files = sorted(p for p in path.glob("*.py") if not p.name.startswith("_"))
    elif path.is_file():
        files = [path]
    else:
        errors.append({"source": str(path), "error": "plugin path does not exist"})
        return loaded
    for file in files:
        source = f"path:{file}"
        try:
            name = "iel_external_plugin_" + hashlib.sha256(str(file).encode("utf-8")).hexdigest()[:16]
            spec = importlib.util.spec_from_file_location(name, file)
            if spec is None or spec.loader is None:
                raise PluginContractError("cannot create module spec")
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            loaded.append((_plugin_from_module(module, source), source))
        except Exception as exc:  # surface discovery failures explicitly
            errors.append({"source": source, "error": f"{type(exc).__name__}: {exc}"})
    return loaded


def _entry_point_plugins(errors: list[dict[str, str]]) -> list[tuple[Any, str]]:
    loaded: list[tuple[Any, str]] = []
    try:
        eps = importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
    except Exception as exc:  # very old importlib.metadata
        errors.append({"source": "entry_points", "error": f"{type(exc).__name__}: {exc}"})
        return loaded
    for ep in eps:
        source = f"entry_point:{ep.name}={ep.value}"
        try:
            obj = ep.load()
            if isinstance(obj, type):
                obj = obj()
            elif callable(obj) and not hasattr(obj, "run_split"):
                obj = obj()
            loaded.append((obj, source))
        except Exception as exc:
            errors.append({"source": source, "error": f"{type(exc).__name__}: {exc}"})
    return loaded


class PluginRegistry:
    def __init__(self) -> None:
        self.plugins: dict[str, Any] = {}
        self.manifests: dict[str, dict[str, Any]] = {}
        self.sources: dict[str, str] = {}
        self.errors: list[dict[str, str]] = []

    def register(self, plugin: Any, source: str) -> None:
        manifest = validate_plugin_manifest(plugin)
        plugin_id = manifest["plugin_id"]
        if plugin_id in self.plugins:
            raise PluginContractError(
                f"duplicate plugin_id {plugin_id!r} from {source}; already registered from {self.sources[plugin_id]}"
            )
        self.plugins[plugin_id] = plugin
        self.manifests[plugin_id] = manifest
        self.sources[plugin_id] = source

    def get(self, plugin_id: str) -> Any:
        if plugin_id not in self.plugins:
            raise KeyError(
                f"unknown plugin {plugin_id!r}; installed plugins: {sorted(self.plugins)}"
            )
        return self.plugins[plugin_id]

    def list(self) -> list[dict[str, Any]]:
        rows = []
        for plugin_id in sorted(self.manifests):
            row = dict(self.manifests[plugin_id])
            row["source"] = self.sources[plugin_id]
            rows.append(row)
        return rows


def discover_plugins(plugin_path: str | None = None) -> PluginRegistry:
    """Discover built-ins, environment-path modules and entry points.

    Discovery errors do not fabricate plugins; they are recorded on the
    registry and surfaced by the API and ``workbench extensions`` CLI.
    """
    registry = PluginRegistry()
    candidates: list[tuple[Any, str]] = []

    # Built-ins are loaded directly so the core ships a working reference plugin.
    try:
        from .plugins import builtin_plugins
        candidates.extend(builtin_plugins())
    except Exception as exc:
        registry.errors.append({"source": "builtin", "error": f"{type(exc).__name__}: {exc}"})

    raw_path = os.environ.get(PLUGIN_PATH_ENV) if plugin_path is None else plugin_path
    if raw_path:
        for entry in [p for p in raw_path.split(os.pathsep) if p]:
            candidates.extend(_load_file_plugins(Path(entry).expanduser(), registry.errors))

    candidates.extend(_entry_point_plugins(registry.errors))

    for plugin, source in candidates:
        try:
            registry.register(plugin, source)
        except Exception as exc:
            registry.errors.append({"source": source, "error": f"{type(exc).__name__}: {exc}"})
    return registry


def get_plugin(plugin_id: str, plugin_path: str | None = None) -> Any:
    return discover_plugins(plugin_path).get(plugin_id)


def standard_result_notes(result: dict[str, Any]) -> list[str]:
    """Extract common evidence and limitation notes for generic report rendering."""
    notes: list[str] = []
    if isinstance(result.get("notes"), list):
        notes.extend(str(note) for note in result["notes"])
    return notes


def render_report_header(protocol: dict[str, Any], run_meta: dict[str, Any]) -> list[str]:
    lines = [
        f"# {protocol.get('title') or protocol.get('study_id')}",
        "",
        f"- Study: `{protocol.get('study_id')}`",
        f"- Evidence class: **{protocol.get('evidence_class')}**",
        f"- Not human validation: `{protocol.get('not_human_validation')}`",
        f"- Run kind / split: `{run_meta.get('run_kind')}` / `{protocol.get('split', 'n/a')}`",
        f"- Protocol SHA-256: `{run_meta.get('protocol_sha256')}`",
        f"- Frozen protocol file SHA-256: `{run_meta.get('protocol_file_sha256')}`",
        f"- Code hashes: `{run_meta.get('code_hashes')}`",
        f"- Native SDK pin: `{protocol.get('native_sdk_pinned_commit')}`",
        "",
    ]
    if protocol.get("question"):
        lines += ["## Question", "", str(protocol["question"]), ""]
    if protocol.get("hypothesis"):
        lines += ["## Hypothesis", "", str(protocol["hypothesis"]), ""]
    return lines


__all__ = [
    "EXTENSION_API_VERSION", "ENTRY_POINT_GROUP", "PLUGIN_PATH_ENV",
    "ExtensionError", "PluginContractError", "ExperimentPlugin",
    "validate_plugin_manifest", "PluginRegistry", "discover_plugins",
    "get_plugin", "render_report_header", "standard_result_notes",
]
