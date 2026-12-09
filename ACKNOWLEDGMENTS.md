# Acknowledgments and research provenance

IdentityOS Education Lab builds on the work of educators, students, researchers, platform maintainers and open-source contributors who made rigorous study of learning possible. Their contributions are distinct from IEL's own implementation. We thank the teachers, learners and researchers who contributed to the historical educational records, without attempting to identify individual participants.

## Data and foundational work

### ASSISTments historical Skill Builder data (2009–2010)

We acknowledge the ASSISTments team, Worcester Polytechnic Institute (WPI) and The ASSISTments Foundation for the educational research platform and access to historical data.

- Exact dataset page requested by the provider: https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010
- Source file used by the current empirical work: `skill_builder_data.csv`, SHA-256 `f22e3fb7872c1784ce93b0f9ebabbe0cbcac4f896fd8b4a11667b9715d77dbdc`. The source is the original release with known duplicated records; IEL's cleaning procedure is documented in the research branches.
- Provider-requested platform citation: Feng, M., Heffernan, N. T., & Koedinger, K. R. (2009). *Addressing the assessment challenge in an Intelligent Tutoring System that tutors as it assesses*. User Modeling and User-Adapted Interaction, 19, 243–266. This paper describes the platform; it is not a report using the 2009–2010 dataset.
- General historical data terms: https://sites.google.com/site/assistmentsdata/termsofuseforusingdata

### Independent randomized-intervention dataset (E-TRIALS)

Thank you to the E-TRIALS team, WPI, The ASSISTments Foundation, and the researchers who designed and conducted these experiments. This dataset is acquired for prospective noncommercial validation; no independent trial effect has yet been scored.

- Ethan Prihar, Manaal Syed, Korinn Ostrow, Stacy Shaw, Adam Sales, and Neil Heffernan (2022). *Exploring Common Trends in Online Educational Experiments*. Proceedings of the 15th International Conference on Educational Data Mining. Bibliographic record: https://eric.ed.gov/?id=ED624051
- Dataset: *Exploring Common Trends in Online Educational Experiments Data*, https://doi.org/10.17605/OSF.IO/59SHV
- Terms: https://www.etrialstestbed.org/resources/terms-of-use and the dataset's own license.txt (acquisition and license review recorded in PR #13).
- Platform background: Heffernan, N. T., & Heffernan, C. L. (2014). *The ASSISTments Ecosystem: Building a Platform that Brings Scientists and Teachers Together for Minimally Invasive Research on Human Learning and Teaching*. International Journal of Artificial Intelligence in Education, 24, 470–497. https://doi.org/10.1007/s40593-014-0024-x

We do not redistribute source datasets. A citation does not imply that any of these researchers is a collaborator or endorses IEL. Future authors must disclose any prior exposure to trial results; bibliographic attribution is not proof of blinding.

## Infrastructure and standards

- [IdentityOS contributors](https://github.com/IdentityOS/IdentityOS): portable identity runtime, persistence and branching infrastructure. Native experiments pin revision `91ae328e69b3edf14491ac85c8e3b27ed5fd661f` (SDK 2.1.0); the package is installed separately.
- [TimeBack platform team](https://docs.platform.timeback.com/): documented developer sandbox used for interoperability research, not an Alpha partnership or endorsement.
- [1EdTech Consortium](https://www.1edtech.org/): Caliper Analytics, OneRoster and CASE standards used in the integration. Their specifications and marks are not relicensed here.
- Python and open-source dependencies: retain upstream licenses and attribution notices. Record exact versions in each research release; use dependency inventory rather than implying ownership of dependencies.

## Credit future contributors

Recognize actual contributions with consent: authorship for substantial scholarly contributions and accountability, acknowledgments for other contributions, and CRediT roles where appropriate (https://credit.niso.org/). Cite the source of every dataset, method, benchmark, code dependency and borrowed figure. Do not imply authorship, funding, affiliation or endorsement merely from a citation or outreach email.

When publishing work using ASSISTments, include the exact source URL/DOI and requested references, and notify the E-TRIALS team at etrials@assistments.org with the publication citation/link, as requested on the provider's data pages. Track that notification in the release record; do not claim a publication has been sent until verified.
## Apprentice Learner fraction research

- Christopher J. MacLellan, Erik Harpstead, Rony Patel, and Kenneth R.
  Koedinger, [The Apprentice Learner architecture: Closing the loop between
  learning theory and educational data](https://files.eric.ed.gov/fulltext/ED592732.pdf),
  EDM 2016, pp. 151–158. Research reference for the two historical fraction
  studies; the new protocol is a conceptual replication.
- Christopher J. MacLellan, Erik Harpstead, and Daniel Weitekamp,
  [AL_Core](https://github.com/apprenticelearner/AL_Core/tree/2fab6e57835b6eb3dfa8ced7b0e60379466bb90c)
  (MIT), and Daniel Weitekamp,
  [AL_Train](https://github.com/apprenticelearner/AL_Train/tree/63e9a4d1a7c3b5a6add3c690b58117be7549832e)
  (MIT). The research adapter invokes the genuine upstream learner via a
  dependency and independently implements checkpointing. See
  [upstream notices](apprentice_learner/UPSTREAM_NOTICES.md) and the
  [research report](APPRENTICE_LEARNER_REPORT.md) for dependencies, exact
  revisions and data-use boundaries. No endorsement is implied.

## TutorGym

We acknowledge Daniel Weitekamp, Momin Siddiqui and Christopher MacLellan for *TutorGym: A Testbed for Evaluating AI Agents as Tutors and Students* (AIED 2025), https://arxiv.org/abs/2505.01563, and the MIT-licensed [TutorGym source](https://github.com/Teachable-AI-Lab/tutor_gym), pinned to `772f5cdca5dd9b583696af10043de7ee8cdcd23e` in our new synthetic-only integration. Upstream is a separate dependency. We do not claim their endorsement, replicate their published results, or redistribute educational datasets. The [closed-loop benchmark](integrations/tutorgym/README.md) describes the exact scope.
