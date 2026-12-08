"""Unit tests for the IEL-to-Caliper adapter. No network, no real data."""

from __future__ import annotations

import json
import pathlib
import unittest

from integrations.timeback.iel_caliper import (
    CONTEXT,
    DATA_VERSION,
    AssignableEventSpec,
    CaliperValidationError,
    Lesson,
    build_assignable_event,
    build_envelope,
    deterministic_id,
    urn_uuid,
    validate_envelope,
    validate_event,
)

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
LEARNER = "11111111-1111-4111-8111-111111111111"
EVENT_TIME = "2026-12-08T12:00:00.000Z"


def load_fixture() -> dict:
    return json.loads((FIXTURES / "iel_lessons.json").read_text())


def make_lesson(fixture: dict) -> Lesson:
    lesson = fixture["lesson"]
    return Lesson(
        id=lesson["id"],
        name=lesson["name"],
        unit_id=lesson["unit_id"],
        unit_name=lesson["unit_name"],
    )


def make_spec(action: str = "Started") -> AssignableEventSpec:
    fixture = load_fixture()
    return AssignableEventSpec(
        learner_sourced_id=LEARNER,
        lesson=make_lesson(fixture),
        app_id=fixture["app_id"],
        action=action,
        event_time=EVENT_TIME,
    )


class AdapterTests(unittest.TestCase):
    def test_build_started_event_is_valid(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        validate_event(event)
        self.assertEqual(event["type"], "AssignableEvent")
        self.assertEqual(event["action"], "Started")
        self.assertEqual(event["actor"], urn_uuid(LEARNER))
        self.assertEqual(event["object"]["type"], "AssignableDigitalResource")
        self.assertEqual(event["object"]["mediaType"], "curriculum/lesson")
        self.assertIn("isPartOf", event["object"])
        self.assertEqual(event["session"], "urn:tag:auto-create")
        self.assertTrue(event["generated"]["startedAtTime"])
        self.assertNotIn("endedAtTime", event["generated"])

    def test_build_completed_event_includes_end_time(self) -> None:
        event = build_assignable_event(make_spec("Completed"))
        self.assertEqual(event["action"], "Completed")
        self.assertEqual(event["generated"]["endedAtTime"], EVENT_TIME)

    def test_ids_are_deterministic(self) -> None:
        first = build_assignable_event(make_spec("Started"))
        second = build_assignable_event(make_spec("Started"))
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["generated"]["id"], second["generated"]["id"])
        self.assertEqual(first["id"], deterministic_id("event", LEARNER,
                                                       first["object"]["id"], "Started",
                                                       "urn:tag:auto-create"))

    def test_envelope_is_valid(self) -> None:
        fixture = load_fixture()
        envelope = build_envelope([build_assignable_event(make_spec("Started"))],
                                  sensor=fixture["sensor"], send_time=EVENT_TIME)
        validate_envelope(envelope)
        self.assertEqual(envelope["dataVersion"], DATA_VERSION)
        self.assertEqual(len(envelope["data"]), 1)
        self.assertEqual(envelope["sensor"], fixture["sensor"])

    def test_fixture_scenarios_share_held_constant_fields(self) -> None:
        fixture = load_fixture()
        self.assertEqual(len(fixture["scenarios"]), 3)
        events = [build_assignable_event(make_spec("Started")) for _ in fixture["scenarios"]]
        for event in events:
            self.assertEqual(event["object"]["id"], fixture["lesson"]["id"])
            self.assertEqual(event["edApp"], urn_uuid(fixture["app_id"]))
            self.assertEqual(event["session"], "urn:tag:auto-create")

    def test_rejects_unsupported_object_type(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        event["object"]["type"] = "TotallyMadeUpEntity"
        with self.assertRaises(CaliperValidationError):
            validate_event(event)

    def test_rejects_non_urn_actor(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        event["actor"] = "student-1"
        with self.assertRaises(CaliperValidationError):
            validate_event(event)

    def test_rejects_missing_started_time(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        event["generated"].pop("startedAtTime")
        with self.assertRaises(CaliperValidationError):
            validate_event(event)

    def test_rejects_duplicate_id_across_entity_types(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        event["object"]["id"] = event["generated"]["id"]
        with self.assertRaises(CaliperValidationError):
            validate_event(event)

    def test_envelope_rejects_cross_event_id_reuse(self) -> None:
        first = build_assignable_event(make_spec("Started"))
        second = build_assignable_event(make_spec("Completed"))
        second["id"] = first["generated"]["id"]  # AssignableEvent id == Attempt id
        with self.assertRaises(CaliperValidationError):
            validate_envelope({"sensor": "https://example.test/sensor",
                               "sendTime": EVENT_TIME, "dataVersion": DATA_VERSION,
                               "data": [first, second]})

    def test_event_contains_no_pii_fields(self) -> None:
        blob = json.dumps(build_assignable_event(make_spec("Started")))
        for forbidden in ("email", "givenName", "familyName", "primaryOrg", "password"):
            self.assertNotIn(forbidden, blob)

    def test_context_is_exact(self) -> None:
        event = build_assignable_event(make_spec("Started"))
        self.assertEqual(event["@context"], CONTEXT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
