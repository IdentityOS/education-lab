"""Regression tests for publisher-scoped roster isolation.

The mock server deliberately contains a second publisher's fixtures and can be
told to ignore filters. The roster layer must never return foreign data and must
never issue an unscoped list request.
"""

from __future__ import annotations

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib import parse

from integrations.timeback.client import TimeBackClient
from integrations.timeback.roster import PublisherRoster, ScopeViolation

PUB = "pub-abc"

SCHOOL_1 = {
    "sourcedId": "school-1", "type": "school", "name": "Tenant School One",
    "parent": {"sourcedId": "district-1", "type": "district"},
}
SCHOOL_2 = {
    "sourcedId": "school-2", "type": "school", "name": "Tenant School Two",
    "parent": {"sourcedId": "district-1", "type": "district"},
}
DISTRICT = {"sourcedId": "district-1", "type": "district", "name": "Tenant District", "parent": None}
FOREIGN_ORG = {
    "sourcedId": "school-foreign", "type": "school", "name": "Foreign School",
    "parent": None,
}
ORGS = {o["sourcedId"]: o for o in (SCHOOL_1, SCHOOL_2, DISTRICT, FOREIGN_ORG)}

USERS = [
    {"sourcedId": "u-s1", "email": f"s1@{PUB}.sandbox", "roles": ["student"],
     "primaryOrg": {"sourcedId": "school-1"}},
    {"sourcedId": "u-s2", "email": f"s2@{PUB}.sandbox", "roles": ["student"],
     "primaryOrg": {"sourcedId": "school-2"}},
    {"sourcedId": "u-t1", "email": f"t1@{PUB}.sandbox", "roles": ["teacher"],
     "primaryOrg": {"sourcedId": "school-1"}},
]
FOREIGN_USER = {"sourcedId": "u-x", "email": "x@pub-foreign.sandbox",
                "roles": ["student"], "primaryOrg": {"sourcedId": "school-foreign"}}

CLASSES = {
    "class-1": {"sourcedId": "class-1", "school": {"sourcedId": "school-1"},
                "course": {"sourcedId": "course-1"}, "terms": []},
    "class-2": {"sourcedId": "class-2", "school": {"sourcedId": "school-2"},
                "course": {"sourcedId": "course-2"}, "terms": []},
}
FOREIGN_CLASS = {"sourcedId": "class-x", "school": {"sourcedId": "school-foreign"},
                 "course": {"sourcedId": "course-x"}, "terms": []}

COURSES = {
    "course-1": {"sourcedId": "course-1", "title": "Tenant Course One"},
    "course-2": {"sourcedId": "course-2", "title": "Tenant Course Two"},
    "course-x": {"sourcedId": "course-x", "title": "Foreign Course"},
}

ENROLLMENTS = [
    {"sourcedId": "e-1", "class": {"sourcedId": "class-1"}, "user": {"sourcedId": "u-s1"}},
    {"sourcedId": "e-2", "class": {"sourcedId": "class-2"}, "user": {"sourcedId": "u-s2"}},
]
FOREIGN_ENROLLMENT = {"sourcedId": "e-x", "class": {"sourcedId": "class-x"},
                      "user": {"sourcedId": "u-x"}}


class State:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.mode = "ok"
        self.requests: list[tuple[str, dict[str, list[str]]]] = []

    def reset(self) -> None:
        with self.lock:
            self.mode = "ok"
            self.requests = []


STATE = State()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        return

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _page(self, key: str, items: list[dict], params: dict[str, list[str]]) -> dict:
        limit = int(params.get("limit", ["100"])[0])
        offset = int(params.get("offset", ["0"])[0])
        return {"key": key, key: items[offset:offset + limit], "offset": offset,
                "limit": limit, "total": len(items)}

    def do_POST(self) -> None:
        if self.path == "/oauth2/token":
            length = int(self.headers.get("Content-Length", "0"))
            self.rfile.read(length)
            return self._send(200, {"access_token": "tok", "expires_in": 3600})
        return self._send(404, {"error": "not_found"})

    def do_GET(self) -> None:
        parsed = parse.urlparse(self.path)
        path = parsed.path
        params = parse.parse_qs(parsed.query)
        with STATE.lock:
            mode = STATE.mode
            STATE.requests.append((path, params))

        if self.headers.get("Authorization") != "Bearer tok":
            return self._send(401, {"error": "invalid_token"})

        if path in ("/rostering/1.0/users", "/rostering/1.0/students"):
            filt = (params.get("filter") or [""])[0]
            key = "users"
            students_only = path.endswith("/students")
            base = [u for u in USERS if not students_only or "student" in u["roles"]]
            if mode == "ignore_filter":
                items = base + [FOREIGN_USER]
            elif f"email~'{PUB}'" in filt:
                items = list(base)
            elif not filt:
                items = base + [FOREIGN_USER]
            else:
                items = []
            return self._send(200, {k: v for k, v in self._page(key, items, params).items() if k != "key"})

        if path.startswith("/rostering/1.0/orgs/"):
            org_id = path.rsplit("/", 1)[-1]
            org = ORGS.get(org_id)
            if not org:
                return self._send(404, {"error": "not_found"})
            return self._send(200, {"organization": org})

        if path == "/rostering/1.0/orgs":
            # A correct client must never reach this shared-catalog list.
            return self._send(200, {k: v for k, v in self._page("orgs", list(ORGS.values()), params).items() if k != "key"})

        if path == "/rostering/1.0/classes":
            filt = (params.get("filter") or [""])[0]
            items = []
            for class_id, item in CLASSES.items():
                if f"school.sourcedId='{item['school']['sourcedId']}'" in filt:
                    items.append(item)
            if mode == "leak_class":
                items = items + [FOREIGN_CLASS]
            if not filt:
                items = list(CLASSES.values()) + [FOREIGN_CLASS]
            return self._send(200, {k: v for k, v in self._page("classes", items, params).items() if k != "key"})

        if path.startswith("/rostering/1.0/courses/"):
            course_id = path.rsplit("/", 1)[-1]
            course = COURSES.get(course_id)
            if not course:
                return self._send(404, {"error": "not_found"})
            return self._send(200, course)

        if path == "/rostering/1.0/courses":
            return self._send(200, {k: v for k, v in self._page("courses", list(COURSES.values()), params).items() if k != "key"})

        if path == "/rostering/1.0/enrollments":
            filt = (params.get("filter") or [""])[0]
            items = [e for e in ENROLLMENTS if f"class.sourcedId='{e['class']['sourcedId']}'" in filt]
            if mode == "leak_enrollment":
                items = items + [FOREIGN_ENROLLMENT]
            if not filt:
                items = ENROLLMENTS + [FOREIGN_ENROLLMENT]
            return self._send(200, {k: v for k, v in self._page("enrollments", items, params).items() if k != "key"})

        if path == "/rostering/1.0/academicSessions":
            return self._send(200, {k: v for k, v in self._page("academicSessions", [], params).items() if k != "key"})

        return self._send(404, {"error": "not_found"})


class RosterScopeTests(unittest.TestCase):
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
        self.client = TimeBackClient(self.base, "id", "secret",
                                     token_url=self.base + "/oauth2/token")
        self.roster = PublisherRoster(self.client, PUB)

    def _mode(self, mode: str) -> None:
        with STATE.lock:
            STATE.mode = mode

    def _paths(self) -> list[str]:
        with STATE.lock:
            return [p for p, _ in STATE.requests]

    def test_users_always_filtered(self) -> None:
        self.assertEqual(len(self.roster.users()), 3)
        self.assertEqual(len(self.roster.teachers()), 1)
        user_requests = [(p, q) for p, q in STATE.requests if p == "/rostering/1.0/users"]
        self.assertTrue(user_requests)
        for _, params in user_requests:
            self.assertIn("filter", params)
            self.assertIn(f"email~'{PUB}'", params["filter"][0])

    def test_students_always_filtered(self) -> None:
        self.assertEqual(len(self.roster.students()), 2)
        reqs = [(p, q) for p, q in STATE.requests if p == "/rostering/1.0/students"]
        self.assertTrue(reqs)
        for _, params in reqs:
            self.assertIn(f"email~'{PUB}'", params["filter"][0])

    def test_foreign_user_is_rejected(self) -> None:
        self._mode("ignore_filter")
        with self.assertRaises(ScopeViolation):
            self.roster.users()
        with self.assertRaises(ScopeViolation):
            self.roster.students()

    def test_orgs_derived_without_catalog_listing(self) -> None:
        ids = {o["sourcedId"] for o in self.roster.orgs()}
        self.assertEqual(ids, {"school-1", "school-2", "district-1"})
        self.assertNotIn("/rostering/1.0/orgs", self._paths())

    def test_classes_scoped_by_school(self) -> None:
        ids = {c["sourcedId"] for c in self.roster.classes()}
        self.assertEqual(ids, {"class-1", "class-2"})
        class_requests = [(p, q) for p, q in STATE.requests if p == "/rostering/1.0/classes"]
        self.assertTrue(class_requests)
        for _, params in class_requests:
            self.assertIn("filter", params)
            self.assertIn("school.sourcedId", params["filter"][0])

    def test_foreign_class_is_rejected(self) -> None:
        self._mode("leak_class")
        with self.assertRaises(ScopeViolation):
            self.roster.classes()

    def test_courses_fetched_by_id_only(self) -> None:
        ids = {c["sourcedId"] for c in self.roster.courses()}
        self.assertEqual(ids, {"course-1", "course-2"})
        self.assertNotIn("/rostering/1.0/courses", self._paths())

    def test_enrollments_scoped_by_class(self) -> None:
        ids = {e["sourcedId"] for e in self.roster.enrollments()}
        self.assertEqual(ids, {"e-1", "e-2"})
        reqs = [(p, q) for p, q in STATE.requests if p == "/rostering/1.0/enrollments"]
        self.assertTrue(reqs)
        for _, params in reqs:
            self.assertIn("class.sourcedId", params["filter"][0])

    def test_foreign_enrollment_is_rejected(self) -> None:
        self._mode("leak_enrollment")
        with self.assertRaises(ScopeViolation):
            self.roster.enrollments()

    def test_academic_sessions_not_listed_globally(self) -> None:
        self.assertEqual(self.roster.academic_sessions(), [])
        self.assertNotIn("/rostering/1.0/academicSessions", self._paths())

    def test_summary_issues_only_scoped_requests(self) -> None:
        summary = self.roster.summary()
        self.assertEqual(summary, {"orgs": 3, "users": 3, "students": 2, "teachers": 1,
                                   "classes": 2, "courses": 2, "enrollments": 2,
                                   "academicSessions": 0})
        for path, params in STATE.requests:
            if path in ("/rostering/1.0/users", "/rostering/1.0/students"):
                self.assertIn(f"email~'{PUB}'", params["filter"][0])
            elif path == "/rostering/1.0/classes":
                self.assertIn("school.sourcedId", params["filter"][0])
            elif path == "/rostering/1.0/enrollments":
                self.assertIn("class.sourcedId", params["filter"][0])
            elif path in ("/rostering/1.0/orgs", "/rostering/1.0/courses",
                          "/rostering/1.0/classes", "/rostering/1.0/enrollments",
                          "/rostering/1.0/academicSessions"):
                self.fail(f"unscoped list request issued: {path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
