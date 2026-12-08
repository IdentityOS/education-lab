"""Exploratory warm-start population calibration, not zero-shot generalization."""
import argparse, json, math, time
from pathlib import Path
import numpy as np
from scipy.special import expit, logit
from evaluate import clean, rows, schedule, stats, comparison, LIMITS
from learner_engine import Learner, Engine
from calibration_engine import CalibratedEngine, CalibratedLearner
from validate_v032 import folds, SEEDS, score, bootstrap, digest

NAMES=('v02','v02_warm','adjusted10','adjusted10_warm')

def offset(prob,outcome):
    p=np.clip(np.asarray(prob,float),1e-5,1-1e-5);y=np.asarray(outcome,float)
    if p.shape!=y.shape or not len(p) or not np.isin(y,[0,1]).all():raise ValueError('Invalid calibration')
    z=logit(p);b=0.
    for _ in range(30):
        q=expit(z+b);g=(y-q).sum()-50*b;h=(q*(1-q)).sum()+50
        new=float(np.clip(b+g/h,-2,2))
        if abs(new-b)<1e-9:return new
        b=new
    return b

def cohort(d,seed):
    u=np.sort(d.user_id.unique())
    if len(u)<50:return None
    chosen=np.random.default_rng(seed).choice(u,math.ceil(.2*len(u)),replace=False)
    mask=d.user_id.isin(chosen);a,b=d[mask],d[~mask]
    if len(a)<200:return None
    if set(a.user_id)&set(b.user_id):raise ValueError('Calibration leakage')
    return a,b

class Sampler:
    def __init__(self,engine,adjusted):
        self.engine,self.adjusted=engine,adjusted;self.cache={}
    def step(self,s,skill,item,b):
        e=self.engine;p=e.item.get(item,e.skill.get(skill,e.mean));d=e.bin(p)
        keys=s.calibrated_keys(skill,d,e.mean,e.prior,e.mode) if self.adjusted else s.keys(skill,d)
        for k in keys:
            pool=e.buckets.get(k,())
            if len(pool)>=e.minimum or (k==() and pool):break
        else:raise RuntimeError('Empty training pool')
        if k not in self.cache:self.cache[k]=([x for x in pool if x[0]==0],[x for x in pool if x[0]==1])
        no,yes=self.cache[k];q=len(yes)/len(pool)
        if 0<q<1:q=float(expit(logit(q)+b))
        event=s.rng.choice(yes if s.rng.random()<q else no)
        if self.adjusted:s.observe_calibrated(skill,event,p)
        else:s.observe(skill,event)
        return event
    def generate(self,inputs,seed,b):
        out=[];prev=None
        for uid,skill,item in inputs:
            if uid!=prev:s=(CalibratedLearner if self.adjusted else Learner)(seed+uid*100003);prev=uid
            out.append((uid,skill,item,*self.step(s,skill,item,b)))
        return out

def evaluate(path):
    d=clean(path);pool={n:[[] for _ in SEEDS] for n in NAMES};actual_pool=[];school_scores=[];skipped=0;cal_rows=0;cal_students=0;elapsed=time.monotonic()
    for i,(tr,te) in enumerate(folds(d),1):
        train=rows(tr);base=Engine().fit(train);adj=CalibratedEngine('adjusted',10).fit(train);samplers={False:Sampler(base,False),True:Sampler(adj,True)}
        for sid,school in te.groupby('school_id'):
            parts=cohort(school,3210+int(sid))
            if parts is None:skipped+=1;continue
            cal,test=parts;cal_rows+=len(cal);cal_students+=cal.user_id.nunique();ar=rows(test);inp=schedule(test);actual_pool.extend(ar);a=stats(ar);m={}
            for n in NAMES:
                adjusted=n.startswith('adjusted');e=adj if adjusted else base
                b=offset([e.item.get(it,e.skill.get(sk,e.mean)) for _,sk,it in schedule(cal)],cal.correct) if n.endswith('warm') else 0.
                reps=[samplers[adjusted].generate(inp,s,b) for s in SEEDS]
                for j,r in enumerate(reps):pool[n][j].extend(r)
                m[n]=[stats(r) for r in reps]
            try:school_scores.append({n:score(a,m[n])['normalized_error'] for n in NAMES})
            except ValueError:pass
        print('fold',i,'eligible scored',len(school_scores),flush=True)
    a=stats(actual_pool);p={n:score(a,[stats(r) for r in pool[n]]) for n in NAMES};macro={n:float(np.mean([s[n] for s in school_scores])) for n in NAMES};ci={n:bootstrap([s[n]-s[n+'_warm'] for s in school_scores]) for n in ('v02','adjusted10')}
    return dict(dataset_sha256=digest(path),reused_data=True,calibration_rows=cal_rows,calibration_students=cal_students,evaluation_rows=len(actual_pool),evaluation_students=len({x[0] for x in actual_pool}),excluded_schools=skipped,scored_schools=len(school_scores),generated_events=len(actual_pool)*len(SEEDS)*len(NAMES),actual=a,pooled=p,school_macro=macro,school_bootstrap=ci,elapsed_seconds=time.monotonic()-elapsed)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',required=True);a=p.parse_args();r=evaluate(a.csv);Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print('done',r['elapsed_seconds'],flush=True)
