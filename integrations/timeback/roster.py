"""Publisher-scoped OneRoster access with client-side isolation guards.

The TimeBack sandbox roster is shared across publishers. A query without a
publisher filter returns every publisher's synthetic fixtures. This module makes
publisher scoping structural:

* users/students are always queried with ``filter=email~'<publisherId>'``;
* organizations are reached only by id from our users, plus their ancestors;
* classes are queried only by ``school.sourcedId`` for a tenant organization;
* enrollments are queried only by ``class.sourcedId`` for a tenant class;
* courses are fetched only by id derived from tenant classes.

Every returned item is re-checked against the tenant. If the server ignores a
filter and returns a foreign item, ``ScopeViolation`` is raised instead of
silently returning it. No method lists the shared catalog.
"""

from __future__ import annotations

from urllib import parse

from integrations.timeback.client import TimeBackClient, TimeBackError

ROSTER_SCOPE = "https://purl.imsglobal.org/spec/or/v1p2/scope/roster.readonly"


class ScopeViolation(RuntimeError):
    """Raised when a roster response contains data outside the publisher tenant."""

    def __init__(self, message: str, item: dict | None = None):
        self.item = item
        super().__init__(message)


def _sid(value) -> str | None:
    if isinstance(value, dict):
        return value.get("sourcedId")
    return value


def _roles(user: dict) -> list[str]:
    roles = []
    for role in user.get("roles") or []:
        if isinstance(role, str):
            roles.append(role)
        elif isinstance(role, dict):
            name = role.get("role") or role.get("type")
            if name:
                roles.append(name)
    return roles


class PublisherRoster:
    """Read-only roster view constrained to a single Publisher."""

    def __init__(
        self,
        client: TimeBackClient,
        publisher_id: str,
        scope: str = ROSTER_SCOPE,
        page_size: int = 100,
    ):
        if not publisher_id:
            raise ValueError("publisher_id is required")
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        self.client = client
        self.publisher_id = publisher_id
        self.scope = scope
        self.page_size = page_size
        self._cache: dict[str, object] = {}
        self._org_cache: dict[str, dict] = {}

    # -- transport ---------------------------------------------------------

    def _get(self, path: str, params: dict[str, str]) -> dict:
        query = parse.urlencode(params)
        url = f"{path}?{query}" if query else path
        status, payload = self.client.get(url, [self.scope])
        if status != 200:
            raise TimeBackError(status, payload)
        if not isinstance(payload, dict):
            raise TimeBackError(status, {"error": "invalid_payload"})
        return payload

    def _paginate(self, path: str, key: str, params: dict[str, str]) -> list[dict]:
        items: list[dict] = []
        offset = 0
        while True:
            page = self._get(
                path, {**params, "limit": str(self.page_size), "offset": str(offset)}
            )
            batch = page.get(key)
            if not isinstance(batch, list):
                raise ScopeViolation(f"{path} is missing the {key!r} collection")
            items.extend(batch)
            total = page.get("total")
            offset += len(batch)
            if not batch or not isinstance(total, int) or offset >= total:
                break
        return items

    # -- guards ------------------------------------------------------------

    def _assert_publisher_user(self, user: dict) -> None:
        email = str(user.get("email") or "").lower()
        if self.publisher_id.lower() not in email:
            raise ScopeViolation(
                "user does not carry the publisher id in its email", user
            )

    # -- users -------------------------------------------------------------

    def users(self, role: str | None = None) -> list[dict]:
        cache_key = f"users:{role or '*'}"
        if cache_key in self._cache:
            return list(self._cache[cache_key])

        raw = self._paginate(
            "/rostering/1.0/users",
            "users",
            {"filter": f"email~'{self.publisher_id}'"},
        )
        for user in raw:
            self._assert_publisher_user(user)
        if role is not None:
            raw = [user for user in raw if role in _roles(user)]

        if role is None:
            self._cache["users:*"] = list(raw)
        self._cache[cache_key] = list(raw)
        return list(raw)

    def students(self) -> list[dict]:
        if "students" in self._cache:
            return list(self._cache["students"])
        raw = self._paginate(
            "/rostering/1.0/students",
            "users",  # OneRoster returns students under the users key
            {"filter": f"email~'{self.publisher_id}'"},
        )
        for user in raw:
            self._assert_publisher_user(user)
        self._cache["students"] = list(raw)
        return list(raw)

    def teachers(self) -> list[dict]:
        return self.users(role="teacher")

    def learner(self) -> dict:
        """Return one tenant learner with no email or name fields."""
        candidates = [u for u in self.students() if "student" in _roles(u)] or self.students()
        if not candidates:
            raise ScopeViolation("publisher tenant has no students")
        user = candidates[0]
        return {
            "sourcedId": _sid(user),
            "primaryOrg": _sid(user.get("primaryOrg")),
            "roles": _roles(user),
        }

    # -- organizations -----------------------------------------------------

    def _fetch_org(self, org_id: str) -> dict:
        if org_id in self._org_cache:
            return self._org_cache[org_id]
        page = self._get(f"/rostering/1.0/orgs/{org_id}", {})
        org = page.get("organization")
        if not isinstance(org, dict):
            raise ScopeViolation(f"organization {org_id} has no organization object")
        if _sid(org) != org_id:
            raise ScopeViolation("organization response does not match the requested id", org)
        self._org_cache[org_id] = org
        return org

    def orgs(self) -> list[dict]:
        if "orgs" in self._cache:
            return list(self._cache["orgs"])

        referenced = {
            _sid(user.get("primaryOrg"))
            for user in self.users()
            if _sid(user.get("primaryOrg"))
        }
        result: dict[str, dict] = {}
        queue = list(referenced)
        while queue:
            org_id = queue.pop()
            if org_id in result:
                continue
            org = self._fetch_org(org_id)
            result[org_id] = org
            parent = _sid(org.get("parent"))
            if parent and parent not in result:
                queue.append(parent)

        self._cache["orgs"] = list(result.values())
        return list(result.values())

    # -- classes -----------------------------------------------------------

    def classes(self) -> list[dict]:
        if "classes" in self._cache:
            return list(self._cache["classes"])

        org_ids = {_sid(org) for org in self.orgs() if _sid(org)}
        classes: dict[str, dict] = {}
        for org_id in sorted(org_ids):
            batch = self._paginate(
                "/rostering/1.0/classes",
                "classes",
                {"filter": f"school.sourcedId='{org_id}'"},
            )
            for item in batch:
                school = _sid(item.get("school"))
                if school not in org_ids:
                    raise ScopeViolation("class belongs to a non-tenant school", item)
                classes[_sid(item)] = item

        self._cache["classes"] = list(classes.values())
        return list(classes.values())

    # -- courses -----------------------------------------------------------

    def courses(self) -> list[dict]:
        if "courses" in self._cache:
            return list(self._cache["courses"])

        course_ids = {
            _sid(item.get("course"))
            for item in self.classes()
            if _sid(item.get("course"))
        }
        courses: dict[str, dict] = {}
        for course_id in sorted(course_ids):
            page = self._get(f"/rostering/1.0/courses/{course_id}", {})
            course = page.get("course", page)
            if not isinstance(course, dict) or _sid(course) != course_id:
                raise ScopeViolation("course response does not match the requested id", page)
            courses[course_id] = course

        self._cache["courses"] = list(courses.values())
        return list(courses.values())

    # -- enrollments -------------------------------------------------------

    def enrollments(self) -> list[dict]:
        if "enrollments" in self._cache:
            return list(self._cache["enrollments"])

        class_ids = {_sid(item) for item in self.classes() if _sid(item)}
        learner_ids = {_sid(user) for user in self.users() if _sid(user)}
        enrollments: dict[str, dict] = {}
        for class_id in sorted(class_ids):
            batch = self._paginate(
                "/rostering/1.0/enrollments",
                "enrollments",
                {"filter": f"class.sourcedId='{class_id}'"},
            )
            for item in batch:
                if _sid(item.get("class")) not in class_ids:
                    raise ScopeViolation("enrollment belongs to a non-tenant class", item)
                user_id = _sid(item.get("user"))
                if user_id and user_id not in learner_ids:
                    raise ScopeViolation("enrollment belongs to a non-tenant user", item)
                enrollments[_sid(item)] = item

        self._cache["enrollments"] = list(enrollments.values())
        return list(enrollments.values())

    # -- academic sessions -------------------------------------------------

    def academic_sessions(self) -> list[dict]:
        """Return only sessions referenced by tenant classes' terms.

        No tenant class references a term in the current seed, so this returns
        an empty list rather than listing the shared session catalog.
        """
        if "academic_sessions" in self._cache:
            return list(self._cache["academic_sessions"])

        term_ids = set()
        for item in self.classes():
            for term in item.get("terms") or []:
                term_id = _sid(term)
                if term_id:
                    term_ids.add(term_id)

        sessions: list[dict] = []
        for term_id in sorted(term_ids):
            page = self._get(f"/rostering/1.0/academicSessions/{term_id}", {})
            session = page.get("academicSession", page)
            if not isinstance(session, dict) or _sid(session) != term_id:
                raise ScopeViolation("session response does not match the requested id", page)
            sessions.append(session)

        self._cache["academic_sessions"] = sessions
        return list(sessions)

    # -- summary -----------------------------------------------------------

    def summary(self) -> dict[str, int]:
        return {
            "orgs": len(self.orgs()),
            "users": len(self.users()),
            "students": len(self.students()),
            "teachers": len(self.teachers()),
            "classes": len(self.classes()),
            "courses": len(self.courses()),
            "enrollments": len(self.enrollments()),
            "academicSessions": len(self.academic_sessions()),
        }
