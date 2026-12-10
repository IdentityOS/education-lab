"""IEL-009: synthetic acquisition recovery and prospective policy-effect check.
No human data. Predict and score are distinct execution stages.
"""
import argparse
import hashlib
import itertools
import json
import platform
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import minimize
from scipy.special import expit, logit

WORLDS = {"positive": (0.06, 0.28), "null": (0.17, 0.17)}
SEEDS = tuple(range(9401, 9406))
ARMS = tuple(itertools.product(("fixed", "reactive"), (0, 1)))
TARGET_PRIOR = (0.20, 0.55)
TRAIN_PRIOR = 0.35
EMISSION = (0.20, 0.86, 0.65)
CONTRASTS = ("reactive_feedback", "fixed_feedback", "reactive_vs_fixed_feedback")


def canonical(x):
    return json.dumps(x, sort_keys=True, indent=2, allow_nan=False) + "\n"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def training(seed, transitions, n=6000, slots=16):
    """Latent-state generator; returns only observed arrays."""
    r = np.random.default_rng(seed)
    k = r.integers(0, 2, (n, slots))
    f = r.integers(0, 2, (n, slots))
    x = r.integers(-1, 2, (n, slots))
    y = np.empty_like(k)
    state = r.random((n, 2)) < TRAIN_PRIOR
    rows = np.arange(n)
    g, h, b = EMISSION
    for t in range(slots):
        q = state[rows, k[:, t]]
        p = expit(np.where(q, logit(h), logit(g)) + b*x[:, t])
        y[:, t] = r.random(n) < p
        state[rows, k[:, t]] = q | (r.random(n) < np.asarray(transitions)[f[:, t]])
    return k, f, x, y


def unpack(v, model):
    p, g, h, b = map(float, v[:4])
    if model == "full":
        t0, t1 = map(float, v[4:6])
    elif model == "pooled":
        t0 = t1 = float(v[4])
    elif model == "static":
        t0 = t1 = 0.0
    else:
        raise ValueError(model)
    return p, g, h, b, t0, t1


def posterior(p, y, g, h):
    prob = (1-p)*g + p*h
    return np.where(y, p*h/prob, p*(1-h)/(1-prob)), prob


def nll(v, data, model):
    k, f, x, y = data
    p, g, h, b, t0, t1 = unpack(v, model)
    n, slots = k.shape
    q = np.full((n, 2), p)
    rows = np.arange(n)
    gg, hh = expit(logit(g)+b*x), expit(logit(h)+b*x)
    trans = np.where(f, t1, t0)
    loss = 0.0
    for t in range(slots):
        skill = k[:, t]
        post, prob = posterior(q[rows, skill], y[:, t], gg[:, t], hh[:, t])
        loss -= np.log(np.where(y[:, t], prob, 1-prob)).sum()
        q[rows, skill] = post + (1-post)*trans[:, t]
    return float(loss/(n*slots))


def fit(data, model):
    bounds = [(0.05,0.95),(0.05,0.45),(0.55,0.98),(0.,2.)]
    extra = {"full":2,"pooled":1,"static":0}[model]
    bounds += [(0.001,0.8)]*extra
    starts = [[.3,.2,.85,.6,.10,.25],[.5,.3,.75,.3,.25,.10],[.2,.1,.9,1.,.17,.17]]
    out = []
    for s in starts:
        res = minimize(nll, s[:4+extra], args=(data,model), method="L-BFGS-B", bounds=bounds,
                       options={"maxiter":200,"ftol":1e-11,"gtol":1e-6})
        out.append(res)
    good = [r for r in out if r.success and np.isfinite(r.fun)]
    if not good:
        raise RuntimeError(f"no converged fit: {model}")
    best = min(good, key=lambda r:r.fun)
    return {"parameters":list(unpack(best.x,model)),"train_log_loss":float(best.fun),
            "starts":[{"success":bool(r.success),"loss":float(r.fun),"iterations":int(r.nit)} for r in out]}


def choose(policy, t, last_skill, last_y):
    if policy == "fixed" or t == 0:
        return np.full_like(last_skill,t%2)
    if policy != "reactive":
        raise ValueError(policy)
    return np.where(last_y, t%2, last_skill)


def candidate(params, policy, feedback, seed, n=20000):
    """Marginal belief model generates its own responses and next skills."""
    _,g,h,b,t0,t1 = params
    tlearn = (t0,t1)[feedback]
    rng = np.random.default_rng(seed)
    draws = rng.random((8,n))
    q = np.tile(TARGET_PRIOR,(n,1))
    row = np.arange(n)
    last_skill = np.zeros(n,dtype=int)
    last_y = np.zeros(n,dtype=bool)
    repeats = 0
    for t in range(8):
        k = choose(policy,t,last_skill,last_y)
        if t:
            repeats += int((k==last_skill).sum())
        x = (-.5,.5)[t%2]
        gg,hh = expit(logit(g)+b*x),expit(logit(h)+b*x)
        p = q[row,k]
        y = draws[t] < ((1-p)*gg+p*hh)
        post,_ = posterior(p,y,gg,hh)
        q[row,k] = post+(1-post)*tlearn
        last_skill,last_y = k,y
    score = sum(((1-q)*expit(logit(g)+b*x)+q*expit(logit(h)+b*x)).mean()
                for x in (-.25,.25))/2
    return float(score), float(repeats/(7*n))


def contrasts(arms):
    return {"reactive_feedback": arms["reactive_1"]-arms["reactive_0"],
            "fixed_feedback":arms["fixed_1"]-arms["fixed_0"],
            "reactive_vs_fixed_feedback":arms["reactive_1"]-arms["fixed_1"]}


def predict():
    out = {"worlds":{},"source_sha256":sha(Path(__file__).read_bytes()),
           "environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__},
           "seeds":list(SEEDS),"target_prior":list(TARGET_PRIOR),"n_train_per_world":6000,"n_per_seed_arm":20000}
    for i,(world,t) in enumerate(WORLDS.items()):
        data = training(9301+i,t)
        d = {}
        for model in ("full","pooled","static"):
            fitted = fit(data,model)
            p = fitted["parameters"]
            rep = []
            for seed in SEEDS:
                arm = {f"{policy}_{f}":candidate(p,policy,f,seed) for policy,f in ARMS}
                assert arm["reactive_1"] == candidate(p,"reactive",1,seed)
                rep.append({"arms":{k:v[0] for k,v in arm.items()},"repeat_rate":{k:v[1] for k,v in arm.items()}})
            means = {k:float(np.mean([r["arms"][k] for r in rep])) for k in rep[0]["arms"]}
            d[model] = dict(fitted,arms=means,contrasts=contrasts(means),replicates=rep,equal_arm_exact=True)
        out["worlds"][world] = d
    return out


def oracle(policy,feedback,transitions):
    """Exact independent latent-state enumeration; no candidate fit or MC.
    State key is (mastery0, mastery1, last_skill, last_response).
    """
    g,h,b = EMISSION
    mass = {}
    for a,c in itertools.product((0,1),repeat=2):
        mass[a,c,0,0] = (TARGET_PRIOR[0] if a else 1-TARGET_PRIOR[0]) * (TARGET_PRIOR[1] if c else 1-TARGET_PRIOR[1])
    for t in range(8):
        nxt = defaultdict(float)
        for (a,c,last,ok),w in mass.items():
            k = t%2 if policy=="fixed" or t==0 or ok else last
            q = (a,c)[k]
            # Independent scalar odds calculation, rather than candidate posterior.
            base = h if q else g
            odds = base/(1-base)*np.exp(b*(-.5,.5)[t%2])
            prob = odds/(1+odds)
            for y,py in ((0,1-prob),(1,prob)):
                learn = 1. if q else transitions[feedback]
                for new,pl in ((0,1-learn),(1,learn)):
                    state = (new,c,k,y) if k==0 else (a,new,k,y)
                    nxt[state] += w*py*pl
        mass = nxt
        assert abs(sum(mass.values())-1.) < 1e-12
    total = 0.
    for (a,c,_,_),w in mass.items():
        for q in (a,c):
            base = h if q else g
            for x in (-.25,.25):
                odds = base/(1-base)*np.exp(b*x)
                total += w*odds/(1+odds)/4
    return float(total)


def score(frozen):
    out = {"worlds":{}}
    for world,t in dict(WORLDS, reversed_transport=(.28,.06)).items():
        predictions = frozen["worlds"]["positive" if world=="reversed_transport" else world]
        arms = {f"{p}_{f}":oracle(p,f,t) for p,f in ARMS}
        truth = contrasts(arms)
        out["worlds"][world] = {"oracle_arms":arms,"oracle_contrasts":truth,
            "models":{m:{"absolute_contrast_errors":{k:abs(v["contrasts"][k]-truth[k]) for k in CONTRASTS}}
                      for m,v in predictions.items()}}
    pos,null = (out["worlds"][k] for k in ("positive","null"))
    key = "reactive_feedback"
    gates = {"positive_truth_at_least_3pp":pos["oracle_contrasts"][key]>=.03,
             "full_all_contrasts_within_1_5pp":all(e<=.015 for w in (pos,null) for e in w["models"]["full"]["absolute_contrast_errors"].values()),
             "null_within_1_5pp":abs(frozen["worlds"]["null"]["full"]["contrasts"][key])<=.015,
             "pooled_and_static_worse_positive":all(pos["models"][m]["absolute_contrast_errors"][key]>pos["models"]["full"]["absolute_contrast_errors"][key] for m in ("pooled","static")),
             "same_arm_exact":all(v["equal_arm_exact"] for w in frozen["worlds"].values() for v in w.values()),
             "oracle_null":abs(null["oracle_contrasts"][key])<1e-12}
    out["gates"] = gates
    out["pass"] = all(gates.values())
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["predict","score"]);p.add_argument("frozen",type=Path);p.add_argument("--out",type=Path);p.add_argument("--expected-sha");a=p.parse_args()
    if a.stage=="predict":
        result=predict();a.frozen.write_text(canonical(result));print("FROZEN",sha(a.frozen.read_bytes()),flush=True)
    else:
        raw=a.frozen.read_bytes();assert a.expected_sha and sha(raw)==a.expected_sha,"freeze hash mismatch"
        frozen=json.loads(raw);assert frozen["source_sha256"]==sha(Path(__file__).read_bytes()),"source changed"
        result=score(frozen);result["frozen_sha256"]=sha(raw)
        assert a.out is not None;a.out.write_text(canonical(result));print(canonical(result))


if __name__=="__main__":
    main()
