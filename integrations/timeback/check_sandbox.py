"""Read-only TimeBack sandbox connectivity check.

Run from the repository root:

    python -m integrations.timeback.check_sandbox

Credentials come from the environment, never from this file:

    TIMEBACK_SANDBOX_CLIENT_ID
    TIMEBACK_SANDBOX_CLIENT_SECRET
    TIMEBACK_SANDBOX_TOKEN_URL   (optional; defaults to <base>/auth/1.0/token)
    TIMEBACK_SANDBOX_BASE_URL    (optional; defaults to the sandbox host)
    TIMEBACK_PUBLISHER_ID        (optional; scopes the synthetic student filter)

Only GET requests are made. No Caliper events are sent and no roster data is
written. The output is sanitized: it reports counts, status codes, and field
names, never tokens, secrets, emails, or names.
"""

from __future__ import annotations

import argparse
import os
import sys
from urllib import parse

from integrations.timeback.client import TimeBackClient, TimeBackError

SANDBOX_BASE = "https://sandbox.platform.timeback.com"
ROSTER_SCOPE = "https://purl.imsglobal.org/spec/or/v1p2/scope/roster.readonly"

READS = [
    ("orgs", "/rostering/1.0/orgs"),
    ("users", "/rostering/1.0/users"),
    ("students", "/rostering/1.0/students"),
    ("courses", "/rostering/1.0/courses"),
    ("classes", "/rostering/1.0/classes"),
    ("enrollments", "/rostering/1.0/enrollments"),
    ("academicSessions", "/rostering/1.0/academicSessions"),
]


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if not value:
        raise SystemExit(f"missing required environment variable: {name}")
    return value


def _with_query(path: str, params: dict[str, str]) -> str:
    return path + "?" + parse.urlencode(params)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only TimeBack sandbox check")
    parser.add_argument("--app-id", default=os.environ.get("TIMEBACK_APP_ID"))
    parser.add_argument("--publisher-id", default=os.environ.get("TIMEBACK_PUBLISHER_ID"))
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()

    client = TimeBackClient(
        base_url=os.environ.get("TIMEBACK_SANDBOX_BASE_URL", SANDBOX_BASE),
        client_id=_env("TIMEBACK_SANDBOX_CLIENT_ID"),
        client_secret=_env("TIMEBACK_SANDBOX_CLIENT_SECRET"),
        token_url=os.environ.get("TIMEBACK_SANDBOX_TOKEN_URL"),
    )

    failures = 0
    try:
        token = client.get_token([ROSTER_SCOPE])
        print(f"token: ok (length={len(token)}, scope={ROSTER_SCOPE.rsplit('/', 1)[-1]})")
    except TimeBackError as exc:
        print(f"token: FAILED HTTP {exc.status} error={exc.payload.get('error')}")
        return 1

    for name, path in READS:
        params = {"limit": str(args.limit)}
        if name in ("users", "students") and args.publisher_id:
            params["filter"] = f"email~'{args.publisher_id}'"
        try:
            status, payload = client.get(_with_query(path, params), [ROSTER_SCOPE])
        except TimeBackError as exc:
            status, payload = exc.status, exc.payload
        items = payload.get(name) if isinstance(payload, dict) else None
        total = payload.get("total") if isinstance(payload, dict) else None
        keys = sorted(items[0].keys()) if isinstance(items, list) and items else []
        print(
            f"{name}: status={status} total={total} "
            f"items={len(items) if isinstance(items, list) else 'n/a'} keys={keys}"
        )
        if status != 200:
            failures += 1
            if isinstance(payload, dict):
                print(f"  error={payload.get('error')} nextAction={payload.get('nextAction')}")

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
        print(f"application: status={status} fields={visible}")

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
