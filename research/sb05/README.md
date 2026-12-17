# SB05 | Does changing the predictor help?

[Scoring plan committed before inference](https://github.com/IdentityOS/education-lab/commit/9a7a2da950b468140a25835e57c83d2b6fb95fc0). This is a retrospective pilot using previously studied data. The 256 second submissions are a subset of SB04. Earlier grades are assumed available. Keep this separate from independent human validation.
## Switch result

[Aggregate output](results.json). Of 256 learners, 252 scored at least 40. Lower Brier is better.

| Predictor | Brier |
|---|---:|
| Historical module rate | .01597 |
| SB04 practice and timing regression | .01570 |
| Qwen2.5 Instruct 0.5B | .22195 |
| Qwen2.5 Instruct 1.5B | .27641 |

Larger minus smaller was +.05446 (approximate paired 95% interval +.04876 to +.06017). The larger model failed the improvement test. Reversing answer labels changed pass probabilities by 62.03 and 83.34 percentage points on average, respectively. This format is unstable. Only four below-threshold outcomes limit what we can infer about identifying struggling learners. This comparison does not establish a general ranking of model capabilities. The regression also has a different feature set. No change to production recommended.

We saved a single 256-row panel, replaced the current state with a deliberately altered panel and reopened the earlier version. IdentityOS and versioned JSON each recovered 256/256 original rows. Latest-only JSON recovered 0 by design. These are dependent rows in one rollback, not 256 crash tests. After 0.5B to 1.5B to 0.5B, the original model's two-order predictions returned exactly (maximum absolute difference zero). JSON was checked for input equality only. No unique recovery advantage, provider migration, validated brain mechanism or safety improvement follows from this result.


## Why the previous-score predictor lost in SB04

[Post-hoc decomposition](diagnostic.json). The previous-mark model beat the module rate in five courses. Across all courses its Brier loss was .001150 higher. A single group contributed +.004209 to that difference, while every other row together contributed −.003060 using the original learner weights.

The group consists of 624 follow-up submissions after a mark below 40 on BBB assessment 15020, which had zero course weight. The mean forecast was 64.90% and 621 of 624 reached 40 on their next observed submission (99.52%). The observed rate excludes non-submitters. Weight alone cannot establish why this happened or what the assignment was for. We found this group after inspecting outcomes and trying a zero-mark split, so treat it as a hypothesis only. No rows were removed from the original contest.

## Reproduction

Use the [SB04 environment and original data](../sb04/README.md) plus llama-cpp-python 0.3.38 CPU, diskcache 5.6.4 and Jinja2. Place data.zip and the official Q4_K_M files from [Qwen 0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) named 0.5.gguf and 1.5.gguf in a private directory. Code checks the model and data hashes. No hosted inference. From repo root with SDK and repo on PYTHONPATH run

    OPENBLAS_NUM_THREADS=1 python -m research.sb05.switch PRIVATE_DIR
    OPENBLAS_NUM_THREADS=1 python -m research.sb05.diagnostic PRIVATE_DIR/data.zip

Data attribution: Kuzilek, Hlosta & Zdrahal (2015), [Open University Learning Analytics Dataset](https://doi.org/10.24432/C5KK69), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), filtered and aggregated. Never commit private inputs or snapshots.

The first launch failed on unsupported context manager syntax. A second attempt was interrupted before scoring because this binding leaves the default scores array unpopulated. The corrected run reads live logits from the evaluation context, checks finite distinct A/B logits and averages the pass probabilities from both label orders. We condition on two tokens, so these are prompt-dependent forecasts. Order gap means mean absolute change in probability when the labels swap. Hardware and runtime can affect floating point results.

[Technical rehearsal](REHEARSAL.md) · [Proposed independent review](REVIEW.md). No school discussion or external agreement is implied.
