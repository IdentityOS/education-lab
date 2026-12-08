# Offline empirical event projection (v0.4 integration research)

This is an additive, offline-only proof of concept. The v0.2 reference learner engine and its evaluation are unchanged. No sandbox credentials, network client, real actor identifiers, individual observations or event traces are published.

Run from the extracted v0.4 research tree:

```
python -m unittest discover -v
python audit_empirical_bridge.py /path/to/skill_builder_data.csv
```

Training uses only training students from the original ASSISTments 2009–2010 single-skill dataset; generation uses held-out question schedules but never the held-out answers. Each generated observation includes binary first-response correctness, first-response milliseconds, hint count and attempt count. For positive-time, no-hint, single-attempt observations only, the offline projection creates a question Started, Completed and QUESTION_RESULT Grade event according to TimeBack's public Level 3 examples. Other observations stay in the internal trace, not dropped or fabricated. The projected events use fake local-only IDs and example.invalid resource URLs, not authorized TimeBack identities. Their timestamps are a synthetic clock, not measured session lengths. No attempt is made to infer attention, generate screen recordings, fabricate XP or mastery, or claim TimeBack schema acceptance for these new event types.

Round-trip recovery verifies exact correctness and millisecond timing for eligible observations. Rejoining these with the untouched internal-only observations preserves every original generated row and all 15 fidelity metrics. This is a lossless internal integration check, not proof that exported Caliper-only sequences reproduce the full human population. The eligible subset is selected and may be biased. No event stream or donor pools leave the process; output is aggregate-only JSON. External validation, full hint/retry timing, session boundaries and native IdentityOS integration remain open. Previous holdouts have already been inspected, so the experiment is a regression check, not independent confirmation.

Docs: https://docs.platform.timeback.com/integration-level-3-caliper-events.txt
