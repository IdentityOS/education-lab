"""Conditional policy experiment. No human causal claims."""
import argparse, hashlib, json, random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from evaluate import clean, rows
from learner_engine import Engine, Learner
ARMS=(2,3,4)
N=128

def curricula(train):
    counts=defaultdict(Counter)
    for _,skill,item,*_ in train: counts[skill][item]+=1
    out={}
    for skill,c in sorted(counts.items(),key=lambda kv:(-sum(kv[1].values()),kv[0])):
        items=sorted(i for i,n in c.items() if n>=20)
        if len(items)>=4: out[skill]=(items[1::4], [i for j,i in enumerate(items) if j%4!=1])
        if len(out)==8:break
    if len(out)!=8:raise ValueError('not enough supported skills')
    return out

def run_arm(engine, checkpoint, skill, practice, assess, threshold, assessment_seed):
    learner=Learner.restore(checkpoint); streak=0; times=0; n=0
    for item in practice:
        ok,ms,*_=engine.step(learner,skill,item); n+=1;times+=max(0,ms)
        streak=streak+1 if ok else 0
        if streak>=threshold:break
    learner.rng=random.Random(assessment_seed)
    correct=sum(engine.step(learner,skill,item)[0] for item in assess)
    return [n,int(streak>=threshold),times/1000,correct/len(assess)]

def trial(engine, curriculum, n=N):
    data=[]
    for sidx,(skill,(assessment,practice)) in enumerate(curriculum.items()):
        group=[]
        for j in range(n):
            seed=500000+sidx*10000+j; rng=random.Random(seed+900000)
            p=[rng.choice(practice) for _ in range(40)];a=[rng.choice(assessment) for _ in range(12)]
            cp=Learner(seed).checkpoint()
            group.append([run_arm(engine,cp,skill,p,a,k,seed+2000000) for k in ARMS])
        data.append(group)
    return np.array(data,dtype=float)

def summarize(data):
    keys=['practice_questions','threshold_attainment','first_response_seconds','assessment_accuracy'];rng=np.random.default_rng(52026)
    avg=data.mean(axis=(0,1)); results={str(k):dict(zip(keys,map(float,avg[i]))) for i,k in enumerate(ARMS)}; contrasts={}
    for i,k in [(0,2),(2,4)]:
        d=data[:,:,i,:]-data[:,:,1,:]; samples=[]
        for _ in range(2000):
            idx=rng.integers(0,d.shape[1],size=d.shape[:2]);samples.append(d[np.arange(d.shape[0])[:,None],idx].mean(axis=(0,1)))
        ci=np.quantile(samples,[.025,.975],axis=0)
        contrasts[f'{k}-vs-3']={key:{'difference':float(d.mean(axis=(0,1))[j]),'mc95':ci[:,j].tolist()} for j,key in enumerate(keys)}
    return dict(arms=results,contrasts=contrasts,learners_per_arm=int(data.shape[0]*data.shape[1]),practice_and_assessment_events=int(data[:,:,:,0].sum()+data.shape[0]*data.shape[1]*len(ARMS)*12))

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='results_v05.json');a=p.parse_args()
    d=clean(a.csv);ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=71).split(d,groups=d.school_id));tr=d.iloc[ti];te=d.iloc[ei];assert not set(tr.user_id)&set(te.user_id)
    train=rows(tr);model=Engine().fit(train);result=summarize(trial(model,curricula(train)))
    result.update(dataset_sha256=hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),training_rows=len(tr),training_students=int(tr.user_id.nunique()),held_out_rows=len(te),skills=8,external_validation='BLOCKED: independent RCT outcomes not available; no trial-level outcomes used',model='unchanged v0.2',protocol_sha256=hashlib.sha256(Path(__file__).with_name('PROTOCOL_V05.md').read_bytes()).hexdigest())
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
