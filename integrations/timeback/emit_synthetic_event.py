"""Emit exactly one synthetic Caliper event to the TimeBack sandbox.

This script is a *demonstration harness*, not part of the runtime. It is written
to be run once:

* it refuses to run if an evidence record already exists, so a second run cannot
  silently produce a second write;
* it requires ``--confirm-write``;
* it sends a single valid ``AssignableEvent`` (Started) for one learner in the
  publisher-scoped sandbox roster, using ``urn:tag:auto-create`` so a session is
  materialized for later analytics;
* it records only a sanitized result locally (status, event id, event time and a
  hashed learner reference). The raw learner id never leaves the process.

Usage:
    set -a; . ~/.config/identityos/timeback-education-lab.sandbox.env; set +a
    python -m integrations.timeback.emit_synthetic_event --confirm-write --publisher <id>
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import pathlib
import sys

from integrations.timeback.client import TimeBackClient, TimeBackError
from integrations.timeback.emit import emit_once
from integrations.timeback.iel_caliper import (
    AssignableEventSpec,
    Lesson,
    build_assignable_event,
    build_envelope,
)
from integrations.timeback.roster import PublisherRoster

DEFAULT_EVIDENCE = pathlib.Path.home() / ".config/identityos/timeback-synthetic-event.json"
SENSOR = "https://identityos.github.io/education-lab/caliper/sensor"

LESSON = Lesson(
    id="https://identityos.github.io/education-lab/lessons/iel-synthetic-proportional-reasoning",
    name="IEL Synthetic Proportional Reasoning",
    unit_id="https://identityos.github.io/education-lab/units/iel-synthetic",
    unit_name="IEL Synthetic Unit",
)


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _learner_ref(sourced_id: str) -> str:
    digest = hashlib.sha256(sourced_id.encode()).hexdigest()[:16]
    return f"sha256:{digest}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher", required=True, help="publisher id for tenant scoping")
    parser.add_argument("--app-id", required=True, help="TimeBack applicationId (edApp)")
    parser.add_argument("--confirm-write", action="store_true",
                        help="required; acknowledges this sends one real POST")
    parser.add_argument("--evidence", type=pathlib.Path, default=DEFAULT_EVIDENCE)
    args = parser.parse_args(argv)

    if not args.confirm_write:
        print("refusing to write without --confirm-write", file=sys.stderr)
        return 2

    if args.evidence.exists():
        print(f"refusing to write: evidence already exists at {args.evidence}", file=sys.stderr)
        return 3

    base = os.environ.get("TIMEBACK_SANDBOX_BASE_URL")
    client_id = os.environ.get("TIMEBACK_SANDBOX_CLIENT_ID")
    secret = os.environ.get("TIMEBACK_SANDBOX_CLIENT_SECRET")
    token_url = os.environ.get("TIMEBACK_SANDBOX_TOKEN_URL")
    if not all((base, client_id, secret, token_url)):
        print("missing sandbox credentials in environment", file=sys.stderr)
        return 4

    client = TimeBackClient(base, client_id, secret, token_url=token_url)
    roster = PublisherRoster(client, args.publisher)
    try:
        learner = roster.learner()
    except TimeBackError as exc:
        print(f"roster lookup failed: HTTP {exc.status}", file=sys.stderr)
        return 5
    sourced_id = learner["sourcedId"]

    event_time = _now()
    event = build_assignable_event(
        AssignableEventSpec(
            learner_sourced_id=sourced_id,
            lesson=LESSON,
            app_id=args.app_id,
            action="Started",
            event_time=event_time,
            session="urn:tag:auto-create",
        )
    )
    envelope = build_envelope([event], sensor=SENSOR, send_time=event_time)

    result = emit_once(client, envelope, confirm=True)

    record = {
        "recorded_at": _now(),
        "target": "sandbox",
        "app_id": args.app_id,
        "event_id": event["id"],
        "event_type": event["type"],
        "action": event["action"],
        "event_time": event["eventTime"],
        "session": event["session"],
        "object_id": event["object"]["id"],
        "learner_ref": _learner_ref(sourced_id),
        "http_status": result.status,
        "accepted": result.accepted,
    }
    args.evidence.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(args.evidence, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(record, fh, indent=2)
        fh.write("\n")

    print(json.dumps({"http_status": result.status, "accepted": result.accepted,
                      "event_id": event["id"]}, indent=2))
    return 0 if result.accepted else 6


if __name__ == "__main__":
    raise SystemExit(main())
