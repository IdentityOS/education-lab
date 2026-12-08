"""IEL-to-Caliper adapter for TimeBack's ``/caliper/v1p2`` endpoint.

Builds documented Caliper v1.2 ``AssignableEvent`` envelopes for synthetic IEL
learning activity. The module is intentionally strict: it validates entity
types, URNs, required fields, and id uniqueness before an event can be sent.

No credentials, learner emails, or names are handled here. Callers pass a
learner ``sourcedId`` from the publisher-scoped roster.
"""

from __future__ import annotations

import datetime as _dt
import uuid
from dataclasses import dataclass, field

CONTEXT = "http://purl.imsglobal.org/ctx/caliper/v1p2"
DATA_VERSION = "http://purl.imsglobal.org/ctx/caliper/v1p2"
DEFAULT_SENSOR = "https://identityos.github.io/education-lab/caliper/sensor"

# Entity types accepted by POST /caliper/v1p2 (native + TimeBack + Beyond).
SUPPORTED_ENTITY_TYPES = frozenset(
    {
        "Agent",
        "Person",
        "SoftwareApplication",
        "CourseOffering",
        "Entity",
        "DigitalResource",
        "AssignableDigitalResource",
        "Assessment",
        "AssessmentItem",
        "MediaObject",
        "WebPage",
        "Attempt",
        "Response",
        "Score",
        "Session",
        "AggregateMeasure",
        "AggregateMeasureCollection",
        "Observation",
        "SessionRecording",
        "ActivityMetric",
        "ActivityMetricsCollection",
        "TimeSpentMetric",
        "TimeSpentMetricsCollection",
        "TimebackUser",
        "TimebackActivityContext",
        "TimebackActivityMetricsCollection",
        "TimebackTimeSpentMetricsCollection",
    }
)

SESSION_TAGS = frozenset({"urn:tag:auto-attach", "urn:tag:auto-create"})


class CaliperValidationError(ValueError):
    """Raised when an event would violate the documented ingest contract."""


def urn_uuid(value: str) -> str:
    if value.startswith("urn:uuid:"):
        return value
    return f"urn:uuid:{value}"


def _parse_time(value: str) -> _dt.datetime:
    text = value.replace("Z", "+00:00")
    return _dt.datetime.fromisoformat(text)


def _is_iso8601(value: str) -> bool:
    try:
        _parse_time(value)
        return True
    except (TypeError, ValueError):
        return False


def deterministic_id(*parts: str) -> str:
    """Stable urn:uuid so a retry reuses the same entity id."""
    name = "|".join(("iel", *parts))
    return f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, name)}"


@dataclass(frozen=True)
class Lesson:
    id: str
    name: str
    unit_id: str | None = None
    unit_name: str | None = None
    media_type: str = "curriculum/lesson"

    def as_object(self) -> dict:
        obj: dict = {"id": self.id, "type": "AssignableDigitalResource",
                     "mediaType": self.media_type, "name": self.name}
        if self.unit_id:
            obj["isPartOf"] = {
                "id": self.unit_id,
                "type": "AssignableDigitalResource",
                "mediaType": "curriculum/unit",
                "name": self.unit_name or "Unit",
            }
        return obj


@dataclass(frozen=True)
class AssignableEventSpec:
    learner_sourced_id: str
    lesson: Lesson
    app_id: str
    action: str = "Started"
    event_time: str = ""
    session: str = "urn:tag:auto-create"
    attempt_id: str | None = None

    def __post_init__(self) -> None:
        if self.action not in ("Started", "Completed"):
            raise CaliperValidationError("action must be Started or Completed")
        if not self.event_time:
            object.__setattr__(self, "event_time", _now())


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def build_assignable_event(spec: AssignableEventSpec) -> dict:
    actor = urn_uuid(spec.learner_sourced_id)
    app = urn_uuid(spec.app_id)
    event_id = deterministic_id(
        "event", spec.learner_sourced_id, spec.lesson.id, spec.action, spec.session
    )
    attempt_id = spec.attempt_id or deterministic_id(
        "attempt", spec.learner_sourced_id, spec.lesson.id, spec.session
    )

    attempt = {
        "id": urn_uuid(attempt_id),
        "type": "Attempt",
        "assignee": actor,
        "assignable": spec.lesson.id,
        "startedAtTime": spec.event_time,
    }
    if spec.action == "Completed":
        attempt["endedAtTime"] = spec.event_time

    event = {
        "@context": CONTEXT,
        "id": event_id,
        "type": "AssignableEvent",
        "actor": actor,
        "action": spec.action,
        "object": spec.lesson.as_object(),
        "generated": attempt,
        "eventTime": spec.event_time,
        "edApp": app,
        "session": spec.session,
    }
    validate_event(event)
    return event


def build_envelope(events: list[dict], sensor: str = DEFAULT_SENSOR,
                   send_time: str | None = None) -> dict:
    envelope = {
        "sensor": sensor,
        "sendTime": send_time or _now(),
        "dataVersion": DATA_VERSION,
        "data": events,
    }
    validate_envelope(envelope)
    return envelope


# -- validation ------------------------------------------------------------

_REQUIRED_EVENT_FIELDS = ("@context", "id", "type", "actor", "action", "object",
                          "eventTime", "edApp")


def validate_event(event: dict) -> None:
    if not isinstance(event, dict):
        raise CaliperValidationError("event must be an object")
    missing = [key for key in _REQUIRED_EVENT_FIELDS if key not in event]
    if missing:
        raise CaliperValidationError(f"event is missing required fields: {missing}")

    if event["@context"] != CONTEXT:
        raise CaliperValidationError("@context must be the Caliper v1p2 context")
    if event["type"] not in ("AssignableEvent",):
        raise CaliperValidationError(f"unsupported event type: {event['type']}")
    if not str(event["id"]).startswith("urn:uuid:"):
        raise CaliperValidationError("event id must be a urn:uuid")
    if not str(event["actor"]).startswith("urn:uuid:"):
        raise CaliperValidationError("actor must be a urn:uuid")
    if not str(event["edApp"]).startswith("urn:uuid:"):
        raise CaliperValidationError("edApp must be a urn:uuid")
    if not _is_iso8601(str(event["eventTime"])):
        raise CaliperValidationError("eventTime must be ISO 8601")
    if event["action"] not in ("Started", "Completed"):
        raise CaliperValidationError("action must be Started or Completed")

    session = event.get("session")
    if session and session not in SESSION_TAGS and not str(session).startswith("urn:uuid:"):
        raise CaliperValidationError("session must be a tag or urn:uuid")

    obj = event["object"]
    if isinstance(obj, dict):
        if obj.get("type") not in SUPPORTED_ENTITY_TYPES:
            raise CaliperValidationError(f"unsupported object type: {obj.get('type')}")
        if not obj.get("id"):
            raise CaliperValidationError("object is missing id")

    generated = event.get("generated")
    if not isinstance(generated, dict):
        raise CaliperValidationError("generated Attempt is required")
    if generated.get("type") != "Attempt" or "Attempt" not in SUPPORTED_ENTITY_TYPES:
        raise CaliperValidationError("generated must be an Attempt")
    if not str(generated.get("id", "")).startswith("urn:uuid:"):
        raise CaliperValidationError("Attempt id must be a urn:uuid")
    if generated.get("assignee") != event["actor"]:
        raise CaliperValidationError("Attempt assignee must match the actor")
    if event["action"] == "Started" and not generated.get("startedAtTime"):
        raise CaliperValidationError("Started Attempt requires startedAtTime")
    if event["action"] == "Completed" and not generated.get("endedAtTime"):
        raise CaliperValidationError("Completed Attempt requires endedAtTime")

    # Entity ids must be unique across types within the payload.
    ids = [event["id"], generated["id"], event["edApp"]]
    if isinstance(obj, dict) and obj.get("id"):
        ids.append(obj["id"])
    if len(ids) != len(set(ids)):
        raise CaliperValidationError("entity ids must be unique across entity types")


def validate_envelope(envelope: dict) -> None:
    for key in ("sensor", "sendTime", "dataVersion", "data"):
        if key not in envelope:
            raise CaliperValidationError(f"envelope is missing {key!r}")
    if envelope["dataVersion"] != DATA_VERSION:
        raise CaliperValidationError("dataVersion must be the Caliper v1p2 context")
    if not str(envelope["sensor"]).startswith("http"):
        raise CaliperValidationError("sensor must be an http(s) URI")
    if not _is_iso8601(str(envelope["sendTime"])):
        raise CaliperValidationError("sendTime must be ISO 8601")
    if not isinstance(envelope["data"], list) or not envelope["data"]:
        raise CaliperValidationError("data must be a non-empty list")

    seen: dict[str, str] = {}

    def claim(entity_id: str, entity_type: str) -> None:
        if entity_id in seen and seen[entity_id] != entity_type:
            raise CaliperValidationError(
                f"id {entity_id} is reused across entity types"
            )
        seen[entity_id] = entity_type

    for event in envelope["data"]:
        validate_event(event)
        claim(event["id"], event["type"])
        claim(event["generated"]["id"], event["generated"]["type"])
        if isinstance(event.get("object"), dict):
            claim(event["object"]["id"], event["object"]["type"])
