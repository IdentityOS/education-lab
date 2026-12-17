"""Outcome-free prediction and separate scoring for an external custodian.
Never run score on predictions until custody receipt is recorded by custodian.
No networking, no upload. JSON files are local and may contain private data.
"""
import json,sys,math,hashlib
from pathlib import Path
from collections import defaultdict
from learner import Learner,idx,clip,loss
# HCT01 fit-only parameters, frozen from CI run 49992785623.
CONFIGS=[("chance",0.,0.),("base",0.,0.),("choice_base",0.,0.),("exact",0.,0.),("exemplar",4.,.3),("prototype",4.,.15),("rule",0.,.5)]
COMPONENTS=CONFIGS[3:]
def read(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    return json.loads(Path(path).read_text(),object_pairs_hook=unique)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def check_id(x):
    if not isinstance(x,str) or not x or len(x)>100:raise ValueError("invalid opaque identifier")
def binary(x):
    if type(x) is not int or x not in (0,1):raise ValueError("binary value required")
    return x
def predict(tasks):
    if not isinstance(tasks,list) or not tasks:raise ValueError("nonempty tasks required")
    out=[];seen_keys=set()
    for t in tasks:
        if set(t)!={"participant","session","training","transfer"}:raise ValueError("unexpected fields, no outcomes permitted in transfer")
        person,session=t["participant"],t["session"];check_id(person);check_id(session)
        if not t["training"] or not t["transfer"]:raise ValueError("empty training/transfer")
        if (person,session) in seen_keys:raise ValueError("duplicate session")
        seen_keys.add((person,session))
        m=Learner();seen=set()
        for row in t["training"]:
            if set(row)!={"stimulus","choice","correct"}:raise ValueError("invalid training schema")
            i=idx(row["stimulus"]);y=binary(row["choice"]);c=binary(row["correct"])
            ps,_,_=m.predict(i,COMPONENTS);m.update(i,y,c,ps);seen.add(i)
        items=set()
        for row in t["transfer"]:
            if set(row)!={"item","stimulus"}:raise ValueError("outcomes forbidden in transfer input")
            item=row["item"];check_id(item)
            if item in items:raise ValueError("duplicate item")
            items.add(item);i=idx(row["stimulus"])
            if i in seen:raise ValueError("primary protocol requires novel stimuli")
            probs=m.probabilities(i,CONFIGS);cs=[probs[k] for k in COMPONENTS]
            p={k[0]:v for k,v in probs.items()};p["fixed_mixture"]=clip(sum(cs)/4);p["adaptive_mixture"]=clip(sum(w*v for w,v in zip(m.weights,cs)))
            out.append({"participant":person,"session":session,"item":item,"probabilities":p})
    return {"input_sha256":hashlib.sha256(canonical(tasks)).hexdigest(),"rows":out}
def score(predictions,outcomes):
    truth={}
    for r in outcomes:
        if set(r)!={"participant","session","item","choice"}:raise ValueError("invalid outcome fields")
        key=tuple(r[k] for k in ("participant","session","item"))
        if key in truth:raise ValueError("duplicate outcome")
        truth[key]=binary(r["choice"])
    rows=predictions["rows"];keys=set();metrics=defaultdict(lambda:defaultdict(list))
    expected={k[0] for k in CONFIGS}|{"fixed_mixture","adaptive_mixture"}
    for r in rows:
        key=tuple(r[k] for k in ("participant","session","item"))
        if key in keys or key not in truth:raise ValueError("duplicate or unmatched prediction")
        keys.add(key)
        if set(r["probabilities"])!=expected:raise ValueError("invalid model list")
        for k,p in r["probabilities"].items():
            if not isinstance(p,(float,int)) or not math.isfinite(p) or not 0<p<1:raise ValueError("invalid probability")
            metrics[k][key[0]].append(loss(p,truth[key]))
    if keys!=set(truth) or not keys:raise ValueError("outcome mismatch")
    mean={k:sum(sum(v)/len(v) for v in d.values())/len(d) for k,d in metrics.items()}
    baseline=min(v for k,v in mean.items() if not k.endswith("mixture"))
    return {"prediction_sha256":hashlib.sha256(canonical(predictions)).hexdigest(),"participants":len({k[0] for k in keys}),"trials":len(keys),"participant_mean_logloss":mean,"gate":all(mean[k]<=baseline-.01 for k in ("fixed_mixture","adaptive_mixture"))}
def selftest():
    t=[{"participant":"synthetic-1","session":"s","training":[{"stimulus":[0,0,0],"choice":0,"correct":0},{"stimulus":[1,1,1],"choice":1,"correct":1}],"transfer":[{"item":"q","stimulus":[0,1,0]}]}]
    p=predict(t);assert p==predict(t);a=score(p,[{"participant":"synthetic-1","session":"s","item":"q","choice":0}]);assert a["trials"]==1
    t[0]["transfer"][0]["choice"]=0
    try:predict(t)
    except ValueError:pass
    else:raise AssertionError("outcome leakage accepted")
    try:score(p,[])
    except ValueError:pass
    else:raise AssertionError("missing outcome accepted")
    print("blind predictor deterministic; outcome leakage and missing outcome rejected")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="selftest":selftest()
    elif mode=="predict":Path(sys.argv[3]).write_bytes(canonical(predict(read(sys.argv[2]))))
    elif mode=="score":Path(sys.argv[4]).write_bytes(canonical(score(read(sys.argv[2]),read(sys.argv[3]))))
    else:raise ValueError("predict, score or selftest")
