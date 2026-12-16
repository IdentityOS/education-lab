# IEL v0.6.0-preview.1: Research Workbench

Research preview, not classroom-ready software or a validated learner. Integrates IEL-010 (#35), IEL-011 (#37), Workbench v1 (#38) and review/website/version documentation. Original learner versions remain separate.

## Why choose this version
- One research registry, CLI and local-only web interface; frozen configs, immutable run directories, provenance, compare and export.
- Three self-contained synthetic reproductions (IEL-009/010/011); independent scorer and genuine pyBKT 1.5.0 adapter on synthetic fixture.
- First retrospective E-TRIALS benchmark: 44 experiments, 73 contrasts; class A, not prospective validation. Read the [post-hoc audit](../workbench/BENCHMARK-AUDIT-2026-12-16.md).
- IEL-010 efficiency/mismatch and IEL-011 G2 safety (11.76% wrong confident) and G3 efficiency (undefined) remain failed. No independently scored human interventions, external reproductions, pilot or partnership.

## Run
```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r workbench/requirements-optional.txt
python -m workbench registry
python -m workbench reproduce --experiment IEL-009
python -m workbench learner-demo --learner pybkt
python -m workbench serve
```
Use local loopback only. Do not expose the workbench server to the Internet. The full [handoff](../workbench/HANDOFF.md) describes all commands. Obtain E-TRIALS data directly from the original source under its noncommercial/nonredistribution terms; no student records in releases. IEL-001/003 need pinned native dependencies; IEL-002/004–008 require authorized restricted data.

## Recovery and provenance
Original #35: a00691def6ffef001d2927071d7c26d181eefd55; #37: 838d32fb11bc405fd3a153f43c823aa62e0d81f7; #38: f6c4c099d1faf48bf8d6433bdf2a6b35445d5a59. The release tag identifies the final integrated main commit. For older architectures see the [version catalog](../VERSIONS.md). Never rewrite main to roll back. [IEL-010 original CI artifact checksums](../reviews/IEL-010-ARTIFACT-PROVENANCE.md).
