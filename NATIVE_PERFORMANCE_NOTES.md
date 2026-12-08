# Native scale performance investigation

The original 1,024-profile process was found alive, CPU-active, still in native
population setup, with empty stdout/stderr. At inspection it had run 1,251 s
(1,112 s CPU) and `/proc` reported 349,128 KiB RSS/high-water RSS. These are
**intermediate observations**, not final duration or peak-memory evidence.
It was preserved rather than rerun. A Linux pidfd waiter records process exit
elapsed time from `/proc` start ticks; no polling or process mutation is used.

## Bottleneck evidence

Five read-only `IdentityPopulation.load` calls were profiled on each completed
research store using Python `cProfile`. This was concurrent with the scale run,
so it is diagnostic, not a controlled throughput benchmark:

| Store | Five loads (s) | Main observed costs |
|---|---:|---|
| 120 identities | 1.025 | SDK construction 0.793 s; SSL trust loading 0.559 s |
| 400 identities | 1.842 | SDK load 0.976 s; legacy-directory scans 0.922 s; SDK construction 0.850 s |

At the pinned SDK revision, `JSONFileBackend._legacy_identity_dir` iterates the
entire store root. It is reached repeatedly during identity loading (30 calls
for five loads in the 400-identity profile). Per-identity repeated scans can
produce quadratic population cost. `Identity.load` also constructs runtime
adapters and HTTP/SSL clients. Client construction alone is not a network request
or inference call.

This explains plausible costs without attributing them to the empirical
simulation. No runtime, backend, provider or reference learner was changed.
Potential future SDK work: avoid scanning legacy names for known modern stores
and lazily initialize unused adapters, with compatibility and security tests.
Those changes are outside this pinned-equivalence acceptance run.

## Measurement definitions

- RSS: Linux `ru_maxrss`, in KiB; divide by 1,024 for MiB. Report parent and
  child separately, not their sum as a simultaneous peak. Child high-water
  accounting can include inherited pre-exec memory.
- Total elapsed: process start ticks to pidfd exit readiness, approximately
  one-second precision; includes scheduler contention. Fit/setup/child loop
  timings exclude some validation work and must not substitute for total time.
- Restore/checkpoint latency: per-operation median/p95 from the original
  child, including the real SDK load and bridge commit respectively.
- Storage: logical file bytes and allocated file blocks are distinct.
  Allocated-file bytes exclude directory blocks; do not label them total disk
  allocation. Plans, child outputs and tamper-test stores are excluded.
- Branch isolation: unique complete identity inventory, unchanged base
  checkpoints, correct immutable parent digests and exact independent final
  arm states. This is logical state isolation, not OS isolation.
- Stale-checkpoint rejection: sequential expected-checkpoint comparison.
  There is no multiwriter safety or atomic compare-and-swap claim.
