# Apprentice Learner CI scope

The standard Python CI imports Python packages during unittest discovery.
This branch requires NumPy even to import its adapter; its actual research
tests use pytest. The root requirements file is absent on this branch.

CI explicitly installs the dependency-light adapter test requirements on
Python 3.11 and runs both the existing unittest suite and the adapter pytest
suite, with skip reasons printed. Synthetic graph, scoring, checkpoint
rejection and namespace tests run without the external research dataset.
The real pinned IdentityOS SDK is installed for store-guard tests.

This gate does not download the upstream fraction graph or install AL_Core.
Tests requiring those prerequisites are intentionally marked skipped by the
existing fixtures. A passing gate does not establish upstream learning,
historical experiment reproduction, or native cognitive-state equivalence.
Run the separate full reproduction commands in APPRENTICE_LEARNER_REPORT.md
with authorized local artifacts for those claims. Do not substitute a skip
for the full research acceptance gate. No real data, fitted checkpoints, or
participant traces belong in CI.
