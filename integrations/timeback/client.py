"""Minimal OAuth 2.0 client-credentials client for the TimeBack Platform API.

Standard library only. Credentials are supplied by the caller and are never
stored, logged, or persisted by this module.

The client is intentionally small: it caches tokens per scope set, refreshes on
expiry, and retries exactly once on HTTP 401. It does not retry other statuses,
because a 500/503 must be surfaced to the caller rather than hidden.
"""

from __future__ import annotations

import base64
import json
import time
from urllib import error, parse, request


class TimeBackError(Exception):
    """An HTTP or protocol failure returned by the TimeBack Platform."""

    def __init__(self, status: int, payload: dict):
        self.status = status
        self.payload = payload
        super().__init__(f"TimeBack request failed: HTTP {status}: {payload}")


class TimeBackClient:
    """Read-only-friendly client for TimeBack Platform APIs."""

    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        token_url: str | None = None,
        timeout: float = 10.0,
        clock=time.time,
    ):
        if not base_url.startswith("https://") and not base_url.startswith("http://"):
            raise ValueError("base_url must be an absolute URL")
        self.base_url = base_url.rstrip("/")
        self.token_url = token_url or f"{self.base_url}/auth/1.0/token"
        self._client_id = client_id
        self._client_secret = client_secret
        self.timeout = timeout
        self._clock = clock
        self._tokens: dict[tuple[str, ...], tuple[str, float]] = {}

    # -- internals ---------------------------------------------------------

    def _basic_auth(self) -> str:
        raw = f"{self._client_id}:{self._client_secret}".encode()
        return "Basic " + base64.b64encode(raw).decode("ascii")

    def _decode(self, status: int, raw: bytes) -> dict:
        if not raw:
            return {}
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise TimeBackError(status, {"error": "invalid_encoding", "detail": str(exc)}) from exc
        except json.JSONDecodeError as exc:
            text = raw.decode("utf-8", "replace")
            raise TimeBackError(
                status, {"error": "invalid_json", "detail": str(exc), "body_prefix": text[:200]}
            ) from exc
        if not isinstance(parsed, dict):
            raise TimeBackError(status, {"error": "invalid_payload", "type": type(parsed).__name__})
        return parsed

    def _http(self, req: request.Request) -> tuple[int, dict]:
        try:
            with request.urlopen(req, timeout=self.timeout) as resp:
                return resp.status, self._decode(resp.status, resp.read())
        except error.HTTPError as exc:
            return exc.code, self._decode(exc.code, exc.read())

    # -- token handling ----------------------------------------------------

    def get_token(self, scopes: list[str] | tuple[str, ...], force: bool = False) -> str:
        key = tuple(sorted(scopes))
        now = self._clock()
        cached = self._tokens.get(key)
        if cached and not force and now < cached[1]:
            return cached[0]

        body = parse.urlencode(
            {"grant_type": "client_credentials", "scope": " ".join(scopes)}
        ).encode()
        req = request.Request(self.token_url, data=body, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        req.add_header("Authorization", self._basic_auth())
        status, payload = self._http(req)
        if status != 200 or "access_token" not in payload:
            raise TimeBackError(status, payload)
        token = payload["access_token"]
        expires_in = payload.get("expires_in", 3600)
        try:
            expires_in = int(expires_in)
        except (TypeError, ValueError):
            expires_in = 3600
        # Refresh before the server-side deadline (10% safety buffer).
        lifetime = max(0.0, expires_in * 0.9)
        self._tokens[key] = (token, now + lifetime)
        return token

    # -- calls -------------------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        scopes: list[str] | tuple[str, ...],
        json_body: dict | None = None,
        retry_on_401: bool = True,
    ) -> tuple[int, dict]:
        url = path if path.startswith("http") else self.base_url + path
        headers = {"Authorization": f"Bearer {self.get_token(scopes)}"}
        body = None
        if json_body is not None:
            body = json.dumps(json_body).encode()
            headers["Content-Type"] = "application/json"
        req = request.Request(url, data=body, method=method, headers=headers)
        status, payload = self._http(req)
        if status == 401 and retry_on_401:
            self.get_token(scopes, force=True)
            return self.request(method, path, scopes, json_body=json_body, retry_on_401=False)
        return status, payload

    def get(self, path: str, scopes: list[str] | tuple[str, ...]) -> tuple[int, dict]:
        return self.request("GET", path, scopes)
