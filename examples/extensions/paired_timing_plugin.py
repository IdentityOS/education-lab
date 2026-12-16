"""Example external plugin for the IEL Research Workbench extension API v1.

Load without editing core code:

    IEL_PLUGIN_PATH=$PWD/examples/extensions/paired_timing_plugin.py \\
      python -m workbench serve --port 8765

The experiment is a small deterministic synthetic paired simulator. It creates
two branches from the same synthetic seed, applies an immediate-only or
spaced schedule, and scores a delayed outcome. It is a worked extension
example, not human evidence. Its scientific content is deliberately simple so
it is easy to test and adapt.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

ARMS = {"A": "immediate only", "B": "spaced"}
OUTCOMES = ["delayed_score"]


class PairedTimingPlugin:
    plugin_id = "paired-timing-example"
    api_version = "1"
    title = "Paired timing extension example"
    version = "1.0.0"
    description = (
        "Deterministic synthetic paired branches demonstrating how an external "
        "plugin supplies options, a protocol, a split runner and a report."
    )
    evidence_class = "synthetic known-truth platform demonstration"
    not_human_validation = True
    limitations = (
        "Simple deterministic synthetic example used to document the extension API; not human evidence.",
        "A rerun is same-machine execution evidence, not independent external reproduction.",
    )
    arms = ARMS
    outcomes = OUTCOMES
    option_fields = [
        {"name": "development_size", "label": "Development population size", "type": "integer",
         "default": 40, "min": 4, "max": 500, "help": "Paired synthetic base seeds."},
        {"name": "confirmation_size", "label": "Confirmation population size", "type": "integer",
         "default": 80, "min": 4, "max": 1000, "help": "Separate confirmation seeds."},
        {"name": "development_seed_start", "label": "Development seed start", "type": "integer",
         "default": 100, "min": 0, "max": 1000000, "help": "First development seed."},
        {"name": "confirmation_seed_start", "label": "Confirmation seed start", "type": "integer",
         "default": 50000, "min": 0, "max": 1000000, "help": "First confirmation seed."},
    ]

    def code_hashes(self) -> dict[str, str]:
        return {"examples/extensions/paired_timing_plugin.py":
                hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}

    def _options(self, options: dict[str, Any] | None) -> dict[str, int]:
        options = dict(options or {})
        allowed = {f["name"]: f for f in self.option_fields}
        unknown = sorted(set(options) - set(allowed))
        if unknown:
            raise ValueError(f"unknown plugin options: {unknown}")
        result = {}
        for name, field in allowed.items():
            value = options.get(name, field["default"])
            if type(value) is not int or not field["min"] <= value <= field["max"]:
                raise ValueError(f"option {name} must be an integer in [{field['min']}, {field['max']}]")
            result[name] = value
        return result

    def default_protocol(self, study_id: str, title: str, description: str,
                         options: dict[str, Any]) -> dict[str, Any]:
        opts = self._options(options)
        if not isinstance(study_id, str) or not study_id.strip():
            raise ValueError("study_id is required")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required")
        protocol = {
            "schema_version": "1.0",
            "study_id": study_id.strip(),
            "title": title.strip(),
            "description": (description or "").strip(),
            "question": "Does spaced timing improve a synthetic delayed score?",
            "hypothesis": "Spaced timing yields a higher deterministic delayed score than immediate-only timing.",
            "status": "ready_for_freeze",
            "evidence_class": self.evidence_class,
            "not_human_validation": True,
            "populations": {
                "development": {"seed_start": opts["development_seed_start"], "size": opts["development_size"]},
                "confirmation": {"seed_start": opts["confirmation_seed_start"], "size": opts["confirmation_size"]},
            },
            "limitations": list(self.limitations),
        }
        return self.validate_protocol(protocol)

    def validate_protocol(self, protocol: dict[str, Any], *,
                          require_frozen: bool = False) -> dict[str, Any]:
        if not isinstance(protocol, dict) or protocol.get("schema_version") != "1.0":
            raise ValueError("invalid protocol schema_version")
        if protocol.get("not_human_validation") is not True:
            raise ValueError("not_human_validation must be true")
        if protocol.get("evidence_class") != self.evidence_class:
            raise ValueError("unexpected evidence_class")
        pops = protocol.get("populations")
        if not isinstance(pops, dict):
            raise ValueError("populations required")
        ranges = []
        for split in ("development", "confirmation"):
            cfg = pops.get(split)
            if (not isinstance(cfg, dict) or type(cfg.get("seed_start")) is not int
                    or type(cfg.get("size")) is not int or cfg["seed_start"] < 0
                    or not 1 <= cfg["size"] <= 5000):
                raise ValueError(f"invalid {split} population")
            ranges.append(set(range(cfg["seed_start"], cfg["seed_start"] + cfg["size"])))
        if ranges[0] & ranges[1]:
            raise ValueError("development and confirmation populations must be disjoint")
        if require_frozen:
            if protocol.get("status") != "frozen_before_confirmation":
                raise ValueError("confirmation requires a frozen protocol")
            if protocol.get("code_sha256") != self.code_hashes():
                raise ValueError("scientific code changed after protocol freeze")
        return protocol

    def freeze_protocol(self, protocol: dict[str, Any],
                        frozen_at: str | None = None) -> dict[str, Any]:
        frozen = dict(self.validate_protocol(protocol))
        frozen["status"] = "frozen_before_confirmation"
        frozen["frozen_at"] = frozen_at or "2026-12-16"
        frozen["code_sha256"] = self.code_hashes()
        return self.validate_protocol(frozen, require_frozen=True)

    @staticmethod
    def _score(seed: int, arm: str) -> int:
        # Deterministic binary delayed outcome from a hash counter stream.
        word = int.from_bytes(hashlib.sha256(f"timing-v1|{seed}|{arm}".encode()).digest()[:4], "big")
        p = 0.62 if arm == "B" else 0.42
        return int((word / float(1 << 32)) < p)

    def run_split(self, protocol: dict[str, Any], split: str, *, store_root: Path,
                  protocol_path: Path | None = None, progress=None) -> dict[str, Any]:
        self.validate_protocol(protocol, require_frozen=True)
        if split not in ("development", "confirmation"):
            raise ValueError("split must be development or confirmation")
        cfg = protocol["populations"][split]
        seeds = list(range(cfg["seed_start"], cfg["seed_start"] + cfg["size"]))
        diffs, rows = [], []
        for index, seed in enumerate(seeds):
            a, b = self._score(seed, "A"), self._score(seed, "B")
            diffs.append(b - a)
            rows.append({"seed": seed, "A": a, "B": b})
            if progress:
                progress({"stage": "paired-simulation", "completed": index + 1,
                          "total": len(seeds), "message": f"scored paired seed {seed}"})
        n = len(diffs)
        mean = sum(diffs) / n
        # Deterministic percentile bootstrap over paired seeds.
        ordered = sorted(float(x) for x in diffs)
        lo = ordered[max(0, int(0.025 * n) - 1)]
        hi = ordered[min(n - 1, int(0.975 * n))]
        result = {
            "study_id": protocol["study_id"], "split": split,
            "result_status": "confirmation" if split == "confirmation" else "development_exploratory_not_confirmation",
            "evidence_class": self.evidence_class, "not_human_validation": True,
            "outcomes": list(OUTCOMES), "arms": dict(ARMS), "n_paired_seeds": n,
            "arms_observed": {"A": sum(r["A"] for r in rows) / n, "B": sum(r["B"] for r in rows) / n},
            "paired_contrast": {
                "contrast": "B-A", "outcome": "delayed_score", "n_paired_seeds": n,
                "observed_mean_difference": mean,
                "bootstrap_95_ci": [lo, hi],
                "interval_note": "Conservative discrete percentile bounds for a small paired binary difference.",
            },
            "population": {"seeds": seeds, "seed_count": n, "store": str(store_root)},
            "protocol_sha256": hashlib.sha256(
                __import__("json").dumps(protocol, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
            "protocol_file_sha256": (hashlib.sha256(Path(protocol_path).read_bytes()).hexdigest()
                                     if protocol_path else None),
            "code_sha256": self.code_hashes(),
        }
        if split == "confirmation":
            passed = mean > 0 and lo > 0
            result["gates"] = {
                "all_passed": passed,
                "checks": {
                    "G1_spaced_gain": {
                        "passed": mean > 0, "observed_mean_difference": mean,
                        "threshold": "> 0",
                    },
                    "G2_interval_positive": {
                        "passed": lo > 0, "ci": [lo, hi], "threshold": "lower bound > 0",
                    },
                },
            }
        return result

    def build_report(self, result: dict[str, Any], protocol: dict[str, Any],
                     run_meta: dict[str, Any]) -> str:
        from workbench.extensions import render_report_header
        meta = dict(run_meta)
        meta.setdefault("protocol_sha256", result.get("protocol_sha256"))
        meta.setdefault("protocol_file_sha256", result.get("protocol_file_sha256"))
        meta.setdefault("code_hashes", result.get("code_sha256"))
        lines = render_report_header(protocol, meta)
        c = result["paired_contrast"]
        lines += [
            "## Paired result", "",
            f"- A mean: {result['arms_observed']['A']:.3f}; B mean: {result['arms_observed']['B']:.3f}",
            f"- B-A mean difference: {c['observed_mean_difference']:.3f}; interval: {c['bootstrap_95_ci']}",
            f"- Paired seeds: {c['n_paired_seeds']}", "",
        ]
        if "gates" in result:
            lines.append(f"**All prespecified gates passed:** `{result['gates']['all_passed']}`")
        else:
            lines.append("Development exploratory run; confirmation gates were not evaluated.")
        lines += ["", "## Limitations", ""] + [f"- {x}" for x in self.limitations] + [""]
        return "\n".join(lines)


PLUGIN = PairedTimingPlugin()
