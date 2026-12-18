# Experiment plugin extension interface (API v1)

The workbench core owns freezing, subprocess jobs, logs, recovery, manifests,
integrity checks, export, compare and the browser interface. A plugin owns only
the scientific definition. The contract is structural (`typing.Protocol` in
`workbench/extensions.py`), so plugins do not need to import a base class.

## Required attributes

- `plugin_id`: lowercase identifier matching `[a-z0-9][a-z0-9._-]{1,63}`
- `api_version`: `"1"`
- `title`, `version`, `description`: non-empty strings
- `evidence_class`: non-empty string; synthetic demos must say so
- `not_human_validation`: must be `True`. The registry rejects any plugin that
  does not explicitly declare this.
- `limitations`: non-empty list/tuple of honest limitation strings
- `arms`: non-empty `{arm_id: description}` mapping
- `outcomes`: non-empty list of outcome names
- `option_fields`: list of form fields
  (`{"name", "label", "type", "default", "min"?, "max"?, "help"?}`)

## Required methods

- `default_protocol(study_id, title, description, options) -> dict`
- `validate_protocol(protocol, *, require_frozen=False) -> dict`
- `freeze_protocol(protocol, *, frozen_at=None) -> dict`
  Must set `status = "frozen_before_confirmation"` and `code_sha256` from
  `code_hashes()`.
- `code_hashes() -> dict[str, str]` — hashes of the scientific source files
  that determine results. Changes after freeze are rejected.
- `run_split(protocol, split, *, store_root, protocol_path=None, progress=None) -> dict`
  `split` is `"development"` or `"confirmation"`. Emit real progress through
  `progress({"stage", "completed", "total", "message"})`. Return JSON-safe
  scientific results (and, for confirmation, a `gates` object with
  `all_passed` and `checks`).
- `build_report(result, protocol, run_meta) -> str` — Markdown report using
  actual results and limitations.

## Discovery

Built-ins live in `workbench/plugins/`. Additional plugins are discovered from:

1. `IEL_PLUGIN_PATH`: `os.pathsep`-separated `.py` files or directories
   containing plugin modules.
2. Python entry points in group `iel.workbench.plugins`.

A module must expose `PLUGIN` (an object or class instantiated with no
arguments) or `get_plugin()`. Duplicate IDs, contract violations, invalid
modules and import failures are reported in discovery errors and on the
Extensions & diagnostics page; they never create placeholder plugins.

## Worked example

`examples/extensions/paired_timing_plugin.py` is a complete deterministic
paired timing example. Load it without changing core code:

```sh
IEL_PLUGIN_PATH=$PWD/examples/extensions/paired_timing_plugin.py \
  python -m workbench lab-new --plugin paired-timing-example \
  --study-id EX-1 --title "Extension example" \
  --options '{"development_size":8,"confirmation_size":8}'
IEL_PLUGIN_PATH=$PWD/examples/extensions/paired_timing_plugin.py \
  python -m workbench extensions
```

`tests/test_platform.py` includes a test that writes a separate plugin into a
temporary path and runs a full freeze → job → verify → report cycle through the
platform, proving a new experiment runs without core execution edits.

## Design rule

Plugins must not fabricate results, hide failed gates, claim human validation
or silently change a frozen threshold after confirmation. The core preserves
the frozen file, code hashes and outputs so deviations are visible.
