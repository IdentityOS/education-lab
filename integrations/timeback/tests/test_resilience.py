"""Localhost-only resilience tests for the TimeBack integration client.

These tests use a synthetic HTTP server. They never contact TimeBack, never use
real credentials, and never contain student or school data.
"""

from __future__ import annotations

import base64
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from integrations.timeback.client import TimeBackClient, TimeBackError

ROSTER_SCOPE = "https://purl.imsglobal.org/spec/or/v1p2/scope/roster.readonly"
CALIPER_SCOPE = "https://purl.imsglobal.org/spec/caliper/v1p2/scope/events.write"

CLIENT_ID = "test-client-id"
CLIENT_SECRET = "test-client-secret"


class MockState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.token_calls = 0
        self.token_value = "token-v1"
        self.expires_in = 100
        self.mode = "ok"
        self.event_counts: dict[str, int] = {}
        self.requests = 0
        self.clock = 1000.0

    def reset(self) -> None:
        with self.lock:
            self.token_calls = 0
            self.token_value = "token-v1"
            self.expires_in = 100
            self.mode = "ok"
            self.event_counts = {}
            self.requests = 0
            self.clock = 1000.0


STATE = MockState()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # keep test output clean
        return

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return None
        raw = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "")
        if content_type.startswith("application/x-www-form-urlencoded"):
            from urllib import parse

            return {k: v[0] for k, v in parse.parse_qs(raw.decode("utf-8")).items()}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {"_raw": raw.decode("utf-8", "replace")}

    def _send(self, status: int, payload: dict | None = None) -> None:
        body = json.dumps(payload or {}).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authenticated(self) -> bool:
        with STATE.lock:
            expected = f"Bearer {STATE.token_value}"
        return self.headers.get("Authorization") == expected

    def do_POST(self) -> None:
        with STATE.lock:
            mode = STATE.mode
        if self.path == "/oauth2/token":
            with STATE.lock:
                STATE.token_calls += 1
            expected = "Basic " + base64.b64encode(
                f"{CLIENT_ID}:{CLIENT_SECRET}".encode()
            ).decode()
            if self.headers.get("Authorization") != expected:
                return self._send(401, {"error": "invalid_client"})
            form = self._body() or {}
            if form.get("grant_type") != "client_credentials":
                return self._send(400, {"error": "unsupported_grant_type"})
            with STATE.lock:
                return self._send(
                    200,
                    {
                        "access_token": STATE.token_value,
                        "expires_in": STATE.expires_in,
                        "token_type": "Bearer",
                        "scope": form.get("scope", ""),
                    },
                )

        if self.path == "/caliper/v1p2":
            if mode == "unavailable":
                return self._send(503, {"error": "service_unavailable"})
            if not self._authenticated():
                return self._send(401, {"error": "invalid_token"})
            body = self._body() or {}
            results = []
            for event in body.get("data", []):
                event_id = event.get("id")
                with STATE.lock:
                    STATE.event_counts[event_id] = STATE.event_counts.get(event_id, 0) + 1
                    results.append({"id": event_id, "count": STATE.event_counts[event_id]})
            return self._send(202, {"status": "accepted", "results": results})

        return self._send(404, {"error": "not_found"})

    def do_GET(self) -> None:
        with STATE.lock:
            mode = STATE.mode
            STATE.requests += 1
        if mode == "unavailable":
            return self._send(503, {"error": "service_unavailable"})
        if mode == "malformed":
            body = b"{not-json"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if not self._authenticated():
            return self._send(401, {"error": "invalid_token"})
        if mode == "forbidden":
            return self._send(403, {"error": "insufficient_scope"})

        if self.path.startswith("/rostering/1.0/students"):
            if mode == "inconsistent":
                return self._send(
                    200,
                    {
                        "users": [
                            {"sourcedId": "s1"},
                            {"sourcedId": "s2"},
                            {"sourcedId": "s3"},
                        ],
                        "offset": 0,
                        "limit": 10,
                        "total": 1,
                    },
                )
            return self._send(
                200,
                {
                    "users": [{"sourcedId": "s1"}, {"sourcedId": "s2"}],
                    "offset": 0,
                    "limit": 10,
                    "total": 2,
                },
            )
        if self.path.startswith("/rostering/1.0/orgs"):
            if mode == "inconsistent":
                return self._send(200, {"orgs": [{"name": "missing sourcedId"}]})
            return self._send(
                200,
                {
                    "orgs": [
                        {
                            "sourcedId": "org-1",
                            "name": "Synthetic School",
                            "type": "school",
                        }
                    ],
                    "offset": 0,
                    "limit": 10,
                    "total": 1,
                },
            )
        if self.path.startswith("/applications/1.0/"):
            return self._send(200, {"sourcedId": "app-1", "status": "draft"})
        return self._send(404, {"error": "not_found"})


def page_problems(payload: dict, key: str) -> list[str]:
    """Return contract violations for a OneRoster page envelope."""
    items = payload.get(key)
    total = payload.get("total")
    offset = payload.get("offset", 0)
    limit = payload.get("limit")
    problems: list[str] = []
    if not isinstance(items, list):
        problems.append(f"missing list field {key!r}")
        return problems
    if not isinstance(total, int):
        problems.append("missing integer total")
        return problems
    if isinstance(offset, int) and offset + len(items) > total:
        problems.append(f"offset+len={offset + len(items)} exceeds total={total}")
    if isinstance(limit, int) and len(items) < limit and isinstance(offset, int):
        if offset + len(items) < total:
            problems.append(
                f"short page (len={len(items)}, limit={limit}) but total={total} remains"
            )
    return problems


class ResilienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self) -> None:
        STATE.reset()
        self.client = TimeBackClient(
            self.base,
            CLIENT_ID,
            CLIENT_SECRET,
            token_url=self.base + "/oauth2/token",
            clock=lambda: STATE.clock,
        )

    def test_token_cached_per_scope(self) -> None:
        self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.client.get("/rostering/1.0/orgs", [ROSTER_SCOPE])
        with STATE.lock:
            self.assertEqual(STATE.token_calls, 1)

    def test_token_refreshes_after_expiry(self) -> None:
        self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        STATE.clock += 91  # tokens live 100s, client refreshes at 90s
        self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        with STATE.lock:
            self.assertEqual(STATE.token_calls, 2)

    def test_401_refreshes_and_retries_once(self) -> None:
        self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        with STATE.lock:
            STATE.token_value = "token-v2"  # invalidate the cached token server-side
        status, payload = self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(status, 200)
        self.assertIn("users", payload)
        with STATE.lock:
            self.assertEqual(STATE.token_calls, 2)

    def test_service_unavailable_surfaces_without_retry(self) -> None:
        with STATE.lock:
            STATE.mode = "unavailable"
        status, payload = self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(status, 503)
        self.assertEqual(payload.get("error"), "service_unavailable")
        with STATE.lock:
            self.assertEqual(STATE.requests, 1)

    def test_insufficient_scope_is_not_retried(self) -> None:
        with STATE.lock:
            STATE.mode = "forbidden"
        status, payload = self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(status, 403)
        self.assertEqual(payload.get("error"), "insufficient_scope")

    def test_duplicate_event_is_detectable(self) -> None:
        event_id = "urn:uuid:event-duplicate"
        envelope = {
            "sensor": "https://identityos.example/sensor",
            "sendTime": "2026-01-01T00:00:00Z",
            "dataVersion": "http://purl.imsglobal.org/ctx/caliper/v1p2",
            "data": [
                {
                    "@context": "http://purl.imsglobal.org/ctx/caliper/v1p2",
                    "id": event_id,
                    "type": "SessionEvent",
                    "actor": "urn:uuid:actor",
                    "action": "LoggedIn",
                    "eventTime": "2026-01-01T00:00:00Z",
                    "object": "urn:uuid:object",
                }
            ],
        }
        first_status, first = self.client.request(
            "POST", "/caliper/v1p2", [CALIPER_SCOPE], json_body=envelope
        )
        second_status, second = self.client.request(
            "POST", "/caliper/v1p2", [CALIPER_SCOPE], json_body=envelope
        )
        self.assertEqual((first_status, second_status), (202, 202))
        self.assertEqual(first["results"][0]["count"], 1)
        self.assertEqual(second["results"][0]["count"], 2)

    def test_missing_event_is_not_recorded(self) -> None:
        with STATE.lock:
            self.assertNotIn("urn:uuid:never-sent", STATE.event_counts)

    def test_inconsistent_pagination_is_detected(self) -> None:
        with STATE.lock:
            STATE.mode = "inconsistent"
        status, payload = self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(status, 200)
        self.assertTrue(page_problems(payload, "users"))

    def test_inconsistent_item_shape_is_detected(self) -> None:
        with STATE.lock:
            STATE.mode = "inconsistent"
        status, payload = self.client.get("/rostering/1.0/orgs", [ROSTER_SCOPE])
        self.assertEqual(status, 200)
        self.assertFalse(all("sourcedId" in org for org in payload.get("orgs", [])))

    def test_malformed_json_surfaces_error(self) -> None:
        with STATE.lock:
            STATE.mode = "malformed"
        with self.assertRaises(TimeBackError) as ctx:
            self.client.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(ctx.exception.payload.get("error"), "invalid_json")

    def test_token_endpoint_failure_surfaces(self) -> None:
        bad = TimeBackClient(
            self.base,
            CLIENT_ID,
            "wrong-secret",
            token_url=self.base + "/oauth2/token",
            clock=lambda: STATE.clock,
        )
        with self.assertRaises(TimeBackError) as ctx:
            bad.get("/rostering/1.0/students", [ROSTER_SCOPE])
        self.assertEqual(ctx.exception.status, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
