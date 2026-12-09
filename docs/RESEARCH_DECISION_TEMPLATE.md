# Research decision record template
Create one dated decision record before each substantive run. Link from the run's protocol and the [decision ledger](RESEARCH_DECISION_LEDGER.md). Commit the prospective section before accessing the target outcomes. A timestamped Git commit provides provenance, not independent preregistration or blinding.

## Before execution
- **Decision ID / date / owner / reviewer (if agreed):**
- **Previous result and principal failure:** exact metric, comparator, evidence link, immutable commit/run ID; distinguish engineering, model and measurement failures.
- **Research question / estimand:** what decision could change if this experiment succeeds or fails? Why is this worth running rather than stopping?
- **Existing evidence:** primary literature and relevant internal runs, source links and specific findings; contradictions, applicability limits, unresolved uncertainties; label unverified sources. Do not present a cited hypothesis as established fact.
- **Competing hypotheses:** at least one alternative explanation and a falsifying observation for each.
- **Options considered:** retain baseline/do nothing, simpler test, proposed approach, alternatives; expected information value, computational/data/ethical costs, interpretability, generalizability, uncertainty and reversibility. Explain why proposed option wins for this question, not for all uses.
- **Method:** source/branch revision, model or environment, comparison, controls, experimental unit, treatment vs measurement, seeds, dataset provenance/permissions, grouping, independent access and leakage controls, sample size/coverage, uncertainty, metrics (primary/secondary), thresholds and why chosen, stopping/retry rules, exclusions and missingness handling.
- **Acceptance and rejection:** engineering vs scientific criteria; null/negative result handling; no promotion from exploratory/reused holdouts; what outcome would reverse the decision.
- **Budget:** planned compute/time/effort and stop condition; record unknowns rather than invent costs.
- **Independent review:** if needed, specify custody, outcome access, prior exposure and approval; an unreviewed internal plan is not an external preregistration.

## After execution (append, do not rewrite prospective section)
- **Actual revision / environment / command / result artifact / run IDs / dates / hashes:** permissible evidence only. No raw data, identifiers or fitted restricted artifacts.
- **Actual resource costs, attempts and deviations:** failures, timeouts, numerical fixes, skipped tests, rationale and whether outcomes were seen before change. If unavailable, state unknown.
- **All results:** denominators, uncertainty and both gains/regressions versus each comparator; separate secondary and post-hoc diagnostics; distinguish test execution from independent validation.
- **Trade-offs observed:** what improved, what worsened, what remained unknown; distinguish proposed mechanism from evidence of causation.
- **Verdict:** retain / reject / revise / defer / promote (only if independent gates met); explicitly state why.
- **Main remaining issue:** prioritized failure and evidence; competing explanations and literature to consult before the next run.
- **Critique and corrections:** reviewer questions, known flaws, source-backed correction proposal, what would change our mind. Use dated addenda with links to superseding decisions; preserve original history.
- **Publication:** link journal update or reason not to publish, confirm data stewardship and credit. No public claim beyond verified scope.
