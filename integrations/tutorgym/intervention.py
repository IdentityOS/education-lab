"""Outcome-free paired intervention interface. Synthetic pilot, not a trial predictor."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, asdict
from typing import Protocol, Any

@dataclass(frozen=True)
class Design:
    name: str
    control: tuple
    treatment: tuple
    assessment: tuple
    seeds: tuple[int, ...]
    endpoint: str = "strict_solve_proportion"
    def validate(self):
        if not self.name or not self.control or not self.treatment or not self.assessment:
            raise ValueError("explicit nonempty arms and assessment required")
        if not self.seeds or len(set(self.seeds)) != len(self.seeds):
            raise ValueError("unique explicit seeds required")
        if self.endpoint != "strict_solve_proportion":
            raise ValueError("unsupported endpoint")
        def key(x): return json.dumps(x,sort_keys=True)
        if set(map(key,self.assessment)) & set(map(key,self.control+self.treatment)):
            raise ValueError("assessment overlaps practice")
    def digest(self):
        self.validate()
        return hashlib.sha256(json.dumps(asdict(self),sort_keys=True,separators=(",",":")).encode()).hexdigest()

class Adapter(Protocol):
    def initial(self, seed: int) -> Any: ...
    def fork(self, initial: Any) -> Any: ...
    def fingerprint(self, state: Any) -> str: ...
    def train(self, state: Any, tasks: tuple) -> Any: ...
    def assess(self, state: Any, tasks: tuple) -> list[bool]: ...

def execute(design: Design, adapter: Adapter):
    design.validate()
    pairs=[]
    for seed in design.seeds:
        initial=adapter.initial(seed); before=adapter.fingerprint(initial)
        arms=[adapter.fork(initial),adapter.fork(initial)]
        if any(adapter.fingerprint(a)!=before for a in arms):
            raise AssertionError("unmatched starting state")
        scores=[]; checkpoints=[]
        for arm,tasks in zip(arms,(design.control,design.treatment)):
            arm=adapter.train(arm,tasks); prior=adapter.fingerprint(arm)
            results=adapter.assess(arm,design.assessment)
            if len(results)!=len(design.assessment) or any(type(x) is not bool for x in results):
                raise ValueError("invalid assessment endpoint")
            if adapter.fingerprint(arm)!=prior: raise AssertionError("assessment mutated stored state")
            scores.append(sum(results)); checkpoints.append(prior)
        if adapter.fingerprint(initial)!=before: raise AssertionError("initial state mutated")
        if design.control==design.treatment and (scores[0]!=scores[1] or checkpoints[0]!=checkpoints[1]):
            raise AssertionError("identical arms diverged")
        pairs.append({"seed":seed,"control_solved":scores[0],"treatment_solved":scores[1]})
    n=len(design.seeds)*len(design.assessment)
    c=sum(p["control_solved"] for p in pairs)/n
    t=sum(p["treatment_solved"] for p in pairs)/n
    return {"design_sha256":design.digest(),"endpoint":design.endpoint,"attempts_per_arm":n,
            "control":c,"treatment":t,"contrast":t-c,"pairs":pairs,
            "scope":"synthetic model-conditional contrast; not human treatment effect"}
