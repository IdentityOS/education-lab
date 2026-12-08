# Educational data stewardship

IEL is currently an independent noncommercial research project with respect to ASSISTments-dependent research. Public availability is not a permission to redistribute or commercialize data. The software license is separate.

## Dataset registry

| Source | Current use | Access and reuse |
| --- | --- | --- |
| [ASSISTments 2009–2010 Skill Builder](https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010) | Empirical training and historical evaluation | Original provider's [historical terms](https://sites.google.com/site/assistmentsdata/termsofuseforusingdata); exact URL and Feng et al. citation required for publications. Source has duplicate records. |
| [E-TRIALS OSF 59SHV](https://doi.org/10.17605/OSF.IO/59SHV) | Acquired for prospective independent validation; outcomes not yet scored | [E-TRIALS terms](https://www.etrialstestbed.org/resources/terms-of-use) and dataset-specific license.txt; noncommercial, no redistribution, public outcomes, attribution, no re-identification. |
| TimeBack developer sandbox | Provisioned synthetic publisher-scoped integration fixtures | Platform terms and authorized scopes; no production students, no unrelated tenant access, no publication of credentials or fixture-level identifiers. |

Historical data terms prohibit sharing data and identification of participants. The modern ASSISTments/E-TRIALS terms also prohibit commercial use or reference to ASSISTments data. Apply the conservative noncommercial/no-redistribution boundary to both ASSISTments sources until written clarification from the provider establishes otherwise. Do not rely on the generic website's free-access language as commercial permission.

## Mandatory rules

1. Obtain datasets directly from the original source using the contributor's own applicable permissions. Record the exact revision/hash, source, terms, purpose, acquisition date and required attribution. Complete any required agreements or institutional/ethics review; do not assume a public download supplies every approval. No new human study may proceed without applicable approvals and consent.
2. Keep all educational records outside Git and public CI, in restricted local storage. Never commit or share student identifiers, raw files, source archives, per-student rows, fitted donor pools, individual trajectories, learned student-specific parameters, checkpoint stores, secrets or restricted data-derived artifacts. Synthetic non-identifying fixtures only in CI.
3. Do not try to identify students, teachers or other participants, including by combining data sources. If identification occurs, stop processing, quarantine the affected material, promptly notify the provider via an authorized secure channel (E-TRIALS: etrials@assistments.org; historical terms also identify nth@wpi.edu), delete affected data and related outcomes as required, and halt or redact any risky release. Do not post identifiable data in public issues.
4. Do not use or reference ASSISTments data or restricted derivatives for commercial purposes, including commercial demonstrations, product training or marketing. Commercial use of clean original software is distinct; any commercial research path using these data or derived assets needs separate written permission or suitably licensed replacement data. Review model artifacts and aggregate releases with the provider when rights are unclear.
5. Publicly report permissible positive, null and negative research findings, including methods, exclusions and limitations. Protect participant privacy and avoid unsafe small cells or identifying aggregates. Cite ASSISTments, the exact dataset URL/DOI, and requested paper(s); see ACKNOWLEDGMENTS.md. Do not redistribute raw data in the name of reproducibility. Share code, permitted aggregate evidence, reproducibility instructions and source links instead.
6. Review the provider terms before each new dataset use/release. New E-TRIALS studies and access have additional IRB and agreement requirements. The prospective historical validation here is not a claim that a new human-subjects study is approved.
7. For independent trial validation, keep outcomes under a genuinely independent custodian, log prior knowledge, and freeze predictions before unblinding. Never expose outcomes to prediction developers to improve benchmark scores.
8. New data releases or permissions require maintainer approval and source-specific review. Keep restrictions attached to derivative artifacts; a public code repository cannot override them.

Provider terms also include liability/indemnification provisions. Contributors should read the full applicable terms and obtain institutional or legal guidance before committing to agreements or using data beyond the existing research purpose.
