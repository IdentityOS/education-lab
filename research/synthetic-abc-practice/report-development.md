# Synthetic massed vs spaced practice platform demonstration

- Study: `SYNTH-ABC-1`
- Evidence class: **synthetic known-truth platform demonstration**
- Not human validation: `True`
- Run kind / split: `development` / `n/a`
- Protocol SHA-256: `34a1f1462317de567ba7a833a975dc7995056a349ef25111cf3c9424c625250c`
- Frozen protocol file SHA-256: `bd3d90004c894de34bd76475d3cd8258d9a9cdc479b6ac7c51b9c6ac30cf655f`
- Code hashes: `{'workbench/learners/practice.py': '6598f08042931296f5a9043cb85e09a6f924fe50039402a804f0b79f05799204', 'workbench/native.py': '99b66d05ca42a83f9ef07b5552af138127d5afc4f0c0cc414fe8393e26f44517', 'workbench/population.py': '826329595f626cac16c695bec2094a932f01197e9f323bb0d2353e7a62451457', 'workbench/demos/abc_practice.py': '4c3d293d072264ca2c1a047f9c09cc43fe380787d1bfd20b49cc23130f2c5081', 'workbench/plugins/abc_practice.py': 'f1952f49663993f5a0a17edd736a41c4763e7e17b526d3d4b4cbf40012669a92'}`
- Native SDK pin: `9e12b149b76a5c1ee57c694e3d5571194f2c56a6`

## Question

Can the platform persist paired synthetic learners, fork A/B/C interventions and recover known-truth immediate, delayed and transfer effects with honest uncertainty?

## Hypothesis

Massed practice has an immediate advantage, spaced practice has a delayed retention advantage, both cost eight practice items, and analyses ignoring forgetting, transfer limits or repeated-item clustering are misleading.

## Design

- Arms: **A** = massed practice, **B** = spaced practice, **C** = no-practice control
- Outcomes: immediate_target, delayed_target, delayed_transfer
- Split: `development`; synthetic base seeds [1100, 1101, 1102, 1103, 1104, 1105, 1106, 1107, 1108, 1109, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1120, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1138, 1139, 1140, 1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149, 1150, 1151, 1152, 1153, 1154, 1155, 1156, 1157, 1158, 1159, 1160, 1161, 1162, 1163, 1164, 1165, 1166, 1167, 1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179] (count 80); persisted learner identities 320.
- Population store (informational local path): `/tmp/opencode/abc-stores/SYNTH-ABC-1-development-34a1f1462317`
- Model: `iel-synthetic-practice-v1` fingerprint `268b1d0321185f7ad620e0048d299404214e6bba31e93f2025c18e2c26d896dc`
- Result status: `development_exploratory_not_confirmation`

All learners are synthetic deterministic finite-state learners. Repeated item responses are nested within a synthetic learner; the primary interval resamples paired synthetic learners, not individual items.

## Arm means (observed / model-expected)

| Arm | immediate_target | delayed_target | delayed_transfer | practice items | active ticks |
|---|---:|---:|---:|---:|---:|
| A — massed practice | 0.506 / 0.501 | 0.250 / 0.261 | 0.175 / 0.175 | 8 | 1 |
| B — spaced practice | 0.484 / 0.477 | 0.306 / 0.313 | 0.216 / 0.226 | 8 | 4 |
| C — no-practice control | 0.263 / 0.267 | 0.142 / 0.165 | 0.152 / 0.153 | 0 | 0 |

## Prespecified contrast estimates

| Contrast | Outcome | Observed diff | Known-truth expected diff | Abs error | Paired 95% CI | CI includes truth |
|---|---|---:|---:|---:|---|---|
| B-A | immediate_target | -0.0219 | -0.0241 | 0.0022 | [-0.0344, -0.0109] | true |
| B-A | delayed_target | 0.0563 | 0.0519 | 0.0043 | [0.0375, 0.0750] | true |
| B-A | delayed_transfer | 0.0406 | 0.0510 | 0.0104 | [0.0266, 0.0563] | true |
| B-C | immediate_target | 0.2219 | 0.2101 | 0.0117 | [0.1922, 0.2516] | true |
| B-C | delayed_target | 0.1641 | 0.1477 | 0.0163 | [0.1391, 0.1891] | true |
| B-C | delayed_transfer | 0.0641 | 0.0734 | 0.0094 | [0.0484, 0.0813] | true |
| A-C | immediate_target | 0.2437 | 0.2342 | 0.0095 | [0.2141, 0.2719] | true |
| A-C | delayed_target | 0.1078 | 0.0958 | 0.0120 | [0.0859, 0.1328] | true |
| A-C | delayed_transfer | 0.0234 | 0.0224 | 0.0010 | [0.0125, 0.0344] | true |

## Cost

- Practice items by arm: {'A': 8.0, 'B': 8.0, 'C': 0.0}
- Active ticks by arm: {'A': 1.0, 'B': 4.0, 'C': 0.0}
- Added practice items versus control: {'A': 8.0, 'B': 8.0, 'C': 0.0}
- Delayed gain per added practice item: {'A': 0.0134765625, 'B': 0.0205078125}

## Misspecification diagnostics

These are deliberate bad analyses compared against the known synthetic truth:

- **B-A**: immediate-as-delayed absolute error 0.0738; delayed-as-transfer absolute error 0.0053; naive independent-item bootstrap delayed-target CI width ratio 2.583 (CI [0.0078, 0.1047]).
- **B-C**: immediate-as-delayed absolute error 0.0741; delayed-as-transfer absolute error 0.0906; naive independent-item bootstrap delayed-target CI width ratio 1.656 (CI [0.1234, 0.2063]).
- **A-C**: immediate-as-delayed absolute error 0.1479; delayed-as-transfer absolute error 0.0854; naive independent-item bootstrap delayed-target CI width ratio 1.767 (CI [0.0672, 0.1500]).

## Confirmation gates

This is a development-population exploratory run. Prespecified confirmation gates are not evaluated here and must never be reported as if they were.

## Reproduction

```sh
python -m workbench.demos.abc_practice confirm --protocol research/synthetic-abc-practice/protocol.json --out /tmp/abc-confirmation-rerun.json --store-root /tmp/abc-confirmation-store
```

Reproduction of a stored run re-runs the frozen protocol into a fresh population store and compares scientific content excluding environment metadata, elapsed time and the informational local store path.

## Limitations

- Synthetic deterministic learner model; not a child, classroom or human validation.
- Known-truth refers to the simulated response generator, not an educational effect.
- Demonstration schedules and thresholds are fixed before confirmation; failures are reported, not tuned away.
- A confirmation rerun on the same machine is execution evidence, not independent external reproduction.
- The known-truth expected difference is the mean model expectation over the sampled synthetic seeds conditional on response sampling; it is not an external human outcome.
- No child data, production identity store, external researcher validation or readiness promotion is involved.
