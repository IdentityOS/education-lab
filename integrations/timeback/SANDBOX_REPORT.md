# TimeBack Integration — Sanitized Technical Report

Status: **read-only sandbox integration verified.**
Date: 2026-12-08
Scope: IdentityOS Education Lab (`github.com/IdentityOS/education-lab`)
App: draft, `applicationId` `4711695f-2773-4ba3-b3db-845e65d54611`
Publisher: `acb23e6f-ec54-4672-859b-bcbb77fd626b`

This report contains no secrets, no client IDs, no tokens, and no student or
school identifiers. All data below comes from the TimeBack sandbox, which is
synthetic and per-publisher. Nothing was written to TimeBack to produce it.

---

## 1. Verdict

| Question | Answer | Evidence |
| --- | --- | --- |
| Does OAuth client-credentials work against the sandbox? | **Yes** | token `200`, JWT `exp` = `iat + 3600` |
| Is the token scoped to what was requested? | **Yes** | JWT `scope` claim contains exactly the requested scope |
| Can we read the publisher's synthetic roster? | **Yes** | 3 orgs, 6 courses, 6 classes, 36 users, 36 enrollments |
| Can we read curriculum (CASE)? | **Yes** | `/case/1.1/CFSubjects` → 6 subjects |
| Can we read competencies (competency-track)? | **Scope granted** | `200`, `total=0` learning blocks for this app |
| Can we read Signals insights (XP / engagement / duration / waste)? | **No — scope denied** | token `400 invalid_grant` for `insights.readonly` |
| Can we send Caliper events? | **Scope granted, not exercised** | `events.write` token acquired; `POST` not run (no write authorization) |
| Can we read the Applications API? | **No** | `GET /applications/1.0/{id}` → `403` with roster scope |

The one hard blocker for the full research loop is the **Signals
`insights.readonly` scope**, which is not in the sandbox grant.

---

## 2. Verified environment

| Item | Value |
| --- | --- |
| Sandbox API base | `https://sandbox.platform.timeback.com` |
| Sandbox token endpoint | Cognito, `.../oauth2/token` (supplied at registration) |
| Sandbox LTI issuer | `https://staging.timeback.com` |
| Sandbox JWKS | `https://sandbox.platform.timeback.com/.well-known/jwks.json` |
| Auth method | HTTP Basic (`clientId:clientSecret`) + `grant_type=client_credentials` |
| Token lifetime | 3600 s; client refreshes at 90% |
| Production | draft `lti.readonly` only — no roster, no Caliper |
| LTI launch URL | `https://identityos.github.io/education-lab/lti/launch` (200) |

Verified without credentials earlier: `/rostering/1.0/orgs` → `401`,
`/.well-known/jwks.json` → `200`, `/auth/1.0/token` → `403`.

---

## 3. Synthetic fixture inventory (publisher-scoped)

The sandbox roster is **shared across publishers**. Unfiltered list endpoints
return the whole sandbox catalog (50 orgs, 486 students, 586 users, 99 courses,
99 classes, 583 enrollments). The publisher tenant is isolated by filter:

- users/students: `filter=email~'<publisherId>'`
- org names are prefixed with the publisher name

Publisher-scoped counts (verified):

| Entity | Count | Notes |
| --- | --- | --- |
| Organizations | 3 | 2 `school`, 1 `district`; total 50 in shared catalog |
| Students | 30 | `GET /students` returns the `users` collection |
| Teachers | 6 | `roles` = `teacher` |
| Users | 36 | 30 students + 6 teachers |
| Courses | 6 | |
| Classes | 6 | all `classType: scheduled` |
| Enrollments | 36 | 30 student + 6 teacher |
| Academic sessions | 5 | 1 `schoolYear`, 4 `ext:assessmentWindow` |
| CASE subjects | 6 | `/case/1.1/CFSubjects` |
| Competency learning blocks | 0 | app-scoped; none defined yet |

This matches TimeBack's documented seed (3 orgs / 6 courses / 6 classes /
6 teachers / 30 students / 36 enrollments).

---

## 4. Response structures

OneRoster list envelope:

```json
{ "<collection>": [], "offset": 0, "limit": 100, "total": 36 }
```

Notes that matter for implementation:

- `GET /rostering/1.0/students` returns the **`users`** key, not `students`.
- `GET /rostering/1.0/orgs/{id}` wraps the record: `{ "organization": { ... } }`.
- `limit` is 1–100 (default 10); `total` is the unpaged count.
- `filter` supports `= != ~ > >= < <=`, max 2 predicates, no mixed AND/OR.

Captured top-level field keys (names only):

| Resource | Fields |
| --- | --- |
| org | `children, dateLastModified, identifier, metadata, name, parent, sourcedId, status, type` |
| user | `agents, dateLastModified, email, enabledUser, familyName, givenName, grades, identifier, metadata, middleName, password, phone, preferredFirstName, preferredLastName, preferredMiddleName, primaryOrg, pronouns, resources, roles, sms, sourcedId, status, userIds, userMasterIdentifier, userProfiles, username` |
| course | `courseCode, dateLastModified, grades, isUmbrella, metadata, org, resources, schoolYear, sourcedId, status, subjectCodes, subjects, title` |
| class | `classCode, classType, course, dateLastModified, grades, location, metadata, periods, resources, school, sourcedId, status, subjectCodes, subjects, terms, title` |
| enrollment | `beginDate, class, dateLastModified, endDate, metadata, primary, role, school, sourcedId, status, user` |
| academicSession | `children, dateLastModified, endDate, metadata, parent, schoolYear, sourcedId, startDate, status, title, type` |
| CASE CFSubject | `description, hierarchyCode, identifier, lastChangeDateTime, title, uri` |

The `password` key is present in user payloads but sandbox students have no
login credentials and cannot sign in. Treat it as non-authenticating.

---

## 5. IEL learner identity → TimeBack mapping

| IEL concept | TimeBack entity | Join key |
| --- | --- | --- |
| Learner | OneRoster `user` with role `student` | `sourcedId`; LTI launch `sub` |
| Cohort / site | `org` (`school`, `district`) | `primaryOrg.sourcedId`, `school.sourcedId` |
| Course | `course` | `class.course.sourcedId` |
| Class section | `class` | `school.sourcedId` |
| Membership | `enrollment` | `user.sourcedId` + `class.sourcedId` |
| Term / window | `academicSession` | `class.terms`, session `sourcedId` |
| Curriculum objective | CASE `CFItem` | `CFItem.sourcedId` / `identifier` |
| Competency track | `learningBlock` | `learningAppId` + block `sourcedId` |
| Learning activity | Caliper `AssignableEvent` / `AssessmentEvent` | `actor`, `object`, `edApp` |
| Session | Caliper session | `session` id or `urn:tag:auto-*` |
| XP | Caliper `GradeEvent` with `scoreType: "XP"` | `actor` + `object` |
| Mastery credential | CLR / Open Badges v3 via competency-track | `GradeEvent` on pass |

Proposed rule: use the TimeBack `user.sourcedId` as the canonical learner key and
the LTI `sub` as the runtime identity. Do not mint parallel identity keys; store
the mapping as an external reference, not as a new identity.

---

## 6. Caliper submission mechanism

Endpoint: `POST /caliper/v1p2` (same host as the API), Caliper v1.2 envelope.

Required envelope fields: `sensor`, `sendTime`, `dataVersion`
(`http://purl.imsglobal.org/ctx/caliper/v1p2`), `data[]`.

Required event fields: `@context`, `id`, `type`, `actor`, `action`,
`eventTime`, `object`, `edApp`.

- `actor` = `urn:uuid:{user.sourcedId or LTI sub}`
- `edApp` = `urn:uuid:4711695f-2773-4ba3-b3db-845e65d54611` (exact app UUID)
- `session`: omit or `urn:tag:auto-attach` to attach; `urn:tag:auto-create` to
  mint; or manage explicitly with `SessionEvent` (`LoggedIn` / `LoggedOut` /
  `TimedOut`).
- Entity IDs must be unique across **all** entity types. Reusing an id under a
  different type returns `409`.
- Only documented entity types are accepted; others reject the whole envelope
  with `400`.

Event families in the reference: structured curriculum (`AssignableEvent`),
learning resources, assessments, questions, grading, mastery, XP, and session
events (`LoggedIn`, `LoggedOut`, `TimedOut`).

`GET /caliper/v1p2` returns `403` (no read surface). **No `POST` was sent.**

---

## 7. Analytics availability

TimeBack exposes two distinct analytics paths, and the sandbox grant covers
neither read path:

1. **Signals Insights API** — `/signals/1.0/...`:
   `/users/{id}/insights`, `/users/{id}/sessions`, `/users/{id}/overview`,
   `/sessions/{id}/insights`, `/sessions`, `/insights/types`,
   `/insights/groups`.
   Requires `https://timeback-platform.trilogy.com/signals/scope/insights.readonly`.
   **Denied**: token request returns `400 invalid_grant`.
   This is the surface that exposes `durationInSeconds`,
   `wasteDurationInSeconds`, `wastePercentage`, and session boundaries.

2. **StudyFilm DSS analytics MCP** — SQL over curated views (sessions, XP,
   mastery, assessments, engagement, integrity), 500-row cap, 110 s budget.
   Requires separate access onboarding, not the app OAuth grant.

So: engagement, duration, waste, and session-level insight reads are **not
available** with the current sandbox credentials. XP and mastery are writable
(`events.write`, competency-track/CASE/CLR), but their analytical read-back
needs one of the two paths above.

---

## 8. Capability matrix

| Capability | Status | Requirement |
| --- | --- | --- |
| OAuth client-credentials (sandbox) | **Verified** | granted |
| Roster read (orgs/users/students/courses/classes/enrollments/academicSessions) | **Verified** | `roster.readonly` |
| Demographics read | Available (not exercised) | `roster-demographics.readonly` |
| CASE curriculum read | **Verified** | `case.readonly` |
| Competency-track read | **Verified** (empty) | `competency-track.readonly` |
| Competency-track write (blocks, assignments, assessments) | Authorization required | `competency-track.write` + explicit approval |
| CLR credential/profile read | Scope granted, read surface not confirmed | `credential.readonly`, `profile.readonly` |
| Caliper ingest | Scope granted, not exercised | `events.write` + explicit approval |
| LTI launch | Registered endpoint; not exercised | `lti.readonly`, `lti.createput` |
| Signals insights read | **Blocked** | `insights.readonly` (not granted) |
| StudyFilm DSS analytics | **Blocked** | separate access onboarding |
| Applications API read | **Blocked** | app-scoped token/scope (403 with roster scope) |
| Production roster/Caliper | **Blocked by design** | production is draft `lti.readonly` only |

---

## 9. Approval requests

1. **Signals `insights.readonly`** for the sandbox app — required for
   XP/engagement/duration/waste and session insight reads.
2. **StudyFilm DSS access** — required for SQL-level analytics over sessions,
   XP, mastery, and engagement views.
3. **Explicit authorization to POST Caliper events** to the sandbox for a
   single synthetic learner/session (scope is already granted).
4. **Applications read scope** — only if the integration must self-inspect its
   own registration.
5. **Production scope promotion** — when moving beyond the draft
   `lti.readonly` tier.

---

## 10. Local resilience evidence

`integrations/timeback/tests/test_resilience.py` runs against a localhost mock
only. 11 tests pass:

token cache per scope; refresh after expiry; one 401 refresh/retry; 503
surfaced without retry; 403 not retried; duplicate event detectable; missing
event not recorded; inconsistent pagination detected; inconsistent item shape
detected; malformed JSON surfaced; bad client credentials surfaced.

Run:

```bash
python -m unittest discover -v
```

---

## 11. Reproduce the sandbox checks

Credentials live only in a local 0600 env file, never in Git:

```bash
set -a; . ~/.config/identityos/timeback-education-lab.sandbox.env; set +a
python -m integrations.timeback.check_sandbox \
  --app-id 4711695f-2773-4ba3-b3db-845e65d54611 \
  --publisher-id acb23e6f-ec54-4672-859b-bcbb77fd626b
```

`check_sandbox.py` issues only `GET`s, acquires a token per scope, and reports
`token=DENIED` for ungranted scopes. Output excludes names, emails, and IDs.

---

## 12. Sanitization statement

No client secrets, tokens, claim URLs, student names, emails, or sourcedIds are
included. Counts are aggregate. Field names are schema only. The sandbox is
synthetic and per-publisher; no production or real student data was touched.
