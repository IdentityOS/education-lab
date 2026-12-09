"""IEL-002 exploratory matched observed-schedule benchmark, local data only."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
SEEDS=(2026,2027,2028)
KEY=['user_id','order_id']
COLS=KEY+['original','skill_id','problem_id','correct','school_id']
def clean(path):
 d=pd.read_csv(path,encoding='latin1',usecols=COLS);d=d[d.original.eq(1)&d.skill_id.notna()&d.correct.isin([0,1])].copy()
 if d.groupby(KEY).correct.nunique().max()!=1: raise ValueError('conflicting outcomes')
 d=d.drop_duplicates(KEY+['skill_id']);return d[d.groupby(KEY).skill_id.transform('size').eq(1)].sort_values(KEY).reset_index(drop=True)
def priors(train,target):
 mu=train.correct.mean();i=train.groupby('problem_id').correct.agg(['sum','size']);s=train.groupby('skill_id').correct.agg(['sum','size']);p=target.problem_id.map((i['sum']+20*mu)/(i['size']+20)).fillna(target.skill_id.map((s['sum']+20*mu)/(s['size']+20))).fillna(mu);return np.log(p/(1-p)).to_numpy()
def features(d,z):
 g=d.groupby(['user_id','skill_id'],sort=False);n=g.cumcount().to_numpy();p=g.correct.shift().fillna(-1).to_numpy();s=(g.correct.cumsum()-d.correct).to_numpy();return np.column_stack((z,np.log1p(n),p,(s+1)/(n+2)))
def simulate(d,z,m,seed,history):
 rng=np.random.default_rng(seed);state={};out=np.empty(len(d),dtype=int);c=m.coef_[0];b=m.intercept_[0]
 for i,k in enumerate(zip(d.user_id,d.skill_id)):
  n,s,p=state.get(k,(0,0,-1));v=b+c[0]*z[i]
  if history:v+=c[1]*np.log1p(n)+c[2]*p+c[3]*(s+1)/(n+2)
  y=int(rng.random()<1/(1+np.exp(-v)));out[i]=y;state[k]=(n+1,s+y,y)
 return out
def metrics(d,y):
 q=d[['user_id','skill_id']].copy();q['y']=y;g=q.groupby(['user_id','skill_id'],sort=False);q['n']=g.cumcount()+1;q['prev']=g.y.shift();q['length']=g.y.transform('size');e=q[q.length.ge(7)&q.n.le(7)];curve=e.groupby('n').y.mean();a=q[q.n.le(7)].groupby('n').y.mean();rates=q.groupby('user_id').y.agg(['mean','size']);rates=rates.loc[rates['size']>=10,'mean']
 if len(curve)!=7 or e.user_id.nunique()<30:raise ValueError('insufficient coverage')
 return {'balanced_curve':curve.tolist(),'available_curve':a.tolist(),'balanced_gain':float(curve.iloc[-1]-curve.iloc[0]),'after_error':float(q.loc[q.prev.eq(0),'y'].mean()),'after_correct':float(q.loc[q.prev.eq(1),'y'].mean()),'learner_quantiles':rates.quantile([.1,.5,.9]).tolist(),'balanced_sequences':int(len(e)//7),'opportunity_counts':q[q.n.le(7)].groupby('n').size().tolist()}
def evaluate(d,key,seed):
 ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr=d.iloc[ti].copy().reset_index(drop=True);te=d.iloc[ei].copy().reset_index(drop=True);tr=tr[~tr.user_id.isin(te.user_id)].reset_index(drop=True);assert not set(tr.user_id)&set(te.user_id)
 z=np.empty(len(tr));f=tr.user_id.to_numpy(dtype=int)%5
 for i in range(5):z[f==i]=priors(tr[f!=i],tr[f==i])
 X=features(tr,z);tz=priors(tr,te);actual=metrics(te,te.correct.to_numpy());out={}
 for name,h in [('item_only',False),('history',True)]:
  m=LogisticRegression(max_iter=300).fit(X if h else X[:,:1],tr.correct);reps=[metrics(te,simulate(te,tz,m,s,h)) for s in SEEDS];curve=np.mean([r['balanced_curve'] for r in reps],axis=0);ac=np.array(actual['balanced_curve']);out[name]={'balanced_curve':curve.tolist(),'available_curve':np.mean([r['available_curve'] for r in reps],axis=0).tolist(),'curve_mae':float(np.abs(curve-ac).mean()),'gain':float(curve[-1]-curve[0]),'after_error':float(np.mean([r['after_error'] for r in reps])),'after_correct':float(np.mean([r['after_correct'] for r in reps])),'learner_quantiles':np.mean([r['learner_quantiles'] for r in reps],axis=0).tolist(),'seed_curve_mae':[float(np.abs(np.array(r['balanced_curve'])-ac).mean()) for r in reps]}
 return {'train_rows':len(tr),'test_rows':len(te),'test_learners':int(te.user_id.nunique()),'actual':actual,'models':out}
def main():
 p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=clean(a.csv);r={'dataset_sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'clean_rows':len(d),'seeds':SEEDS,'splits':{k:evaluate(d,k,s) for k,s in [('user_id',42),('school_id',71)]}};Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print(json.dumps(r,allow_nan=False))
if __name__=='__main__':main()
