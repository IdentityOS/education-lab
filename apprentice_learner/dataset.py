"""Loader and canonical task reconstruction for the upstream fraction dataset.

The upstream repository ships ``AL_Train/examples/gt-frac.txt``: one JSON object
per line describing a reachable state of a fraction-arithmetic problem.  The
file is research data and is deliberately **not** vendored into this
repository.  Point ``AL_FRACTION_GT`` at a local copy (for example inside an
upstream ``AL_Train`` clone) or pass ``path`` explicitly.

Each record has:

* ``problem`` - e.g. ````AD_7/13+9/11```` (problem type prefix ``AD``/``AS``/``M``)
* ``state``    - element id -> attribute dict (including ``value``)
* ``hist``     - SAI steps already completed in this record's prefix
* ``sais``     - SAI steps still reachable from this state

The file enumerates reachable states, not a single student trace.  Different
records show that some steps are incomparable (for example ``conv_den1`` and
``conv_den2`` can be completed in either order).  The reachable states
therefore define a partial order: within each record every completed ``hist``
step precedes every remaining ``sais`` step, and consecutive ``hist`` steps are
also ordered.  We recover a canonical demonstration with a topological sort of
that graph, breaking ties by the upstream solution priority.

The reconstruction is validated: every ``(selection, value)`` pair must appear
in the canonical order, and the order must respect every derived precedence
edge (see ``validate`` and ``tests/test_dataset.py``).
"""

from __future__ import annotations

import collections
import copy
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

# Upstream solution priorities for the fraction tutor.  Lower runs first.
STEP_PRIORITY: Dict[str, int] = {
    "check_convert": 0,
    "conv_den1": 1,
    "conv_den2": 2,
    "conv_num1": 3,
    "conv_num2": 4,
    "ans_num": 5,
    "ans_den": 6,
    "done": 7,
}

PROBLEM_TYPES = ("AD", "AS", "M")

DEFAULT_ENV_VAR = "AL_FRACTION_GT"


class DatasetError(RuntimeError):
    """Raised when the local fraction dataset is missing or malformed."""


def resolve_path(path: Optional[str | os.PathLike[str]] = None) -> Path:
    if path is not None:
        candidate = Path(path)
    else:
        env = os.environ.get(DEFAULT_ENV_VAR)
        if not env:
            raise DatasetError(
                "fraction dataset not configured: set %s or pass path= "
                "pointing at an upstream AL_Train/examples/gt-frac.txt"
                % DEFAULT_ENV_VAR
            )
        candidate = Path(env)
    if not candidate.is_file():
        raise DatasetError("fraction dataset not found at %s" % candidate)
    return candidate


@dataclass(frozen=True)
class Step:
    """One canonical demonstration step."""

    selection: str
    value: object

    @property
    def is_done(self) -> bool:
        return self.selection == "done"


@dataclass
class FractionTask:
    problem: str
    steps: Tuple[Step, ...]
    states: Tuple[Dict[str, Dict[str, object]], ...]
    alternatives: Tuple[Tuple[Step, ...], ...]

    @property
    def initial_state(self):
        return copy.deepcopy(self.states[0])

    @property
    def problem_type(self) -> str:
        return self.problem.split("_", 1)[0]


class FractionDataset:
    """Parsed fraction dataset with reconstruction and split helpers."""

    def __init__(self, records: Iterable[dict]):
        self._by_problem: Dict[str, List[dict]] = collections.defaultdict(list)
        for record in records:
            for key in ("problem", "state", "hist", "sais"):
                if key not in record:
                    raise DatasetError("record missing %r" % (key,))
            self._by_problem[record["problem"]].append(record)

    @classmethod
    def load(cls, path: Optional[str | os.PathLike[str]] = None) -> "FractionDataset":
        resolved = resolve_path(path)
        records = []
        with resolved.open("r", encoding="utf-8") as handle:
            for lineno, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise DatasetError(
                        "invalid JSON on line %d of %s" % (lineno, resolved)
                    ) from exc
        if not records:
            raise DatasetError("fraction dataset is empty: %s" % resolved)
        return cls(records)

    # -- problem access -----------------------------------------------------

    @property
    def problems(self) -> List[str]:
        return sorted(self._by_problem)

    def records_for(self, problem: str) -> List[dict]:
        return list(self._by_problem[problem])

    def problem_types(self) -> List[str]:
        return sorted({p.split("_", 1)[0] for p in self._by_problem})

    # -- reconstruction -----------------------------------------------------

    @staticmethod
    def _as_pair(entry) -> Tuple[str, object]:
        return (entry[0], entry[1])

    @staticmethod
    def _sai_pair(sai: dict) -> Tuple[str, object]:
        return (sai["selection"], sai["inputs"].get("value"))

    def _step_pairs(self, problem: str) -> Dict[str, set]:
        selection_values: Dict[str, set] = collections.defaultdict(set)
        for record in self._by_problem[problem]:
            for pair in record["hist"]:
                selection_values[pair[0]].add(pair[1])
            for sai in record["sais"]:
                selection_values[sai["selection"]].add(sai["inputs"].get("value"))
        return selection_values

    def _precedence(self, problem: str) -> Dict[Tuple[str, object], set]:
        """Derive the *consistent* partial order over ``(selection, value)``.

        Records disagree about some orderings (any conversion step can come
        first), so a raw ``hist -> sais`` graph contains cycles.  Two steps are
        only ordered when at least one record places the first before the second
        and **no** record places the second before the first.  Mutually
        incomparable steps are resolved by ``STEP_PRIORITY``.
        """
        observations: Dict[Tuple[tuple, tuple], int] = collections.Counter()
        for record in self._by_problem[problem]:
            hist = [self._as_pair(pair) for pair in record["hist"]]
            sais = [self._sai_pair(sai) for sai in record["sais"]]
            ordered_pairs = []
            ordered_pairs.extend(zip(hist, hist[1:]))
            ordered_pairs.extend(
                (before, after) for before in hist for after in sais
            )
            for before, after in ordered_pairs:
                if before != after:
                    observations[(before, after)] += 1

        edges: Dict[Tuple[str, object], set] = collections.defaultdict(set)
        for (before, after), count in observations.items():
            if observations.get((after, before), 0) == 0:
                edges[before].add(after)
        return edges

    def task(self, problem: str) -> FractionTask:
        if problem not in self._by_problem:
            raise KeyError(problem)
        selection_values = self._step_pairs(problem)
        pairs = [
            (selection, value)
            for selection, values in selection_values.items()
            for value in values
        ]
        if not pairs:
            raise DatasetError("problem %s has no reachable steps" % problem)
        pairs_set = set(pairs)
        edges = self._precedence(problem)
        # Drop edges that reference steps not present in the union.
        edges = {
            before: {after for after in after_set if after in pairs_set}
            for before, after_set in edges.items()
            if before in pairs_set
        }

        def priority(pair: Tuple[str, object]):
            return (STEP_PRIORITY.get(pair[0], 50), pair[0], str(pair[1]))

        # Kahn's algorithm with a priority queue implemented as a sorted list.
        indegree = {pair: 0 for pair in pairs}
        for before, after_set in edges.items():
            for after in after_set:
                indegree[after] += 1
        available = sorted(
            (pair for pair in pairs if indegree[pair] == 0), key=priority
        )
        ordered: List[Tuple[str, object]] = []
        while available:
            current = available.pop(0)
            ordered.append(current)
            for after in sorted(edges.get(current, ()), key=priority):
                indegree[after] -= 1
                if indegree[after] == 0:
                    available.append(after)
            available.sort(key=priority)
        if len(ordered) != len(pairs):
            raise DatasetError(
                "problem %s: precedence graph contains a cycle" % problem
            )
        reachable = collections.defaultdict(set)
        states = {}
        for record in self._by_problem[problem]:
            prefix = frozenset(map(self._as_pair, record["hist"]))
            reachable[prefix].update(map(self._sai_pair, record["sais"]))
            if states.setdefault(prefix, record["state"]) != record["state"]:
                raise DatasetError(f"conflicting states for the same prefix in {problem}")
        prefix = frozenset()
        alternatives = []
        canonical_states = []
        for pair in ordered:
            legal = reachable[prefix]
            if pair not in legal:
                raise DatasetError(f"canonical step unavailable at its prefix in {problem}")
            canonical_states.append(copy.deepcopy(states[prefix]))
            alternatives.append(tuple(Step(*entry) for entry in sorted(legal, key=priority)))
            prefix = prefix | {pair}
        return FractionTask(
            problem=problem,
            steps=tuple(Step(selection, value) for selection, value in ordered),
            states=tuple(canonical_states),
            alternatives=tuple(alternatives),
        )

    def initial_state(self, problem: str) -> Dict[str, Dict[str, object]]:
        for record in self._by_problem[problem]:
            if not record["hist"]:
                return copy.deepcopy(record["state"])
        raise DatasetError(f"problem {problem} has no empty-history record")

    def tasks(self) -> List[FractionTask]:
        return [self.task(p) for p in self.problems]

    # -- validation ---------------------------------------------------------

    def validate(self) -> Dict[str, int]:
        """Validate the canonical reconstruction against every record.

        Returns aggregate counts.  Raises ``DatasetError`` if a step is missing
        or if any derived precedence edge is violated by the canonical order.
        """
        checked = 0
        for problem in self.problems:
            steps = self.task(problem).steps
            canonical = [(s.selection, s.value) for s in steps]
            if len(canonical) != len(set(canonical)):
                raise DatasetError(
                    "problem %s: canonical order contains duplicate steps" % problem
                )
            index = {pair: i for i, pair in enumerate(canonical)}
            edges = self._precedence(problem)
            for before, after_set in edges.items():
                if before not in index:
                    raise DatasetError(
                        "problem %s: precedence source %r missing" % (problem, before)
                    )
                for after in after_set:
                    if after not in index:
                        raise DatasetError(
                            "problem %s: precedence target %r missing"
                            % (problem, after)
                        )
                    if index[before] >= index[after]:
                        raise DatasetError(
                            "problem %s: canonical order violates precedence %r -> %r"
                            % (problem, before, after)
                        )
            for record in self._by_problem[problem]:
                for pair in record["hist"]:
                    if (pair[0], pair[1]) not in index:
                        raise DatasetError(
                            "problem %s: hist step %r missing" % (problem, (pair,))
                        )
                for sai in record["sais"]:
                    if self._sai_pair(sai) not in index:
                        raise DatasetError(
                            "problem %s: sais step %r missing"
                            % (problem, self._sai_pair(sai))
                        )
                checked += 1
        return {"problems": len(self.problems), "records": checked}

    # -- splitting ----------------------------------------------------------

    def split(
        self, test_fraction: float = 0.2, seed: int = 0
    ) -> Tuple[List[str], List[str]]:
        """Deterministically split problems, stratified by problem type."""
        import random

        rng = random.Random(seed)
        by_type: Dict[str, List[str]] = collections.defaultdict(list)
        for problem in self.problems:
            by_type[problem.split("_", 1)[0]].append(problem)
        train: List[str] = []
        test: List[str] = []
        for problem_type in sorted(by_type):
            pool = by_type[problem_type][:]
            rng.shuffle(pool)
            k = max(1, int(round(len(pool) * test_fraction)))
            test.extend(pool[:k])
            train.extend(pool[k:])
        return sorted(train), sorted(test)
