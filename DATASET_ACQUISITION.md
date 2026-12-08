# External dataset acquisition — E-TRIALS / ASSISTments (OSF 59SHV)

Retrieved: 2026-12-08. This document is metadata only. It contains no student
records, no outcomes, and no dataset contents.

## Source

- OSF project: <https://osf.io/59shv/>
- DOI: `10.17605/OSF.IO/59SHV`
- Title: *Exploring Common Trends in Online Educational Experiments Data*
- Public project, category `data`, created 2021-09-29, modified 2026-08-10.
- Associated research: Prihar et al., *Exploring Common Trends in Online
  Educational Experiments*, EDM 2022 (paper file present but **not opened**).

## License

`license.txt` was read because licensing must be verified. Its terms:

- cite ASSISTments and the specific dataset (use the DOI) in any public release;
- no commercial use;
- make outcomes publicly available;
- no de-anonymization attempts;
- **do not redistribute the data**; collaborators must obtain it from the
  original source;
- no guarantees of quality or permanence; indemnity clause.

Consequence for this repository: the dataset and any derived per-student data
stay out of Git. Only code and aggregate, non-identifying artifacts may be
committed. Citation is required in any publication.

## File inventory (unopened)

All eight files were downloaded to a restricted local directory (mode `0700`,
files `0600`) and verified byte-for-byte against OSF's published SHA-256 values.
None were extracted, parsed, or displayed.

| File | Bytes | SHA-256 | Status |
|---|---:|---|---|
| `processed_experiment_data.csv` | 20,286,372 | `1b56be212c48d3345d231ac1e7f70ffa86d8dedca68883728618119a3c1169be` | unopened (likely outcome-bearing) |
| `license.txt` | 1,925 | `a96e80989329c5fa4045541ffea68df4b3279e39235fac491d553289b49902b4` | **read** |
| `experiment_dataset_2021-09-23.zip` | 83,124,379 | `06d8c992c9600781dc1c7c80690e29ec46588df260aea9a44ef16b7d083266ea` | unopened |
| `experiment_descriptions.csv` | 7,135 | `9812707113e07e15e2a7b5a72aa7977a6558fe770166be27eb68a74ac71c5c07` | unopened (candidate design source) |
| `Exploring Common Trends in Online Educational Experiments.pdf` | 1,274,203 | `9eff69935da6f18068bed28e597d9d8889ad7ac119b7e44cb480026159923f39` | unopened (outcome-bearing publication) |
| `experiment_conditions.csv` | 7,685 | `53b61f1373e2084aa66ae9e8c605e51c1ec6793915b84cf41664a3b688e5cd47` | unopened (candidate design source) |
| `experiment_dataset_2021-09-23_description.pdf` | 59,664 | `7ee3bdf54712cc47289f5528e093a36879c5d673df5ddfc67257b2b0fbd2ae77` | unopened |
| `problem_type_ids.csv` | 187,464 | `cc72bd47ad3a8937b9ecd027eb2ec3f24fd59b869d2c5c44a7e571d90abb887b` | unopened |

The OSF hash for each file matched the downloaded bytes exactly:

```text
OK processed_experiment_data.csv
OK license.txt
OK experiment_dataset_2021-09-23.zip
OK experiment_descriptions.csv
OK Exploring Common Trends in Online Educational Experiments.pdf
OK experiment_conditions.csv
OK experiment_dataset_2021-09-23_description.pdf
OK problem_type_ids.csv
```

## Blinding boundary

Only `license.txt` was opened. The paper, the processed outcomes CSV, the zip,
and both candidate design CSVs were **not** opened, extracted, or parsed. No
outcome value, arm mean, treatment effect, or experimental result from this
dataset has been observed in this work.

This is deliberate: the prediction protocol must be frozen before outcomes are
visible. Consequently no trial-level predictions were generated, because no
outcome-free design manifest is available yet.

**Separate files do not establish blinding, and neither does a prompt.** The
`experiment_descriptions.csv` and `experiment_conditions.csv` files are
plausible design sources, but they may contain outcome-adjacent summaries. Only
an independent custodian can certify them as outcome-free and produce the design
manifest. That procedure is defined in `CUSTODIAN_PROTOCOL.md`.

## Reproduction

```bash
# metadata only, no file contents
curl -sS https://api.osf.io/v2/nodes/59shv/
curl -sS https://api.osf.io/v2/nodes/59shv/files/osfstorage/
curl -sS https://api.osf.io/v2/nodes/59shv/identifiers/

# verify local copies against the published hashes
python - <<'PY'
import json, hashlib, pathlib
f = json.load(open('api_nodes_59shv_files_osfstorage_.json'))
for item in f['data']:
    name = item['attributes']['name']
    want = item['attributes']['extra']['hashes']['sha256']
    got = hashlib.sha256((pathlib.Path('files') / name).read_bytes()).hexdigest()
    print(name, got == want)
PY
```

Local copies live under `~/.local/share/iel-restricted/osf-59shv/` and are never
committed.
