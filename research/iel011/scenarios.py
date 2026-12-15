"""Frozen scenario definitions for IEL-011.

Development worlds (Bank D) are used only to check that the implementation
behaves as specified. Confirmation worlds (Banks M and N and the structural
scenarios) were fixed in the protocol commit before any confirmation outcome
was generated. Do not edit after the protocol digest is committed.
"""
from __future__ import annotations

import core as c

PRIOR_M = (0.25, 0.60)


def development_worlds():
    """Implementation-check worlds. Not used for any reported gate."""
    return {
        "bank": "D",
        "worlds": list(c.BANK_D),
        "group": "development",
    }


def confirmation_in_bank():
    return {
        "M": list(c.BANK_M),
        "N": list(c.BANK_N),
    }


def misspecified_worlds():
    """Structurally misspecified worlds, each with a stated mechanism.

    Every entry is outside the fitted bank's hypothesis class. Scenario
    parameters were chosen to make the mechanism practically meaningful
    (|effect| >= 5 pp where possible); they were fixed before execution.
    """
    return [
        c.World(
            T=0.30,
            r=0.85,
            s=0.30,
            prior=PRIOR_M,
            forgetting=0.03,
            name="S1-forgetting",
        ),
        c.World(
            T=0.32,
            r=0.50,
            s=0.40,
            prior=PRIOR_M,
            dose_ret=((2, 0.95), (4, 0.75), (8, 0.35)),
            name="S2-dose-dependent-retention",
        ),
        c.World(
            T=0.22,
            r=0.92,
            s=0.0,
            prior=PRIOR_M,
            mix=((0.5, 0.08), (0.5, 0.38)),
            name="S3-heterogeneous-learners",
        ),
        c.World(
            T=0.34,
            r=0.90,
            s=0.40,
            prior=PRIOR_M,
            noise=0.10,
            name="S4-observation-noise",
        ),
        c.World(
            T=0.36,
            r=0.80,
            s=0.0,
            prior=PRIOR_M,
            missing_delayed=0.25,
            name="S5-missing-delayed-outcomes",
        ),
        c.World(
            T=0.34,
            r=0.35,
            s=0.50,
            prior=PRIOR_M,
            name="S6-fast-acquisition-low-retention",
        ),
        c.World(
            T=0.22,
            r=0.55,
            s=0.40,
            prior=(0.55, 0.80),
            name="S7-distribution-shift",
        ),
    ]


def small_effect_worlds():
    """Effects too small for a defensible practical decision.

    Reported separately. Never used to claim safety or accuracy.
    """
    return [
        c.World(T=0.12, r=0.90, s=0.60, prior=PRIOR_M, name="E1-near-null"),
        c.World(T=0.24, r=0.70, s=0.60, prior=PRIOR_M, name="E2-small-negative"),
        c.World(
            T=0.22,
            r=0.85,
            s=0.0,
            prior=PRIOR_M,
            mix=((0.5, 0.04), (0.5, 0.44)),
            name="E3-near-null-heterogeneous",
        ),
    ]


def guard_parameters():
    """Prespecified guard settings and their justification.

    The guard is a one-sided 95% z-test on the direct A-B difference. With a
    12 pp contradiction, 160 learners per arm gives about 78% power
    (SE ~= 0.05, z ~= 2.40, critical 1.645). 320 direct learners is therefore
    the smallest defensible floor for detecting a gross contradiction; it is
    not selected to optimise a gate.
    """
    return dict(guard_min_direct=320, guard_z=1.645)
