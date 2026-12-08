"""Read-only TimeBack sandbox connectivity and capability probe.

Run from the repository root:

    python -m integrations.timeback.check_sandbox

Credentials come from the environment, never from this file:

    TIMEBACK_SANDBOX_CLIENT_ID
    TIMEBACK_SANDBOX_CLIENT_SECRET
    TIMEBACK_SANDBOX_TOKEN_URL   (optional; defaults to <base>/auth/1.0/token)
    TIMEBACK_SANDBOX_BASE_URL    (optional; defaults to the sandbox host)
    TIMEBACK_PUBLISHER_ID        (optional; scopes the synthetic student filter)

Every call is a GET. No Caliper events are sent and no roster data is written.
Output is sanitized: it reports token status, HTTP status, counts, and field
names. It never prints tokens, secrets, emails, or names.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from urllib import parse

from integrations.timeback.client import TimeBackClient, TimeBackError

SANDBOX_BASE = "https://sandbox.platform.timeback.com"

ROSTER_SCOPE = "https://purl.imsglobal.org/spec/or/v1p2/scope/roster.readonly"
SIGNALS_SCOPE = "https://timeback-platform.trilogy.com/signals/scope/insights.readonly"
COMPETENCY_SCOPE = (
    "https://timeback-platform.trilogy.com/competency-track/scope/competency-track.readonly"
)


@dataclass(frozen=True)
class Probe:
    name: str
    path: str
    scope: str
    list_key: str | None = None
    note: str = ""


PROBES = [
    Probe("orgs", "/rostering/1.0/orgs", ROSTER_SCOPE, "orgs"),
    Probe("users", "/rostering/1.0/users", ROSTER_SCOPE, "users"),
    # OneRoster returns students under the `users` collection key.
    Probe("students", "/rostering/1.0/students", ROSTER_SCOPE, "users"),
    Probe("courses", "/rostering/1.0/courses", ROSTER_SCOPE, "courses"),
    Probe("classes", "/rostering/1.0/classes", ROSTER_SCOPE, "classes"),
    Probe("enrollments", "/rostering/1.0/enrollments", ROSTER_SCOPE, "enrollments"),
    Probe("academicSessions", "/rostering/1.0/academicSessions", ROSTER_SCOPE, "academicSessions"),
    # Capability probes: these distinguish "endpoint absent" from "scope not
    # granted" and are the evidence for the capability matrix in the report.
    Probe("signals.insightTypes", "/signals/1.0/insights/types", SIGNALS_SCOPE),
    Probe(
        "competency.learningBlocks",
        "/competency-track/1.0/learning-blocks",
        COMPETENCY_SCOPE,
        note="may require ?learningAppId=",
    ),
]


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if not value:
        raise SystemExit(f"missing required environment variable: {name}")
    return value


def _with_query(path: str, params: dict[str, str]) -> str:
    return path + "?" + parse.urlencode(params)


def _filter_for(probe: Probe, publisher_id: str | None) -> str:
    if publisher_id and probe.name in ("users", "students"):
        return f"email~'{publisher_id}'"
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only TimeBack sandbox check")
    parser.add_argument("--app-id", default=os.environ.get("TIMEBACK_APP_ID"))
    parser.add_argument("--publisher-id", default=os.environ.get("TIMEBACK_PUBLISHER_ID"))
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--skip-capability-probes", action="store_true")
    args = parser.parse_args()

    client = TimeBackClient(
        base_url=os.environ.get("TIMEBACK_SANDBOX_BASE_URL", SANDBOX_BASE),
        client_id=_env("TIMEBACK_SANDBOX_CLIENT_ID"),
        client_secret=_env("TIMEBACK_SANDBOX_CLIENT_SECRET"),
        token_url=os.environ.get("TIMEBACK_SANDBOX_TOKEN_URL"),
    )

    probes = [p for p in PROBES if not (args.skip_capability_probes and "scope" not in p.name)]
    failures = 0

    for probe in probes:
        # Acquire a token per scope so an ungranted scope is reported as a
        # token-time denial instead of being misread as an API 403.
        try:
            client.get_token([probe.scope])
        except TimeBackError as exc:
            failures += 1
            print(
                f"{probe.name}: token=DENIED scope={probe.scope.rsplit('/', 1)[-1]} "
                f"http={exc.status} error={exc.payload.get('error')}"
            )
            continue

        params: dict[str, str] = {"limit": str(args.limit)}
        filter_value = _filter_for(probe, args.publisher_id)
        if filter_value:
            params["filter"] = filter_value

        try:
            status, payload = client.get(_with_query(probe.path, params), [probe.scope])
        except TimeBackError as exc:
            status, payload = exc.status, exc.payload

        items = payload.get(probe.list_key) if probe.list_key and isinstance(payload, dict) else None
        total = payload.get("total") if isinstance(payload, dict) else None
        keys = sorted(items[0].keys()) if isinstance(items, list) and items else []

        print(
            f"{probe.name}: token=ok http={status} total={total} "
            f"items={len(items) if isinstance(items, list) else 'n/a'} keys={keys}"
        )
        if probe.note:
            print(f"  note={probe.note}")
        if status != 200:
            failures += 1
            if isinstance(payload, dict):
                print(
                    f"  error={payload.get('error')} "
                    f"nextAction={payload.get('nextAction')}"
                )

    if args.app_id:
        try:
            status, payload = client.get(f"/applications/1.0/{args.app_id}", [ROSTER_SCOPE])
        except TimeBackError as exc:
            status, payload = exc.status, exc.payload
        visible = {
            key: payload.get(key)
            for key in ("sourcedId", "status", "name")
            if isinstance(payload, dict) and key in payload
        }
        print(f"application: http={status} fields={visible}")

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
