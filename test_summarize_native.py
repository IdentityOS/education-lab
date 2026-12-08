"""Tests that the committed native evidence artifact cannot leak raw state."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from summarize_native import sanitize


def fake_result(profiles=3):
    return {
        "schema": "iel-native-equivalence-v1",
        "model_sha256": "a" * 64,
        "profiles": profiles,
        "arms": [2, 3, 4],
        "identities": profiles * 4,
        "status": "PASS",
        "comparison": {"exact": True, "mismatches": [], "events_compared": profiles * 3},
        "lineage": {"all_checks_ok": True},
        "compatibility": {"model_mismatch_rejected": True},
        "measurements": {
            "profiles": profiles,
            "clean_rows": 100,
            "fit_ms": 1.0,
            "standalone_ms": 2.0,
            "native_setup_ms": 3.0,
            "child_wall_ms": 4.0,
            "parent_peak_rss_kb": 5,
            "create_ms_median": 6.0,
            "create_ms_p95": 7.0,
            "fork_ms_median": 8.0,
            "fork_ms_p95": 9.0,
            "storage_bytes": 10,
            "identities": profiles * 4,
            "child": {
                "wall_ms": 11.0,
                "peak_rss_kb": 12,
                "restore_ms_median": 13.0,
                "restore_ms_p95": 14.0,
                "commit_ms_median": 15.0,
                "commit_ms_p95": 16.0,
                "restores": profiles * 3,
                "commits": profiles * 3,
            },
        },
        # These must never appear in the sanitized artifact.
        "raw_checkpoint": {"seed": 1, "skills": {"0": [1, 1, 1]}},
        "events": [["practice", 0, 1, [1, 100, 0, 1]]],
    }


def all_keys(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key
            yield from all_keys(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from all_keys(value)


class SanitizeTests(unittest.TestCase):
    def test_drops_raw_state(self) -> None:
        out = sanitize(fake_result())
        keys = set(all_keys(out))
        for forbidden in ("raw_checkpoint", "events", "checkpoint", "skills", "practice"):
            self.assertNotIn(forbidden, keys)

    def test_keeps_evidence_fields(self) -> None:
        out = sanitize(fake_result())
        self.assertEqual(out["status"], "PASS")
        self.assertTrue(out["comparison"]["exact"])
        self.assertEqual(out["measurements"]["identities"], 12)
        self.assertEqual(out["child"]["restores"], 9)

    def test_artifact_roundtrips_as_json(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.json"
            p.write_text(json.dumps(sanitize(fake_result())))
            self.assertEqual(json.loads(p.read_text())["profiles"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
