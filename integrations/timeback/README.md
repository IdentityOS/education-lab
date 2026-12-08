# TimeBack integration

Development scaffolding for the IdentityOS Education Lab's TimeBack developer
integration. This directory contains **no credentials and no student data**.

## What is here

- `client.py` — stdlib OAuth 2.0 client-credentials client. It caches tokens per
  scope set, refreshes before expiry, and retries exactly once on HTTP 401.
- `check_sandbox.py` — read-only sandbox connectivity check. It issues only
  `GET` requests and prints counts, status codes, and field names.
- `tests/test_resilience.py` — localhost-only mock tests covering token expiry,
  401 refresh, unavailable services, insufficient scope, duplicate/missing
  events, inconsistent pagination, malformed JSON, and token-endpoint failure.
- `SANDBOX_REPORT.md` — sanitized record of the verified sandbox integration,
  the publisher's synthetic fixture inventory, the identity mapping, and the
  authorization gaps.

## Credentials

The app registration response contains a one-time, Google-SSO-gated claim URL.
The client secrets are never returned by the API and must never be committed.
Provide them through environment variables:

```bash
export TIMEBACK_SANDBOX_CLIENT_ID=...
export TIMEBACK_SANDBOX_CLIENT_SECRET=...
export TIMEBACK_SANDBOX_TOKEN_URL=https://timeback-platform-sandbox.auth.us-east-1.amazoncognito.com/oauth2/token
export TIMEBACK_SANDBOX_BASE_URL=https://sandbox.platform.timeback.com
export TIMEBACK_PUBLISHER_ID=...
```

## Run the local tests

```bash
python -m unittest integrations.timeback.tests.test_resilience -v
```

The tests bind an ephemeral port on `127.0.0.1` and make no external requests.

## Fill the sandbox secret (no echo)

The sandbox secret must be written to a local, 0600 env file. Use the
`getpass` prompt so it never lands in shell history or tool output:

```bash
python3 - <<'PY'
import getpass, os, pathlib, re
p = pathlib.Path.home()/".config/identityos/timeback-education-lab.sandbox.env"
s = getpass.getpass("sandbox client secret: ").strip()
t = re.sub(r'(?m)^TIMEBACK_SANDBOX_CLIENT_SECRET=.*$',
           'TIMEBACK_SANDBOX_CLIENT_SECRET=' + s, p.read_text())
os.chmod(p, 0o600); p.write_text(t)
print("saved; secret length:", len(s))
PY
```

## Run the sandbox check

```bash
set -a; . ~/.config/identityos/timeback-education-lab.sandbox.env; set +a
python -m integrations.timeback.check_sandbox --app-id <app-uuid> --publisher-id <publisher-uuid>
```

Only synthetic, per-publisher sandbox fixtures are queried. Production is never
contacted. Every call is a `GET`.

## Capability probes

`check_sandbox.py` acquires a token per scope. A scope the app does not hold
fails at the token endpoint and is reported as `token=DENIED`, which separates
"not granted" from "endpoint missing". The report cites these probes as
evidence for the capability matrix.
