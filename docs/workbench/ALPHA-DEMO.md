# Alpha School demonstration (2027-03-04)

**Status:** listening and question-finding meeting. Logistics confirmed. No
partnership, pilot, student access or data-access agreement exists. Do not imply
otherwise in the room or in follow-up notes.

**Goal:** show a real, executable research workbench in under 12 minutes and ask
the school which instructional questions and outcomes actually matter. The
meeting is successful if we leave with better questions and constraints, not with
a signed pilot.

## Pre-flight (the day before)

```sh
git clone https://github.com/IdentityOS/education-lab
cd education-lab
git switch integration/research-workbench-v1   # or main after merge
python -m venv .venv && . .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
python -m unittest discover -s tests -v
python -m workbench doctor
```

Pre-run the slower artifacts so the live segment is quick:

```sh
python -m workbench reproduce --experiment IEL-011 --out /tmp/demo-iel011
python -m workbench human --data-dir /path/to/etrials --out /tmp/demo-human
```

If the E-TRIALS data is not available on the demo machine, use the committed
aggregate artifacts in `workbench/human/results/etrials-retro-1/` and say clearly
that raw records are not present and are not redistributable.

Fallback: everything below except the live IEL-009 run can be shown from committed
reports and manifests if the machine, projector or network fails.

## Agenda (12 minutes)

1. **What this is (1 min).** A workbench that freezes an experiment, runs the
   real code, records provenance, and refuses to run when data or dependencies
   are missing. It is not a model of your students.
2. **Registry (1 min).** `python -m workbench registry` — 11 experiments, their
   evidence tiers and verified status. Point out the two R1-candidates and the six
   R2 entries that block on restricted data.
3. **Live run (3 min).** `python -m workbench reproduce --experiment IEL-009 --out /tmp/live-iel009`.
   Open the generated `manifest.json` and `report.md`: config digest, git commit,
   command log, output hashes, limitations. This is a synthetic known-truth
   experiment; it shows execution, not classroom effect.
4. **The negative result (2 min).** Open `/tmp/demo-iel011/report.md`. IEL-011's
   safety gate fails at 11.76% wrong confident decisions; the guard costs 6–7×
   more learners. The workbench preserves the failure instead of tuning it away.
5. **Human benchmark (2 min).** Show `/tmp/demo-human/report.md`: 44 public
   experiments, whole-experiment split, ridge metadata 17/21 material sign predictions; the post-hoc constant-positive diagnostic is 16/21 and balanced accuracy is 66.9%. The 21 material contrasts arise from 10 experiments. Do not claim superiority; raw-source quality and orientation checks remain outstanding. Say the evidence class out loud:
   **retrospective, public since 2021, inspected aggregates during feasibility,
   not prospective validation, not a classroom claim.**
6. **External learner (1 min).** `python -m workbench learner-demo --learner pybkt`
   — a real MIT-licensed BKT package trained through the common interface on a
   synthetic fixture. It is an integration test, not evidence that BKT models
   your students.
7. **Questions (2 min).** Ask, do not pitch:
   - Which instructional contrasts do you already run that you genuinely do not
     know the answer to?
   - What outcome would change a teacher's decision, and when is it measured?
   - What would make an external research tool untrustworthy or unusable here?
   - Which constraints (time, privacy, scheduling, devices) would kill a study
     before it started?

## Exact wording for claims

Use:

- "We can execute and reproduce our synthetic experiments from one command."
- "We have a retrospective benchmark on public data; it is not prospective."
- "Our safety guard failed a prespecified gate, and we kept the failure."
- "We do not have human validation, a partner, or permission to use student data."

Do not use:

- "validated", "classroom-ready", "proven to improve learning", "62.5% ready",
  "partnership", "pilot agreed", or any claim that a model is safe for children.

## After the meeting

- Record questions and constraints in a dated note; no student-level data.
- Send only materials the school asks for; no mass outreach.
- If they express interest, the next step is a written, mutually agreed scoping
  conversation with their constraints and approvals — not a data request.
- Update `docs/READINESS-TRACKER.md` only for what actually happened. A meeting is
  not a partnership and does not promote milestone 5.
