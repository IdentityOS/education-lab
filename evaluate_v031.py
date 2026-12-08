"""Nested group validation, with no test outcomes used in generation."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from evaluate import clean,rows,schedule,stats,comparison,LIMITS,generate
from evaluate_v03 import split
from learner_engine import Engine
from calibration_engine import CalibratedEngine,generate_calibrated
CONFIGS={'v02':None,'raw10':('raw',10),'adjusted2':('adjusted',2),'adjusted10':('adjusted',10),'adjusted20':('adjusted',20)}
DEV_SPLITS=(173,174);DEV_SEEDS=(3026,3027)
def fit(name,data):
    c=CONFIGS[name];return (Engine() if c is None else CalibratedEngine(*c)).fit(data)
def simulate(name,engine,inputs,actual,seeds):
    gen=generate if name=='v02' else generate_calibrated
    ss=[stats(gen(engine,inputs,s)) for s in seeds];m={k:float(np.mean([v[k] for v in ss])) for k in actual};return dict(mean=m,replicates=ss,**comparison(actual,m))
def expected(train,test):
    mu=train.correct.mean();i=train.groupby('problem_id').correct.agg(['sum','count']);s=train.groupby('skill_id').correct.agg(['sum','count']);p=(i['sum']+20*mu)/(i['count']+20);q=(s['sum']+20*mu)/(s['count']+20)
    return test.problem_id.map(p).fillna(test.skill_id.map(q)).fillna(mu)
def diagnostics(train,test):
    p=expected(train,test);cold=~test.problem_id.isin(train.problem_id)
    return dict(train_correct=float(train.correct.mean()),test_correct=float(test.correct.mean()),schedule_expected=float(p.mean()),cold_item_share=float(cold.mean()),cold_correct=float(test.loc[cold,'correct'].mean()) if cold.any() else None,known_correct=float(test.loc[~cold,'correct'].mean()) if (~cold).any() else None)
def split_half(train):
    chunks=[]
    for f in range(5):
        a=train[train.user_id%5!=f];b=train[train.user_id%5==f].copy();b['residual']=b.correct-expected(a,b)
        for _,g in b.groupby('user_id',sort=False):
            if len(g)>=20:
                n=len(g)//2;chunks.append([g.correct.iloc[:n].mean(),g.correct.iloc[n:].mean(),g.residual.iloc[:n].mean(),g.residual.iloc[n:].mean()])
    x=np.asarray(chunks);return dict(learners=len(x),raw_r=float(np.corrcoef(x[:,0],x[:,1])[0,1]),adjusted_r=float(np.corrcoef(x[:,2],x[:,3])[0,1]))
def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='results_v031.json');p.add_argument('--resume',action='store_true');a=p.parse_args();t=time.monotonic();d=clean(a.csv);old=json.loads(Path('results_v02.json').read_text());sha=hashlib.sha256(Path(a.csv).read_bytes()).hexdigest();assert sha==old['dataset_sha256']
    out=dict(dataset_sha256=sha,seeds=old['seeds'],dev_splits=DEV_SPLITS,dev_seeds=DEV_SEEDS,thresholds=LIMITS,splits={})
    if a.resume and Path(a.out).exists():out=json.loads(Path(a.out).read_text());assert out['dataset_sha256']==sha
    for name,key,seed in [('student','user_id',42),('school','school_id',71)]:
        if name in out['splits']:continue
        train,test=split(d,key,seed);assert not set(train.user_id)&set(test.user_id)
        if name=='school':assert not set(train.school_id)&set(test.school_id)
        devs={};scores={n:[] for n in CONFIGS}
        for ds in DEV_SPLITS:
            tr,dev=split(train,key,ds);assert not set(tr.user_id)&set(dev.user_id)
            if name=='school':assert not set(tr.school_id)&set(dev.school_id)
            inputs=schedule(dev);actual=stats(rows(dev));r={};train_rows=rows(tr)
            for n in CONFIGS:
                v=simulate(n,fit(n,train_rows),inputs,actual,DEV_SEEDS);scores[n].append(v['normalized_error']);r[n]=v;print(name,ds,n,round(v['normalized_error'],4),flush=True)
            devs[str(ds)]=dict(diagnostics=diagnostics(tr,dev),models=r)
        selected=min(scores,key=lambda n:np.mean(scores[n]));print(name,'selected',selected,flush=True)
        actual=stats(rows(test));assert all(abs(actual[k]-old['splits'][name]['actual'][k])<1e-10 for k in actual)
        inputs=schedule(test);models={};train_rows=rows(train)
        for n in dict.fromkeys([selected,'adjusted10']):
            models[n]=simulate(n,fit(n,train_rows),inputs,actual,out['seeds']);print(name,n,'regression',models[n]['normalized_error'],flush=True)
        prev=old['splits'][name]['models']['history'];v=models[selected]
        out['splits'][name]=dict(selected=selected,development=devs,mean_dev_error={n:float(np.mean(x)) for n,x in scores.items()},diagnostics=diagnostics(train,test),split_half=split_half(train),actual=actual,models=models,v02=prev,improved=v['normalized_error']<prev['normalized_error'] and v['errors']['student_q10']<prev['errors']['student_q10'],full_gate=all(v['passed'].values()))
        Path(a.out).write_text(json.dumps(out,indent=2,allow_nan=False))
    out['elapsed_last_invocation_seconds']=time.monotonic()-t;Path(a.out).write_text(json.dumps(out,indent=2,allow_nan=False));print('done',out['elapsed_last_invocation_seconds'],flush=True)
if __name__=='__main__':main()
