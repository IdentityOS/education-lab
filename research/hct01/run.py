import hashlib,json,sys,urllib.request,pathlib
from collections import defaultdict
import numpy as np
import pandas as pd
from learner import Learner,GRID,loss,idx,clip
DATA="stellalisy/decision_models_data"
FILES=[("fit","train","levering2020revisiting_exp1"),("same","heldout","levering2020revisiting_exp1"),("shift","heldout","levering2020revisiting_exp2")]
def fetch(root):
    root.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen("https://huggingface.co/api/datasets/"+DATA,timeout=60) as r:rev=json.load(r)["sha"]
    assert len(rev)==40 and all(c in "0123456789abcdef" for c in rev)
    meta={"dataset":DATA,"revision":rev,"files":{}}
    for name,split,config in FILES:
        path=f"data/trials/{split}/{config}.parquet"
        url=f"https://huggingface.co/datasets/{DATA}/resolve/{rev}/{path}"
        dst=root/(name+".parquet")
        with urllib.request.urlopen(url,timeout=120) as r:dst.write_bytes(r.read(30_000_001))
        assert 0<dst.stat().st_size<=30_000_000
        meta["files"][name]={"path":path,"sha256":hashlib.sha256(dst.read_bytes()).hexdigest()}
    return meta
def load(path):
    cols=["participant_id","session","trial","condition","stimulus","choice","correct","trial_kind","forced","modelled"]
    df=pd.read_parquet(path,columns=cols)
    assert not df.duplicated(["participant_id","session","trial"]).any()
    assert df.participant_id.notna().all() and df.session.notna().all() and df.trial.notna().all()
    assert (df.trial_kind=="classify").all()
    assert (~df.forced).all() and df.modelled.all()
    groups=[]
    for (person,session),rows in df.sort_values(["participant_id","session","trial"]).groupby(["participant_id","session"],sort=True):
        hist=[];seen=set();test_started=False
        for row in rows.itertuples(index=False):
            phase=json.loads(row.condition)["phase"]
            assert phase in ("train","test")
            i=idx(row.stimulus);assert row.choice in (0,1)
            y=int(row.choice)
            if phase=="train":
                assert not test_started and row.correct in (0,1)
                hist.append((i,y,int(row.correct),"train"));seen.add(i)
            else:
                test_started=True;hist.append((i,y,None,"seen" if i in seen else "novel"))
        assert any(r[3]=="train" for r in hist) and any(r[3]=="novel" for r in hist)
        groups.append((str(person),hist))
    return groups
def fit(groups):
    scores=defaultdict(lambda:defaultdict(list))
    for person,rows in groups:
        m=Learner()
        for i,y,c,phase in rows:
            for k,p in m.probabilities(i,GRID).items():scores[k][person].append(loss(p,y))
            if phase=="train":m.update(i,y,c)
    means={k:float(np.mean([np.mean(v) for v in people.values()])) for k,people in scores.items()}
    chosen={m:min((k for k in GRID if k[0]==m),key=lambda k:means[k]) for m in dict.fromkeys(k[0] for k in GRID)}
    return chosen
def evaluate(groups,chosen):
    components=[chosen[x] for x in ("exact","exemplar","prototype","rule")]
    metrics=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for person,rows in groups:
        m=Learner()
        for i,y,c,phase in rows:
            ps=m.probabilities(i,list(chosen.values()))
            vals=[ps[k] for k in components]
            predictions={k[0]:p for k,p in ps.items()}
            predictions["fixed_mixture"]=clip(np.mean(vals))
            predictions["adaptive_mixture"]=clip(np.dot(m.weights,vals))
            for name,p in predictions.items():metrics[phase][name][person].append((p,y))
            if phase=="train":m.update(i,y,c,vals)
    out={}
    for phase,methods in metrics.items():
        out[phase]={}
        for name,people in methods.items():
            a=np.array([v for rows in people.values() for v in rows])
            p,y=a[:,0],a[:,1]; bins=np.minimum(9,(p*10).astype(int))
            ece=sum(abs(np.sum(p[bins==b]-y[bins==b])) for b in range(10))/len(p)
            out[phase][name]={"n":len(p),"participants":len(people),"logloss":float(np.mean([np.mean([loss(p,y) for p,y in rows]) for rows in people.values()])),"brier":float(np.mean((p-y)**2)),"accuracy":float(np.mean((p>=.5)==y)),"ece":float(ece)}
    novel=metrics["novel"];people=sorted(novel["adaptive_mixture"])
    rng=np.random.default_rng(20261217);sample=rng.integers(0,len(people),(2000,len(people)))
    paired={}
    for name in novel:
        if name=="adaptive_mixture":continue
        d=np.array([np.mean([loss(p,y) for p,y in novel["adaptive_mixture"][person]])-np.mean([loss(p,y) for p,y in novel[name][person]]) for person in people])
        ci=np.quantile(d[sample].mean(1),[.025,.975])
        paired[name]={"difference":float(d.mean()),"lo":float(ci[0]),"hi":float(ci[1])}
    return out,paired
def main():
    root=pathlib.Path(sys.argv[1]);meta=fetch(root)
    groups={n:load(root/(n+".parquet")) for n,_,_ in FILES}
    ids={n:{p for p,_ in g} for n,g in groups.items()}
    assert not(ids["fit"]&ids["same"] or ids["fit"]&ids["shift"] or ids["same"]&ids["shift"])
    chosen=fit(groups["fit"]);out={"source":meta,"evidence":"retrospective human choice prediction, class A","fit_participants":len(ids["fit"]),"parameters":{k:list(v) for k,v in chosen.items()},"cohorts":{}}
    for n in ("same","shift"):
        m,paired=evaluate(groups[n],chosen);novel=m["novel"]
        best=min(v["logloss"] for k,v in novel.items() if not k.endswith("mixture"))
        gate=all(novel[k]["logloss"]<=best-.01 for k in ("fixed_mixture","adaptive_mixture"))
        out["cohorts"][n]={"metrics":m,"paired":paired,"gate":gate,"participants":len(ids[n])}
    out["gate"]=all(v["gate"] for v in out["cohorts"].values())
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out,indent=2,allow_nan=False))
    print(json.dumps(out))
if __name__=="__main__":main()
