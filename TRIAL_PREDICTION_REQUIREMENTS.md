# What is still needed to predict an actual trial?

The current implemented experiment is **only** consecutive-correct stopping
rules. The broader support matrix names potential simulation knobs; it does not
provide implemented trial-specific predictors.

For a stopping-rule contrast we need:

- Both thresholds; maximum practice length; treatment of hinted correctness,
  errors, retries and streak resets.
- Each arm's practice items, selection/order algorithm and any adaptive rules.
- Assessment items, length, selection, scoring, timing and whether responses
  update learner state. Delayed retention is unsupported.
- All other differences between arms. A threshold change accompanied by new
  feedback/content cannot be represented as a pure threshold intervention.
- Target eligibility, skill/grade distribution and pre-treatment initialization.
  The existing 1,024 empty-state profiles are not automatically this population.
- Explicit outcome-free source-to-model item/skill mappings. Novel content has
  no validated donor mapping; unknown-item fallback is not scientific support.
- Endpoint numerator/denominator, units, window, analysis population and planned
  missing-data rules. Sum of first-response times is not total learning time.
- Assignment unit, clustering, repeated exposure and carryover. Repeated and
  clustered designs require appropriate analysis rather than naive arm SEs.
- Prespecified practical margins and independently chosen simulation sample
  size/seeds/Monte Carlo procedure. Simulation intervals are conditional model
  uncertainty, not predictive intervals for children.

Missing parameters mean **blocked**, not silent use of v0.5 defaults.
Unrepresentable mechanisms mean **unsupported**, not a fabricated zero effect.
Population or endpoint mismatch prevents a predictive-validity comparison even
when the software can execute.

The custodian sidecar records these facts. Before prediction execution, a
trial-specific adapter must validate that sidecar, implement the exact schedule,
test its boundary cases, and bind its revision and all input digests into the
pre-outcome freeze. No such external trial adapter or certified sidecar exists
yet. `trial_validation.py` freezes supplied predictions; it does not generate
them. `custodian_design.classify` is a preliminary vocabulary filter only.
