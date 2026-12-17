# Alpha technical rehearsal | December 16, 2026

This is a local execution check. A live staff discussion, a timed presentation and an independent reproduction are outstanding. No school data used. Ask permission before presenting.

## 0 to 3 minutes

Ask which learning decisions are costly to get wrong and what evidence would change them. If time is limited, ask how practice is distinguished from assessment and stop there.

## 3 to 7 minutes

Show the pinned outputs. IEL-009 recovered its archived scientific results and decision checks. SD01 matched its archived JSON byte for byte. The apparent spacing effect disappeared when time from last practice was matched in this simulator. Ask which timing comparison would be meaningful locally.

## 7 to 10 minutes

IEL-010 missed its efficiency requirement. IEL-011 passed the accuracy check (99.20%) but failed safety and consequently safety-qualified efficiency. In seven deliberately mismatched settings the guarded method was confidently wrong 11.76% on average versus 0.048% for direct measurement. All guarded errors came from S5 (82.33% wrong), where the simulator attenuated delayed success probabilities by 25% while the fitted model ignored missing outcomes. These are separate tests with different denominators. Do not advise an intervention from these outputs.

## 10 to 12 minutes

Show [the previous storage control](https://github.com/IdentityOS/education-lab/actions/runs/49920002313). Its 12,000 synthetic checks tied. The reported initial 393,375 vs 79,485 bytes for 1,000 profiles is a cost. Distinguish storing a profile from retrieving its earlier version. Show the SB05 control with both stores retaining history.

## 12 to 15 minutes

Show [the research question](REVIEW.md). Ask what a low mark means on optional work, what would count as contradictory evidence and whether a written critique would be useful. Record actual answers only with permission.

## Verification

Use the [frozen workflow](https://github.com/IdentityOS/education-lab/blob/9a0cb41afd8972a8deaf4cfbcbc1029a67c77784/.github/workflows/alpha-frozen-demo.yml) with SDK 9e12b149b76a5c1ee57c694e3d5571194f2c56a6. We ran the three workbench commands at abb0b360de2b2bfa3ec929f7a3b22312819c1e7f and the spacing check at 3da72f719f4a0d5dab50bbd88a6cc036b9fe7878. For the local comparison place workbench outputs in 009, 010, 011 and repeat009, repeat010, repeat011 under one root and run python research/sb05/check_rehearsal.py ROOT. SD01 output digest f694b7f5f57af97c66bede5b6ecf21dd3cb0dec70691358bb373dbb76bf5ec9b.

Two local runs agreed exactly on parsed IEL-009 and IEL-010 results. IEL-011 differed only in elapsed time. Its gates, per-world records and aggregates also matched the checked-in archive. This is same-machine repetition.
