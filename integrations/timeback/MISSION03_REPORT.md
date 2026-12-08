# TimeBack Mission 3 — Experimental Research Integration

Status: **single synthetic event ingested; post-ingest analytics blocked by scope.**
Date: 2026-12-08
Scope: IdentityOS Education Lab (`github.com/IdentityOS/education-lab`)
App: draft, `applicationId` `4711695f-2773-4ba3-b3db-845e65d54611`
Publisher: `acb23e6f-ec54-4672-859b-bcbb77fd626b`

This document contains no secrets, no client IDs, no tokens, and no student
names, emails, or sourcedIds. The one event identifier below is a `urn:uuid`
that does not encode a learner id. All activity targets the synthetic TimeBack
sandbox tenant provisioned for this publisher.

---

## 1. What was verified this mission

| Step | Result | Evidence |
| --- | --- | --- |
| Publisher-scoped roster isolation | **Enforced in code** | 11 localhost regression tests; real sandbox returns 36 users / 30 students, all carrying the publisher id |
| Scope-request workflow | **Blocked** | `devplatform_request_scope` returns "not yet implemented" |
| Sandbox Caliper enablement | **Enabled, inferred from ingest** | exactly one `POST /caliper/v1p2` → `202 Accepted` |
| Single synthetic event | **Accepted** | event `urn:uuid:bc97ef50-8dc9-505e-814c-4b10eace8ad7` |
| Post-ingest processing verified | **No** | no read surface: Signals denied, Caliper GET 403, `list_events` stub |
| Experiment design | **Written, not executed** | `EXPERIMENT_DESIGN.md` |

## 2. Publisher-scoped isolation

The sandbox roster is shared across publishers: an unscoped query returns the
whole sandbox catalog. `roster.py` makes scoping structural rather than
advisory.

- users/students are always queried with `filter=email~'<publisherId>'`;
- organizations are reached only by id from our own users, plus ancestors;
- classes are queried only by `school.sourcedId` for a tenant organization;
- enrollments are queried only by `class.sourcedId` for a tenant class;
- courses are fetched only by id derived from tenant classes;
- academic sessions are derived only from tenant class `terms`; the layer never
  lists the shared session catalog.

Every returned item is re-checked. If the server ignores a filter and returns a
foreign item, `ScopeViolation` is raised instead of returning it.

Verified against the live sandbox (read-only):

```text
orgs 3 | users 36 | students 30 | teachers 6 | classes 6
courses 6 | enrollments 36 | tenant-referenced academicSessions 0
```

The shared catalog contains 50 orgs, 486 students, 99 classes and 583
enrollments. The isolation layer never enumerates those. Note: the sandbox
exposes 5 academic sessions in the shared catalog, but the seed's tenant classes
carry no `terms` references, so the isolation layer returns 0 rather than
falling back to the shared list. That is a deliberate, conservative choice.

The mock suite includes a hostile server that ignores a present filter and
returns a second publisher's fixtures; the layer is required to raise
`ScopeViolation` in every such case.

## 3. Caliper ingestion

There is no read-side enablement endpoint. `devplatform_list_events` is a
documented stub, and `GET /caliper/v1p2` returns `403` even with
`events.readonly`. The only available enablement signal is the response to a
valid event.

Exactly one event was sent, using the documented contract:

- type `AssignableEvent`, action `Started`
- `actor` = one tenant learner's roster `sourcedId` (platform id)
- `object` = `AssignableDigitalResource`, `mediaType: curriculum/lesson`
- `generated` = `Attempt` with `startedAtTime`
- `edApp` = `urn:uuid:4711695f-2773-4ba3-b3db-845e65d54611`
- `session` = `urn:tag:auto-create` (mints a session on the first event)
- envelope `dataVersion` = `http://purl.imsglobal.org/ctx/caliper/v1p2`
- the client's 401 retry was disabled, so one logical emission = one POST

Observed result:

```text
POST /caliper/v1p2 -> 202 Accepted (empty body)
event id: urn:uuid:bc97ef50-8dc9-505e-814c-4b10eace8ad7
event time: 2026-12-08T15:42:29.000Z
```

A `202` proves the ingest boundary accepted the envelope. It does **not** prove
that any downstream insight was computed. The sanitized local record is stored
at `~/.config/identityos/timeback-synthetic-event.json` (mode `0600`), outside
Git.

`urn:tag:auto-create` gives the minted session
`startedAtTime == endedAtTime == eventTime`, so a single event yields a
zero-duration session by construction. Meaningful duration requires a second
boundary (a `Completed` event, a `LoggedOut`, or a heartbeat), which this
mission was not authorized to send.

## 4. Why processing could not be verified

| Interface | Result |
| --- | --- |
| Signals `insights.readonly` | token `400 invalid_grant` (scope not granted) |
| `GET /caliper/v1p2` (with `events.readonly`) | `403` |
| `devplatform_list_events` | "not yet implemented" |
| Signals sessions/insights endpoints | need the denied insight scope |

So the event was accepted, but the platform's analytical output for it cannot be
read with the current grant. This is a **permission blocker**, not a failure of
the event.

## 5. Scope request

The authenticated MCP exposes `devplatform_request_scope`, but it returns
"not yet implemented" and points at a tracking issue. The documented alternative
is the human support channel in *Getting access*. No request was submitted,
because no authorized programmatic workflow exists and the docs state expanded
scopes are reviewed by support. This is recorded as the specific blocker rather
than simulated as a submission.

The failed call and its stub response are the evidence; no request id exists.

## 6. Capability matrix

| Capability | Status |
| --- | --- |
| Publisher-scoped roster read | **Verified** |
| CASE curriculum read | **Verified** (6 subjects, prior mission) |
| Caliper event ingest | **Verified** (`202` for one event) |
| Post-ingest session analytics | **Blocked** (Signals scope) |
| Event read-back / audit | **Blocked** (`list_events` stub, GET 403) |
| Scope expansion | **Blocked** (`request_scope` stub) |
| StudyFilm DSS | Not requested (out of scope this mission) |
| Production roster/Caliper | Not attempted (sandbox only) |

## 7. Local evidence

```text
python -m unittest discover -v   -> 39 tests OK
```

The suite covers the existing resilience tests plus:

- `test_roster_scope.py` — 11 tests: filters always applied, no catalog
  listing, cross-publisher items rejected for users, classes, and enrollments.
- `test_iel_caliper.py` — 12 tests: schema, URNs, deterministic ids, required
  timing, cross-type id uniqueness, no PII fields.
- `test_emit.py` — 5 tests: refuses without confirmation, exactly one POST on
  success, reports rejection, does not retry a 401, record has no secrets.

No test makes an external request; mock servers bind `127.0.0.1`.

## 8. What this does and does not show

It shows that the IEL adapter can build a contract-valid Caliper event for a
learner in its own publisher tenant and that the sandbox accepts it. It does not
show that any learning metric was derived from it, and it says nothing about
psychological or educational validity. API interoperability is not measurement
validity.
