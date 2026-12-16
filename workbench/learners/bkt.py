"""External Bayesian Knowledge Tracing adapter using pyBKT.

pyBKT is an independent, MIT-licensed implementation of Bayesian Knowledge
Tracing. The adapter is intentionally optional: the rest of the workbench is
stdlib-first, and this integration runs only when pyBKT and pandas are installed.
"""
from __future__ import annotations

import random

from .base import MissingDependency, Prediction


class BKTLearner:
    name = "pybkt"
    source = "https://pypi.org/project/pyBKT/ (pyBKT 1.5.0)"
    license = "MIT"
    scope = "Knowledge tracing on sequential skill-response data. Not an instructional-effect estimator."

    def __init__(self):
        self.model = None
        self.rows = None
        self.heldout = None
        self.seed = 0
        self._fitted = False

    def initialize(self, seed: int = 0, rows: list[dict] | None = None) -> None:
        self.seed = seed
        self.rows = rows if rows is not None else self._synthetic_rows(seed)
        # Hold out the final response for each user.
        self.heldout = []
        self._sequences = {}
        train = []
        by_user = {}
        for row in self.rows:
            by_user.setdefault(row["user_id"], []).append(row)
        for user, user_rows in by_user.items():
            ordered = sorted(user_rows, key=lambda r: r["order_id"])
            self._sequences[user] = ordered
            train.extend(ordered[:-1])
            self.heldout.append(ordered[-1])
        self._train_rows = train
        self._fit()

    def _synthetic_rows(self, seed: int, users: int = 120, steps: int = 20) -> list[dict]:
        rng = random.Random(seed)
        rows = []
        for user in range(users):
            mastery = rng.uniform(0.1, 0.5)
            for step in range(steps):
                p = 0.2 + 0.66 * mastery
                correct = int(rng.random() < p)
                rows.append({"user_id": user, "skill_name": "fraction", "order_id": step, "correct": correct})
                mastery = min(0.99, mastery + (0.12 if correct else 0.04))
        return rows

    def _fit(self) -> None:
        try:
            import pandas as pd
            from pyBKT.models import Model
        except Exception as exc:  # pragma: no cover - depends on optional env
            raise MissingDependency(
                "pyBKT integration requires pandas and pyBKT; install with "
                "`python -m pip install pandas pyBKT`"
            ) from exc
        frame = pd.DataFrame(self._train_rows)
        self.model = Model(seed=self.seed, num_fits=1)
        self.model.fit(data=frame, skills=["fraction"])
        self._fitted = True

    def observe(self, event: dict) -> None:
        # pyBKT is batch-fitted in this adapter; single observations are stored
        # for provenance but do not silently refit a frozen model.
        if not hasattr(self, "_events"):
            self._events = []
        self._events.append(event)

    def predict(self, context: dict) -> Prediction:
        if not self._fitted:
            raise RuntimeError("BKTLearner must be initialized before prediction")
        import pandas as pd

        row = {
            "user_id": context.get("user_id", 0),
            "skill_name": context.get("skill_name", "fraction"),
            "order_id": context.get("order_id", 0),
            "correct": context.get("correct", 0),
        }
        pred = self.model.predict(data=pd.DataFrame([row]))
        p = float(pred["correct_predictions"].iloc[0])
        return Prediction(probability=p, uncertainty={"method": "pyBKT posterior"}, label="correct" if p >= 0.5 else "incorrect")

    def evaluate(self) -> dict:
        import pandas as pd

        # Prediction at each row uses only earlier rows for that skill, so we
        # score the held-out final response inside its own sequence rather than
        # presenting it as an isolated first observation.
        full = [row for user in sorted(self._sequences) for row in self._sequences[user]]
        frame = pd.DataFrame(full)
        pred = self.model.predict(data=frame)
        frame["prediction"] = pred["correct_predictions"].astype(float).to_numpy()
        last = frame.sort_values(["user_id", "order_id"]).groupby("user_id").tail(1)
        probs = last["prediction"].astype(float).tolist()
        truth = [int(x) for x in last["correct"].tolist()]
        brier = sum((p - y) ** 2 for p, y in zip(probs, truth)) / len(truth)
        accuracy = sum((p >= 0.5) == bool(y) for p, y in zip(probs, truth)) / len(truth)
        return {
            "n_heldout": len(truth),
            "accuracy": accuracy,
            "brier": brier,
            "mean_probability": sum(probs) / len(probs),
            "observed_rate": sum(truth) / len(truth),
            "fitted_parameters": self._parameters(),
        }

    def _parameters(self) -> dict:
        try:
            params = self.model.params()
        except Exception:
            return {}
        if hasattr(params, "to_dict"):
            try:
                params = params.to_dict()
            except Exception:
                pass
        out = {}
        for key, value in params.items():
            out[str(key)] = value if isinstance(value, (int, float, str)) else str(value)
        return out

    def state(self) -> dict:
        return {"fitted": self._fitted, "n_train": len(self._train_rows) if self._fitted else 0}

    def metadata(self) -> dict:
        return {
            "name": self.name,
            "source": self.source,
            "license": self.license,
            "scope": self.scope,
            "external": True,
            "optional_dependencies": ["pandas", "pyBKT"],
        }
