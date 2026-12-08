"""Guarded one-shot Caliper emitter for the TimeBack Platform.

The emitter is deliberately narrow:

* it requires an explicit ``confirm`` flag, so no accidental import or test run
  can introduce a write;
* it disables the client's 401 retry, so a single logical emission performs
  exactly one HTTP ``POST`` even when the token has to be refreshed;
* it validates the envelope before sending;
* it returns the observed status instead of pretending success.

The sandbox exposes no read-side Caliper surface (``devplatform_list_events`` is
not implemented and ``GET /caliper/v1p2`` returns 403), so a ``202`` response to
the single POST is the only available evidence that sandbox ingest is enabled.
"""

from __future__ import annotations

from dataclasses import dataclass

from integrations.timeback.client import TimeBackClient, TimeBackError
from integrations.timeback.iel_caliper import validate_envelope

CALIPER_SCOPE = "https://purl.imsglobal.org/spec/caliper/v1p2/scope/events.write"
CALIPER_PATH = "/caliper/v1p2"


class CaliperWriteRefused(RuntimeError):
    """Raised when a write is attempted without an explicit confirmation."""


@dataclass(frozen=True)
class EmissionResult:
    status: int
    accepted: bool
    payload: dict

    def as_record(self) -> dict:
        """A sanitized record: status only, never the token or payload body."""
        return {"status": self.status, "accepted": self.accepted}


def emit_once(
    client: TimeBackClient,
    envelope: dict,
    *,
    confirm: bool,
    scope: str = CALIPER_SCOPE,
) -> EmissionResult:
    """POST one Caliper envelope exactly once.

    ``confirm`` must be true; this is the guard that keeps the write explicit.
    A ``401`` is *not* retried here: re-sending a write could duplicate it. The
    caller must decide whether a retry is warranted.
    """
    if not confirm:
        raise CaliperWriteRefused("refusing to write without confirm=True")

    validate_envelope(envelope)

    try:
        status, payload = client.request(
            "POST",
            CALIPER_PATH,
            [scope],
            json_body=envelope,
            retry_on_401=False,
        )
    except TimeBackError as exc:  # token acquisition failed
        return EmissionResult(exc.status, False, exc.payload)

    return EmissionResult(status=status, accepted=status == 202, payload=payload)
