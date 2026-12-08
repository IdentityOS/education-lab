# IdentityOS Education Lab v0.2

Research prototype: empirical, stochastic human learner behavior modeling. Not a model of the human brain, validated age-specific development, causal learning, or native IdentityOS runtime integration.

## Run

Python 3.10+ recommended. Install requirements, provide the ASSISTments 2009–2010 skill-builder CSV locally, and run:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_engine.py
python evaluate.py /path/to/skill_builder_data.csv --out results_v02.json
python build_report.py
```

Do not commit the raw data or fitted donor buckets. No dataset or individual student identifiers are included. Dataset page: https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010 . The aggregate dataset hash is in the results for reproducibility.

## Architecture

Learner state tracks cumulative responses, per-skill response counts, last skill response and prior hint use. Training learns empirical conditional distributions of joint correctness, response time, hints and attempts. Cross-fitted training difficulty and hierarchical backoff reduce sparse bins. A learner samples jointly from training events conditioned on its own generated history. Learners have separate RNG and state; serialization preserves exact continuation. Classroom policies select items independently of held-out outcomes; they do not model causal teaching effects.

## Results and release gate

See PROTOCOL.md for the criteria committed before execution, results_v02.json for all five replicates, and report.html for the human-readable report. History improves normalized trajectory error relative to the item-only sampler on both splits. It passes 14/15 targets on student holdout and 9/15 on school holdout. Full fidelity gate **NOT PASSED**. No tuning against these test results was performed. These are descriptive engineering tolerances, not accepted scientific standards.

The held-out schedule supplies skill/item sequence and length, which may reflect real tutor decisions based on earlier answers. It does not supply any real held-out answers, response times, hints, or attempts to the generator. A separate teacher-driven demo generates its own schedule; its correctness rates are not learning gains, since the model has no independent causal mastery ground truth. Student split reuses the v0.1 test cohort; school split uses distinct schools but this is still the same source dataset. One fixed school split and five simulation seeds do not establish population-level generalizability. No verified age, affect, attention, fatigue, forgetting by elapsed time, or neural processes are available here.

## Next gate

Investigate excessive feedback amplification with a separate development split, establish distinct stable learner variation and state dynamics, then evaluate on fresh schools/datasets. Test independent item selection, skill acquisition and long-term retention only once relevant observations are available. Keep deployment and educational effectiveness claims out of scope until independently validated.

## v0.3 experimental branch

See `PROTOCOL_V03.md`, `V03_FINDINGS.md`, `results_v03.json` and `report_v03.html`. The v0.3 model is a statistical trait/state prototype; it failed the prespecified improvement and full fidelity gates. Do not substitute it for v0.2 as the reference model.

```sh
python -m unittest discover -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python evaluate_v03.py /path/to/skill_builder_data.csv --out results_v03_fresh.json
```

The optional `--resume` flag reuses completed splits in the supplied output file; only use with the same code, data, and protocol. The previous results remain in the repository for comparison. No external validation or native IdentityOS integration is claimed.

## v0.3.1 calibration research
See [protocol](PROTOCOL_V031.md), [findings](V031_FINDINGS.md) and [aggregate results](results_v031.json). Run `python evaluate_v031.py /path/to/skill_builder_data.csv` and `python -m unittest discover -v`. v0.2 remains the reference; adjusted-10 is a diagnostic candidate only.

## v0.5 intervention prediction and native continuity

See [protocol](PROTOCOL_V05.md), [findings](V05_FINDINGS.md) and [aggregate results](results_v05.json). The reference learner is unchanged. The committed numbers are an exploratory policy simulation, not human intervention effects.

Native equivalence is measured against IdentityOS SDK 2.1.0 pinned to `91ae328e69b3edf14491ac85c8e3b27ed5fd661f`. Each matched profile is a real identity, each arm is an independent fork, and a fresh interpreter resumes and commits the forks. Event, checkpoint and aggregate traces are compared exactly.

```sh
# isolated environment (never the production identity store)
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install 'identityos @ git+https://github.com/IdentityOS/IdentityOS.git@91ae328e69b3edf14491ac85c8e3b27ed5fd661f'

# 30 -> 100 -> 1024 matched profiles using a locally obtained CSV
CSV=/path/to/skill_builder_data.csv PYTHON=.venv/bin/python ./run_native_scale.sh
python summarize_native.py /tmp/opencode/iel-native-runs/p*-result.json --out results_v05_native.json
python build_native_report.py results_v05_native.json --out NATIVE_EQUIVALENCE.md
```

External validation remains blocked on an independent custodian: see [dataset acquisition](DATASET_ACQUISITION.md), [custodian protocol](CUSTODIAN_PROTOCOL.md) and the [intervention support matrix](INTERVENTION_SUPPORT.md). No outcome-bearing file has been opened, and no specific trial outcome has been observed.

Full-scale acceptance passed: 4,096 identities, 3,072 trajectories, 77,184 events.
See `results_v05_native_audit.json` and `NATIVE_PERFORMANCE_NOTES.md`. The real
SDK stale-checkpoint regression is included in the 92-test suite. Actual trial
prediction still requires the complete outcome-free parameters listed in
`TRIAL_PREDICTION_REQUIREMENTS.md`; intervention labels alone are insufficient.

The ASSISTments terms prohibit commercial use and redistribution; collaborators must obtain the data from the original source. No raw data, student identifiers, donor pools, individual traces, checkpoints or identity store files belong in Git.
