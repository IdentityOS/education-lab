import argparse,json,time,hashlib
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from evaluate import clean,rows,schedule,stats,comparison,LIMITS
from cognitive_engine import CognitiveEngine,generate_cognitive
def split(d,key,seed):
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));return d.iloc[a],d.iloc[b]
def simulate(e,inputs,actual,seeds,trait=True,dynamic=True):
    ss=[stats(generate_cognitive(e,inputs,s,trait,dynamic)) for s in seeds];m={k:float(np.mean([v[k] for v in ss])) for k in actual};return dict(mean=m,replicates=ss,**comparison(actual,m))
def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='results_v03.json');p.add_argument('--resume',action='store_true',help='Reuse completed splits from the same protocol and dataset');a=p.parse_args();t=time.monotonic();d=clean(a.csv);old=json.loads(Path('results_v02.json').read_text());seeds=old['seeds'];out=dict(dataset_sha256=hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),seeds=seeds,dev_seeds=[3026,3027],thresholds=LIMITS,splits={});assert out['dataset_sha256']==old['dataset_sha256']
    if a.resume and Path(a.out).exists():
        prior=json.loads(Path(a.out).read_text());assert prior['dataset_sha256']==out['dataset_sha256'];out=prior
    for name,key,seed in [('student','user_id',42),('school','school_id',71)]:
        if name in out['splits']:continue
        train,test=split(d,key,seed);devtrain,dev=split(train,key,173);assert not set(train.user_id)&set(test.user_id);assert not set(devtrain.user_id)&set(dev.user_id)
        if name=='school':assert not set(train.school_id)&set(test.school_id) and not set(devtrain.school_id)&set(dev.school_id)
        actual_dev=stats(rows(dev));inputs_dev=schedule(dev);candidates={};tr=rows(devtrain)
        for sd in [.5,1.,1.5]:
            e=CognitiveEngine(sd).fit(tr);r=simulate(e,inputs_dev,actual_dev,out['dev_seeds']);candidates[str(sd)]={'fit':e.fit_info,'evaluation':r};print(name,'dev',sd,r['normalized_error'],flush=True)
        sd=float(min(candidates,key=lambda k:candidates[k]['evaluation']['normalized_error']));e=CognitiveEngine(sd).fit(rows(train));inputs=schedule(test);actual=stats(rows(test));assert all(abs(actual[k]-old['splits'][name]['actual'][k])<1e-10 for k in actual);models={}
        for n,trait,dynamic in [('trait_state',True,True),('no_trait',False,True),('no_dynamic',True,False)]:
            models[n]=simulate(e,inputs,actual,seeds,trait,dynamic);print(name,n,sum(models[n]['passed'].values()),models[n]['normalized_error'],models[n]['mean']['student_q10'],flush=True)
        previous=old['splits'][name]['models']['history'];m=models['trait_state'];out['splits'][name]=dict(train_rows=len(train),test_rows=len(test),dev_rows=len(dev),test_students=int(test.user_id.nunique()),test_schools=int(test.school_id.nunique()),selected_sd=sd,fit=e.fit_info,development=candidates,actual=actual,models=models,v02=previous,improved=m['normalized_error']<previous['normalized_error'] and m['errors']['student_q10']<previous['errors']['student_q10'],full_gate=all(m['passed'].values()))
        Path(a.out).write_text(json.dumps(out,indent=2,allow_nan=False))
    out['last_invocation_elapsed_seconds']=time.monotonic()-t;Path(a.out).write_text(json.dumps(out,indent=2,allow_nan=False));print('done',out['last_invocation_elapsed_seconds'],flush=True)
if __name__=='__main__':main()
