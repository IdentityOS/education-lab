"""Read-only verification of an existing completed native scale run.

Only aggregate evidence is written. Plans and child trajectories stay outside Git.
"""
import argparse
import hashlib
import importlib.metadata
import json
import time
from pathlib import Path

from intervention_v05 import ARMS, curricula, run_arm
from native_equivalence import build_profiles, reference_arm, train_engine
from native_identity_bridge import IdentityPopulation, PIN, digest, model_fingerprint


def audit(root):
    started = time.monotonic()
    sdk = importlib.metadata.distribution("identityos")
    assert sdk.version == "2.1.0"
    assert json.loads(sdk.read_text("direct_url.json"))["vcs_info"]["commit_id"] == PIN
    root = Path(root)
    plan = json.loads(root.with_name(root.name + "-plan.json").read_text())
    child = json.loads(root.with_name(root.name + "-child.json").read_text())
    result = json.loads(root.with_name(root.name + "-result.json").read_text())
    assert result["status"] == "PASS"
    assert plan["profiles"] == 1024 and len(plan["entries"]) == 1024
    engine, training, _ = train_engine(plan["csv"])
    assert model_fingerprint(engine) == plan["model_sha256"]
    profiles = build_profiles(curricula(training), 1024)
    pop = IdentityPopulation(root, plan["model_sha256"])
    ids = [i for entry in plan["entries"]
           for i in [entry["base"]] + [a["branch"] for a in entry["arms"]]]
    assert len(ids) == len(set(ids)) == 4096
    assert set(pop.backend.list_identities()) == set(ids)
    observed = {(r["profile"], r["threshold"]): r for r in child["results"]}
    expected_keys = {(p["index"], k) for p in profiles for k in ARMS}
    assert len(child["results"]) == len(observed) == 3072
    assert set(observed) == expected_keys
    totals = {k: [0, 0, 0, 0] for k in ARMS}
    count = 0
    for profile, entry in zip(profiles, plan["entries"]):
        for field in ("index", "skill", "seed", "assessment_seed",
                      "practice", "assess", "checkpoint"):
            assert entry[field] == profile[field]
        assert [a["threshold"] for a in entry["arms"]] == list(ARMS)
        base = pop.read(entry["base"])
        assert base["checkpoint"] == profile["checkpoint"]
        for arm in entry["arms"]:
            k = arm["threshold"]
            args = (engine, profile["checkpoint"], profile["skill"],
                    profile["practice"], profile["assess"], k,
                    profile["assessment_seed"])
            events, metrics, checkpoint = reference_arm(*args)
            assert metrics == run_arm(*args)
            got = observed[(profile["index"], k)]
            from native_equivalence import event_sha
            assert got["event_sha256"] == event_sha(events)
            assert got["events"] == len(events)
            assert got["metrics"] == metrics
            assert got["final_checkpoint"] == checkpoint
            persisted = pop.read(arm["branch"])
            assert persisted["checkpoint"] == checkpoint
            assert persisted["parent"] == {
                "identity": entry["base"], "checkpoint_sha256": digest(base)}
            totals[k] = [a + b for a, b in zip(totals[k], metrics)]
            count += len(events)
    files = [p for p in root.rglob("*") if p.is_file()]
    return {
        "status": "PASS", "identities": len(ids), "arm_trajectories": len(observed),
        "sdk_version": sdk.version, "sdk_source_pin": PIN,
        "events": count, "exact_event_hashes": True, "exact_final_checkpoints": True,
        "exact_metrics": True, "unique_identities_and_complete_inventory": True,
        "all_bases_unchanged": True, "all_branch_lineages_and_states_match": True,
        "arm_metric_sums": totals,
        "model_sha256": plan["model_sha256"],
        "dataset_sha256": hashlib.sha256(Path(plan["csv"]).read_bytes()).hexdigest(),
        "storage_logical_bytes": sum(p.stat().st_size for p in files),
        "storage_allocated_file_bytes": sum(p.stat().st_blocks * 512 for p in files),
        "audit_seconds": time.monotonic() - started,
        "source_result_sha256": hashlib.sha256(
            root.with_name(root.name + "-result.json").read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    evidence = audit(args.root)
    Path(args.out).write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence))
