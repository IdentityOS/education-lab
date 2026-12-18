"""Built-in reference experiment plugin: synthetic A/B/C practice demo."""
from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..demos import abc_practice as demo
from ..extensions import EXTENSION_API_VERSION, render_report_header
from ..learners import practice
from ..native import PINNED_SDK_COMMIT


def _today_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()


@dataclass
class ABCPracticePlugin:
    plugin_id: str = "abc-practice"
    api_version: str = EXTENSION_API_VERSION
    title: str = "Synthetic A/B/C practice demonstration"
    version: str = "1.0.0"
    description: str = (
        "Paired synthetic learners are forked from the same persistent native IdentityOS "
        "snapshot into massed practice (A), spaced practice (B) and a no-practice control (C). "
        "Known-truth outcomes include immediate target, delayed target and delayed transfer "
        "scores plus practice-item cost."
    )
    evidence_class: str = "synthetic known-truth platform demonstration"
    not_human_validation: bool = True
    limitations: tuple[str, ...] = (
        "Synthetic deterministic learner model; not a child, classroom or human validation.",
        "Known-truth refers to the simulated response generator, not an educational effect.",
        "Demonstration schedules and thresholds are fixed before confirmation; failures are reported, not tuned away.",
        "A confirmation rerun on the same machine is execution evidence, not independent external reproduction.",
    )
    arms: dict[str, str] = None  # type: ignore[assignment]
    outcomes: list[str] = None  # type: ignore[assignment]
    option_fields: list[dict[str, Any]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.arms is None:
            self.arms = dict(demo.ARM_LABEL)
        if self.outcomes is None:
            self.outcomes = list(demo.OUTCOMES)
        if self.option_fields is None:
            self.option_fields = [
                {
                    "name": "development_size",
                    "label": "Development population size",
                    "type": "integer",
                    "default": 80,
                    "min": 4,
                    "max": 500,
                    "help": "Number of paired synthetic base seeds in the exploratory population.",
                },
                {
                    "name": "confirmation_size",
                    "label": "Confirmation population size",
                    "type": "integer",
                    "default": 160,
                    "min": 4,
                    "max": 1000,
                    "help": "Number of paired synthetic base seeds in the separate confirmation population.",
                },
                {
                    "name": "development_seed_start",
                    "label": "Development seed start",
                    "type": "integer",
                    "default": 1100,
                    "min": 0,
                    "max": 1000000,
                    "help": "First seed of the development range. Seeds must not overlap confirmation.",
                },
                {
                    "name": "confirmation_seed_start",
                    "label": "Confirmation seed start",
                    "type": "integer",
                    "default": 5000,
                    "min": 0,
                    "max": 1000000,
                    "help": "First seed of the confirmation range. Never tuned after freezing.",
                },
            ]

    def _coerce_options(self, options: dict[str, Any] | None) -> dict[str, int]:
        options = dict(options or {})
        allowed = {field["name"]: field for field in self.option_fields}
        unknown = sorted(set(options) - set(allowed))
        if unknown:
            raise ValueError(f"unknown plugin options: {unknown}")
        result: dict[str, int] = {}
        for name, field in allowed.items():
            value = options.get(name, field["default"])
            if type(value) is not int:
                raise ValueError(f"option {name} must be an integer")
            if value < field["min"] or value > field["max"]:
                raise ValueError(
                    f"option {name} must be in [{field['min']}, {field['max']}]"
                )
            result[name] = value
        return result

    def default_protocol(self, study_id: str, title: str, description: str,
                         options: dict[str, Any]) -> dict[str, Any]:
        opts = self._coerce_options(options)
        if not isinstance(study_id, str) or not study_id.strip():
            raise ValueError("study_id is required")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title is required")
        proto = {
            "study_id": study_id.strip(),
            "schema_version": "1.0",
            "title": title.strip(),
            "description": (description or "").strip(),
            "question": (
                "Can the platform persist paired synthetic learners, fork A/B/C "
                "interventions and recover known-truth immediate, delayed and "
                "transfer effects with honest uncertainty?"
            ),
            "hypothesis": (
                "Massed practice has an immediate advantage, spaced practice has a "
                "delayed retention advantage, both cost eight practice items, and "
                "analyses ignoring forgetting, transfer limits or repeated-item "
                "clustering are misleading."
            ),
            "status": "ready_for_freeze",
            "frozen_at": _today_utc(),
            "evidence_class": self.evidence_class,
            "not_human_validation": True,
            "model_config": practice.validate_model_config({}),
            "native_sdk_pinned_commit": PINNED_SDK_COMMIT,
            "arms": dict(self.arms),
            "outcomes": list(self.outcomes),
            "populations": {
                "development": {
                    "seed_start": opts["development_seed_start"],
                    "size": opts["development_size"],
                    "purpose": "exploratory development population; not confirmation",
                },
                "confirmation": {
                    "seed_start": opts["confirmation_seed_start"],
                    "size": opts["confirmation_size"],
                    "purpose": "separate confirmation population; not used for tuning",
                },
            },
            "analysis": dict(demo.ANALYSIS_DEFAULTS),
            "gates": {
                "G1_truth_tolerance_pp": {
                    "tolerance_pp": 2.5,
                    "outcome": "delayed_target",
                    "contrasts": ["B-C", "B-A", "A-C"],
                },
                "G2_primary_ci": {
                    "contrast": "B-C",
                    "outcome": "delayed_target",
                    "lower_bound": 0.05,
                },
                "G3_immediate_delayed_crossover": {
                    "contrast": "B-A",
                    "immediate_sign": "negative",
                    "delayed_sign": "positive",
                },
                "G4_cost_exact": {
                    "practice_items": {"A": 8, "B": 8, "C": 0},
                    "active_ticks": {"A": 1, "B": 4, "C": 0},
                },
                "G5_misspecification_detected": {
                    "naive_contrast": "B-C",
                    "naive_outcome": "delayed_target",
                    "naive_width_ratio_gt": 1.25,
                    "immediate_equals_delayed_contrast": "B-C",
                    "immediate_equals_delayed_error_gte": 0.02,
                    "transfer_equals_delayed_contrast": "B-C",
                    "transfer_equals_delayed_error_gte": 0.02,
                },
            },
            "limitations": list(self.limitations),
        }
        return self.validate_protocol(proto, require_frozen=False)

    def validate_protocol(self, protocol: dict[str, Any], *,
                          require_frozen: bool = False) -> dict[str, Any]:
        proto = demo.validate_protocol(protocol, require_frozen=require_frozen)
        for key in ("title", "question", "hypothesis"):
            if not isinstance(proto.get(key), str) or not proto[key].strip():
                raise ValueError(f"protocol {key} must be a non-empty string")
        if proto.get("evidence_class") != self.evidence_class:
            raise ValueError("protocol evidence_class differs from plugin declaration")
        if proto.get("not_human_validation") is not True:
            raise ValueError("protocol must explicitly declare not_human_validation: true")
        if not isinstance(proto.get("description", ""), str):
            raise ValueError("protocol description must be a string")
        return proto

    def freeze_protocol(self, protocol: dict[str, Any],
                        frozen_at: str | None = None) -> dict[str, Any]:
        proto = self.validate_protocol(protocol, require_frozen=False)
        if proto.get("status") not in ("ready_for_freeze", "draft"):
            raise ValueError("protocol draft is not ready for freezing")
        proto = copy.deepcopy(proto)
        proto["model_config"] = practice.validate_model_config(proto["model_config"])
        proto["frozen_at"] = frozen_at or proto.get("frozen_at") or _today_utc()
        proto["status"] = "frozen_before_confirmation"
        proto["native_sdk_pinned_commit"] = PINNED_SDK_COMMIT
        proto["code_sha256"] = self.code_hashes()
        return self.validate_protocol(proto, require_frozen=True)

    def code_hashes(self) -> dict[str, str]:
        return demo._code_hashes()

    def run_split(self, protocol: dict[str, Any], split: str, *,
                  store_root: Path, protocol_path: Path | None = None,
                  progress=None) -> dict[str, Any]:
        return demo.run_split(
            protocol, split,
            protocol_path=protocol_path,
            protocol_sha256_path=(
                protocol_path.with_name(protocol_path.stem + ".sha256")
                if protocol_path is not None else None
            ),
            store_root=Path(store_root),
            progress=progress,
        )

    def build_report(self, result: dict[str, Any], protocol: dict[str, Any],
                     run_meta: dict[str, Any]) -> str:
        meta = dict(run_meta)
        meta.setdefault("protocol_sha256", result.get("protocol_sha256"))
        meta.setdefault("protocol_file_sha256", result.get("protocol_file_sha256"))
        meta.setdefault("code_hashes", result.get("code_sha256"))
        lines = render_report_header(protocol, meta)

        pop = result.get("population", {})
        lines += [
            "## Design",
            "",
            f"- Arms: {', '.join(f'**{k}** = {v}' for k, v in demo.ARM_LABEL.items())}",
            f"- Outcomes: {', '.join(result.get('outcomes', []))}",
            f"- Split: `{result.get('split')}`; synthetic base seeds {pop.get('seeds')} "
            f"(count {pop.get('seed_count')}); persisted learner identities {pop.get('learners_persisted')}.",
            f"- Population store (informational local path): `{pop.get('store')}`",
            f"- Model: `{result.get('model_version')}` fingerprint `{result.get('model_fingerprint')}`",
            f"- Result status: `{result.get('result_status', result.get('status'))}`",
            "",
            "All learners are synthetic deterministic finite-state learners. Repeated item "
            "responses are nested within a synthetic learner; the primary interval resamples "
            "paired synthetic learners, not individual items.",
            "",
        ]

        lines += ["## Arm means (observed / model-expected)", "",
                  "| Arm | immediate_target | delayed_target | delayed_transfer | practice items | active ticks |",
                  "|---|---:|---:|---:|---:|---:|"]
        for arm in demo.ARMS:
            means = result["arm_means"][arm]
            cells = []
            for outcome in demo.OUTCOMES:
                cells.append(
                    f"{means[outcome]['observed_mean']:.3f} / {means[outcome]['expected_mean']:.3f}"
                )
            lines.append(
                f"| {arm} — {demo.ARM_LABEL[arm]} | " + " | ".join(cells)
                + f" | {means['cost']['practice_items_mean']:.0f} | {means['cost']['active_ticks_mean']:.0f} |"
            )
        lines.append("")

        lines += ["## Prespecified contrast estimates", "",
                  "| Contrast | Outcome | Observed diff | Known-truth expected diff | Abs error | Paired 95% CI | CI includes truth |",
                  "|---|---|---:|---:|---:|---|---|"]
        for key in ("B-A", "B-C", "A-C"):
            for outcome in demo.OUTCOMES:
                row = result["paired_contrasts"][key]["outcomes"][outcome]
                ci = row["bootstrap_95_ci"]
                lines.append(
                    f"| {key} | {outcome} | {row['observed_mean_difference']:.4f} | "
                    f"{row['known_truth_expected_difference']:.4f} | {row['absolute_error_vs_truth']:.4f} | "
                    f"[{ci[0]:.4f}, {ci[1]:.4f}] | {str(row['ci_includes_truth']).lower()} |"
                )
        lines.append("")

        lines += ["## Cost", "",
                  f"- Practice items by arm: {result['cost']['practice_items_by_arm']}",
                  f"- Active ticks by arm: {result['cost']['active_ticks_by_arm']}",
                  f"- Added practice items versus control: {result['cost']['added_practice_items_vs_control']}",
                  f"- Delayed gain per added practice item: {result['cost']['delayed_gain_per_added_item']}",
                  ""]

        lines += ["## Misspecification diagnostics", "",
                  "These are deliberate bad analyses compared against the known synthetic truth:", ""]
        for key in ("B-A", "B-C", "A-C"):
            ie = result["misspecified_models"]["immediate_equals_delayed"]["contrasts"][key]
            te = result["misspecified_models"]["transfer_equals_delayed"]["contrasts"][key]
            naive = result["naive_item_pseudoreplication"][key]["outcomes"]["delayed_target"]
            ci = naive["independent_item_bootstrap_95_ci"]
            lines.append(
                f"- **{key}**: immediate-as-delayed absolute error {ie['absolute_error']:.4f}; "
                f"delayed-as-transfer absolute error {te['absolute_error']:.4f}; "
                f"naive independent-item bootstrap delayed-target CI width ratio "
                f"{naive['width_ratio_vs_paired_learner_ci']:.3f} "
                f"(CI [{ci[0]:.4f}, {ci[1]:.4f}])."
            )
        lines.append("")

        if "gates" in result:
            lines += ["## Prespecified confirmation gates", "",
                      "| Gate | Passed | Detail |", "|---|---|---|"]
            for name, check in result["gates"]["checks"].items():
                detail = ", ".join(
                    f"{k}={v}" for k, v in check.items()
                    if k not in ("passed", "contrasts")
                )
                lines.append(f"| {name} | **{check['passed']}** | {detail} |")
            lines += ["", f"**All gates passed:** `{result['gates']['all_passed']}`", ""]
        else:
            lines += [
                "## Confirmation gates",
                "",
                "This is a development-population exploratory run. Prespecified confirmation "
                "gates are not evaluated here and must never be reported as if they were.",
                "",
            ]

        lines += [
            "## Reproduction",
            "",
            "```sh",
            f"python -m workbench.demos.abc_practice confirm --protocol {demo.DEFAULT_PROTOCOL}",
            "```",
            "",
            "Reproduction of a stored run re-runs the frozen protocol into a fresh population "
            "store and compares scientific content excluding environment metadata, elapsed time "
            "and the informational local store path.",
            "",
            "## Limitations",
            "",
        ]
        for limitation in protocol.get("limitations", self.limitations):
            lines.append(f"- {limitation}")
        lines += [
            "- The known-truth expected difference is the mean model expectation over the sampled "
            "synthetic seeds conditional on response sampling; it is not an external human outcome.",
            "- No child data, production identity store, external researcher validation or readiness "
            "promotion is involved.",
            "",
        ]
        return "\n".join(lines)


PLUGIN = ABCPracticePlugin()
