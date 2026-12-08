# v0.5 findings and reproducibility

Status: exploratory simulation and native SDK adapter implemented. **External predictive validation and native SDK verification are not established by the local run.**

The empirical reference learner is unchanged. Historical school-group training partition: 183,356 interactions from 3,063 learners. No held-out outcomes were used to generate the policy simulation. The assessment item pool is distinct from the practice pool, not distinct from the historical training items. There are 1,024 matched simulated profiles across eight skills, with 77,184 practice/assessment observations generated across three policies. The results are conditional on the model. The model is not a causal learner model and cannot represent elapsed-time forgetting or feedback-content effects. The stopping rule is not a validated mastery declaration.

| Stopping rule | Questions | Threshold reached | Sum first response seconds | Immediate assessment |
|---|---:|---:|---:|---:|
| 2 | 8.745 | 94.04% | 290.18 | 59.67% |
| 3 | 13.162 | 87.99% | 457.83 | 61.06% |
| 4 | 17.468 | 79.00% | 616.86 | 60.46% |

Both assessment contrasts' paired Monte Carlo bootstrap intervals include zero. Missing/invalid first-response durations contribute zero to the sum; it is not active learning duration. No superiority, noninferiority or human learning-effect claim follows.

## External validation

Source: https://osf.io/59shv/ ; Prihar et al., Exploring Common Trends in Online Educational Experiments (EDM 2022). External outcome retrieval is blocked by DNS/network restrictions here. No independent RCT scored. The protocol and freeze/score command are an evaluation infrastructure, not predictions for specific published trials. A custodian must supply authorized, outcome-free designs with matching randomized arm summaries later, disclose prior outcome knowledge, and avoid tuning after unblinding. Do not pool incomparable endpoints/units. Naive standard error assumes independently randomized individuals; cluster or repeated assignment requires adjusted estimates and an extended schema. The simulation interval is not a predictive uncertainty interval for children. Coverage here is descriptive only.

## Native integration

`native_identity_bridge.py` targets the actual SDK at revision 91ae328e69b3edf14491ac85c8e3b27ed5fd661f, version 2.1.0. It calls Identity.create/load and JSONFileBackend.save/load only in a dedicated research directory. Learner checkpoints include PRNG state and immutable parent checkpoint digest. This is not the deployed production runtime, a multiwriter transaction system, an LLM or a native timeline integration. Local tests use explicit disk-backed fakes. Native test failed to start because identityos is not installed locally; GitHub workflow or local OpenCode must run the real smoke. No production changes or TimeBack writes. Synthetic fixture only for CI.

## Reproduce

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python intervention_v05.py /path/to/skill_builder_data.csv --out results_v05.json
python trial_validation.py freeze designs.json predictions.json frozen.json
python trial_validation.py score frozen.json actual_arm_summaries.json scored.json
# opt-in isolated native verification:
python -m pip install 'identityos @ git+https://github.com/IdentityOS/IdentityOS.git@91ae328e69b3edf14491ac85c8e3b27ed5fd661f'
python native_sdk_smoke.py
```

63 local tests passed (including earlier 51); actual native smoke did not execute. Never commit raw student data, fitted buckets, individual traces, credentials, native store files or actual private outcomes.
