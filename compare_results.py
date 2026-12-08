"""Compare two v0.5 aggregate result files for exact equality.

Used to show that the native harness reproduces the committed standalone
experiment, or that a fresh standalone run reproduces ``results_v05.json``.
Only aggregate fields are compared; no raw data is involved.

Usage:
    python compare_results.py committed.json reproduced.json
Exit code 0 means every compared field is exactly equal.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Fields that must match exactly for a faithful reproduction.
EXACT_FIELDS = (
    "dataset_sha256",
    "protocol_sha256",
    "training_rows",
    "training_students",
    "learners_per_arm",
    "skills",
    "arms",
    "contrasts",
)


def compare(a, b, fields=EXACT_FIELDS):
    diffs = []
    for field in fields:
        if field not in a or field not in b:
            diffs.append(f"{field}: missing on one side")
        elif a[field] != b[field]:
            diffs.append(f"{field}: differs")
    return {"exact": not diffs, "diffs": diffs, "fields": list(fields)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("committed")
    parser.add_argument("reproduced")
    parser.add_argument("--field", action="append", dest="fields")
    args = parser.parse_args(argv)
    a = json.loads(Path(args.committed).read_text())
    b = json.loads(Path(args.reproduced).read_text())
    result = compare(a, b, tuple(args.fields) if args.fields else EXACT_FIELDS)
    print(json.dumps(result, indent=2))
    return 0 if result["exact"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
