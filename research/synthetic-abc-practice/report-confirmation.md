# Synthetic massed vs spaced practice platform demonstration

- Study: `SYNTH-ABC-1`
- Evidence class: **synthetic known-truth platform demonstration**
- Not human validation: `True`
- Run kind / split: `confirmation` / `n/a`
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
- Split: `confirmation`; synthetic base seeds [5000, 5001, 5002, 5003, 5004, 5005, 5006, 5007, 5008, 5009, 5010, 5011, 5012, 5013, 5014, 5015, 5016, 5017, 5018, 5019, 5020, 5021, 5022, 5023, 5024, 5025, 5026, 5027, 5028, 5029, 5030, 5031, 5032, 5033, 5034, 5035, 5036, 5037, 5038, 5039, 5040, 5041, 5042, 5043, 5044, 5045, 5046, 5047, 5048, 5049, 5050, 5051, 5052, 5053, 5054, 5055, 5056, 5057, 5058, 5059, 5060, 5061, 5062, 5063, 5064, 5065, 5066, 5067, 5068, 5069, 5070, 5071, 5072, 5073, 5074, 5075, 5076, 5077, 5078, 5079, 5080, 5081, 5082, 5083, 5084, 5085, 5086, 5087, 5088, 5089, 5090, 5091, 5092, 5093, 5094, 5095, 5096, 5097, 5098, 5099, 5100, 5101, 5102, 5103, 5104, 5105, 5106, 5107, 5108, 5109, 5110, 5111, 5112, 5113, 5114, 5115, 5116, 5117, 5118, 5119, 5120, 5121, 5122, 5123, 5124, 5125, 5126, 5127, 5128, 5129, 5130, 5131, 5132, 5133, 5134, 5135, 5136, 5137, 5138, 5139, 5140, 5141, 5142, 5143, 5144, 5145, 5146, 5147, 5148, 5149, 5150, 5151, 5152, 5153, 5154, 5155, 5156, 5157, 5158, 5159] (count 160); persisted learner identities 640.
- Population store (informational local path): `/tmp/opencode/abc-stores/SYNTH-ABC-1-confirmation-34a1f1462317`
- Model: `iel-synthetic-practice-v1` fingerprint `268b1d0321185f7ad620e0048d299404214e6bba31e93f2025c18e2c26d896dc`
- Result status: `confirmation`

All learners are synthetic deterministic finite-state learners. Repeated item responses are nested within a synthetic learner; the primary interval resamples paired synthetic learners, not individual items.

## Arm means (observed / model-expected)

| Arm | immediate_target | delayed_target | delayed_transfer | practice items | active ticks |
|---|---:|---:|---:|---:|---:|
| A — massed practice | 0.503 / 0.502 | 0.287 / 0.262 | 0.173 / 0.176 | 8 | 1 |
| B — spaced practice | 0.480 / 0.480 | 0.337 / 0.315 | 0.226 / 0.227 | 8 | 4 |
| C — no-practice control | 0.262 / 0.271 | 0.180 / 0.167 | 0.152 / 0.153 | 0 | 0 |

## Prespecified contrast estimates

| Contrast | Outcome | Observed diff | Known-truth expected diff | Abs error | Paired 95% CI | CI includes truth |
|---|---|---:|---:|---:|---|---|
| B-A | immediate_target | -0.0234 | -0.0224 | 0.0010 | [-0.0312, -0.0156] | true |
| B-A | delayed_target | 0.0492 | 0.0530 | 0.0038 | [0.0383, 0.0602] | true |
| B-A | delayed_transfer | 0.0523 | 0.0511 | 0.0012 | [0.0398, 0.0648] | true |
| B-C | immediate_target | 0.2180 | 0.2091 | 0.0089 | [0.1961, 0.2422] | true |
| B-C | delayed_target | 0.1570 | 0.1481 | 0.0089 | [0.1383, 0.1773] | true |
| B-C | delayed_transfer | 0.0734 | 0.0736 | 0.0002 | [0.0586, 0.0891] | true |
| A-C | immediate_target | 0.2414 | 0.2315 | 0.0099 | [0.2188, 0.2664] | true |
| A-C | delayed_target | 0.1078 | 0.0951 | 0.0127 | [0.0914, 0.1258] | true |
| A-C | delayed_transfer | 0.0211 | 0.0225 | 0.0014 | [0.0133, 0.0297] | true |

## Cost

- Practice items by arm: {'A': 8.0, 'B': 8.0, 'C': 0.0}
- Active ticks by arm: {'A': 1.0, 'B': 4.0, 'C': 0.0}
- Added practice items versus control: {'A': 8.0, 'B': 8.0, 'C': 0.0}
- Delayed gain per added practice item: {'A': 0.0134765625, 'B': 0.01962890625}

## Misspecification diagnostics

These are deliberate bad analyses compared against the known synthetic truth:

- **B-A**: immediate-as-delayed absolute error 0.0765; delayed-as-transfer absolute error 0.0019; naive independent-item bootstrap delayed-target CI width ratio 3.143 (CI [0.0148, 0.0836]).
- **B-C**: immediate-as-delayed absolute error 0.0699; delayed-as-transfer absolute error 0.0834; naive independent-item bootstrap delayed-target CI width ratio 1.641 (CI [0.1242, 0.1883]).
- **A-C**: immediate-as-delayed absolute error 0.1463; delayed-as-transfer absolute error 0.0853; naive independent-item bootstrap delayed-target CI width ratio 1.887 (CI [0.0750, 0.1399]).

## Prespecified confirmation gates

| Gate | Passed | Detail |
|---|---|---|
| G1_truth_tolerance | **True** | threshold_pp=2.5, outcome=delayed_target |
| G2_primary_ci_lower_gt_zero | **True** | contrast=B-C, outcome=delayed_target, ci=[0.13828125, 0.17734375], lower_bound=0.05 |
| G3_immediate_delayed_crossover | **True** | contrast=B-A, immediate_difference=-0.0234375, delayed_difference=0.04921875, expected_immediate_sign=negative, expected_delayed_sign=positive |
| G4_cost_exact | **True** | expected_practice_items={'A': 8, 'B': 8, 'C': 0}, observed_practice_items={'A': 8.0, 'B': 8.0, 'C': 0.0}, expected_active_ticks={'A': 1, 'B': 4, 'C': 0}, observed_active_ticks={'A': 1.0, 'B': 4.0, 'C': 0.0} |
| G5_misspecification_detected | **True** | naive_width_ratio_gt=1.25, naive_width_ratio=1.6405, naive_detected=True, immediate_equals_delayed_error=0.0698683708740673, immediate_equals_delayed_error_gte=0.02, immediate_equals_delayed_detected=True, transfer_equals_delayed_error=0.08342824031231305, transfer_equals_delayed_error_gte=0.02, transfer_equals_delayed_detected=True |

**All gates passed:** `True`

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
