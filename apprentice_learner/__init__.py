"""Native IdentityOS integration for the genuine upstream Apprentice Learner.

This package adapts the upstream ``apprenticelearner/AL_Core`` implementation;
it does not reimplement the learner.  See ``APPRENTICE_LEARNER_REPORT.md`` for
pinned revisions, measured results and limitations.
"""

from .config import DEFAULT_CONFIG, ConfigurationError, build_agent, normalize_config
from .checkpoint import (
    CheckpointError,
    IncompatibleCheckpointError,
    UnsupportedCheckpointError,
    checkpoint,
    dumps,
    loads,
)
from .dataset import DatasetError, FractionDataset, FractionTask, Step
from .experiment import (
    PredictedStep,
    RunResult,
    evaluate_task,
    match_flags,
    predict,
    run,
    summarize,
    train_task,
)
from .native import (
    ApprenticeIdentityPopulation,
    NativeStoreError,
    StaleCheckpointError,
)

__all__ = [
    "DEFAULT_CONFIG",
    "ConfigurationError",
    "build_agent",
    "normalize_config",
    "CheckpointError",
    "IncompatibleCheckpointError",
    "UnsupportedCheckpointError",
    "checkpoint",
    "dumps",
    "loads",
    "DatasetError",
    "FractionDataset",
    "FractionTask",
    "Step",
    "PredictedStep",
    "RunResult",
    "evaluate_task",
    "match_flags",
    "predict",
    "run",
    "summarize",
    "train_task",
    "ApprenticeIdentityPopulation",
    "NativeStoreError",
    "StaleCheckpointError",
]
