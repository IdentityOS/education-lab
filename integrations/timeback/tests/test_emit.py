"""Tests for the guarded one-shot Caliper emitter. Local mock server only."""

from __future__ import annotations

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from integrations.timeback.client import TimeBackClient
from integrations.timeback.emit import (
    CaliperWriteRefused,
    emit_once,
)
from integrations.timeback.iel_caliper import (
    AssignableEventSpec,
    Lesson,
    build_assignable_event,
    build_envelope,
)

LEARNER = "11111111-1111-4111-8111-111111111111"
APP = "4711695f-2773-4ba3-b3db-845e65d54611"
TIME = "2026-12-08T12:00:00.000Z"


def make_envelope() -> dict:
    lesson = Lesson(id="https://example.test/lessons/l1", name="Lesson 1",
                    unit_id="https://example.test/units/u1", unit_name="Unit 1")
    event = build_assignable_event(
        AssignableEventSpec(learner_sourced_id=LEARNER, lesson=lesson, app_id=APP,
                            action="Started", event_time=TIME)
    )
    return build_envelope([event], sensor="https://example.test/sensor", send_time=TIME)


class State:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.posts: list[dict] = []
        self.status = 202
        self.token_posts = 0


STATE = State()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        return

    def _send(self, status: int, payload: dict | None = None) -> None:
        body = json.dumps(payload or {}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        if self.path == "/oauth2/token":
            with STATE.lock:
                STATE.token_posts += 1
            return self._send(200, {"access_token": "tok", "expires_in": 3600})
        if self.path == "/caliper/v1p2":
            with STATE.lock:
                STATE.posts.append(
                    {"auth": self.headers.get("Authorization"),
                     "content_type": self.headers.get("Content-Type"),
                     "body": json.loads(raw or b"{}")}
                )
                status = STATE.status
            return self._send(status, {} if status == 202 else {"error": "rejected"})
        return self._send(404, {"error": "not_found"})


class EmitTests(unittest.TestCase):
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
        with STATE.lock:
            STATE.posts = []
            STATE.status = 202
            STATE.token_posts = 0
        self.client = TimeBackClient(self.base, "id", "secret",
                                     token_url=self.base + "/oauth2/token")
        self.envelope = make_envelope()

    def test_refuses_without_confirmation_and_sends_nothing(self) -> None:
        with self.assertRaises(CaliperWriteRefused):
            emit_once(self.client, self.envelope, confirm=False)
        with STATE.lock:
            self.assertEqual(STATE.posts, [])

    def test_accepted_202_sends_exactly_one_post(self) -> None:
        result = emit_once(self.client, self.envelope, confirm=True)
        self.assertTrue(result.accepted)
        self.assertEqual(result.status, 202)
        with STATE.lock:
            self.assertEqual(len(STATE.posts), 1)
            post = STATE.posts[0]
        self.assertEqual(post["auth"], "Bearer tok")
        self.assertEqual(post["content_type"], "application/json")
        self.assertEqual(post["body"], self.envelope)

    def test_rejected_status_is_reported_not_hidden(self) -> None:
        with STATE.lock:
            STATE.status = 400
        result = emit_once(self.client, self.envelope, confirm=True)
        self.assertFalse(result.accepted)
        self.assertEqual(result.status, 400)

    def test_401_is_not_retried(self) -> None:
        with STATE.lock:
            STATE.status = 401
        result = emit_once(self.client, self.envelope, confirm=True)
        self.assertFalse(result.accepted)
        self.assertEqual(result.status, 401)
        with STATE.lock:
            # Exactly one write attempt: no duplicate on unauthorized.
            self.assertEqual(len(STATE.posts), 1)

    def test_does_not_leak_credentials_in_record(self) -> None:
        result = emit_once(self.client, self.envelope, confirm=True)
        self.assertEqual(result.as_record(), {"status": 202, "accepted": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)
