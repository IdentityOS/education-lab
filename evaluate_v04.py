import json,sys,time
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import log_loss
from evaluate import clean,rows,schedule,stats,comparison,generate,LIMITS
from learner_engine import Engine
from modular_v04 import Modular,State

def generate_mod(m,inputs,seed):
    out=[];old=None
    for u,k,i in inputs:
        if u!=old:s=State(seed+u*100003);old=u
        out.append((u,k,i,*m.step(s,k,i)))
    return out

def run(path):
    d=clean(path);res={};seeds=(4101,4102)
    for name,key,seed in [('student','user_id',42),('school','school_id',71)]:
        a,b=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr,te=d.iloc[a],d.iloc[b];assert not set(tr.user_id)&set(te.user_id)
        if name=='school':assert not set(tr.school_id)&set(te.school_id)
        train,test,inputs=rows(tr),rows(te),schedule(te);actual=stats(test);m=Modular().fit(train);base=Engine().fit(train);out={};pred=[];basep=[];ys=[];old=None
        for u,k,i,y,ms,h,at in test:
            if u!=old:s=State(u);old=u
            pred.append(m.probability(s,k,i));p=m.difficulty(k,i);basep.append(p);ys.append(y);s.observe(k,p,(y,ms,h,at))
        for model in ['iid','v02','modular']:
            ss=[stats(generate_mod(m,inputs,s) if model=='modular' else generate(base,inputs,s,model=='iid')) for s in seeds];avg={k:float(np.mean([x[k] for x in ss])) for k in LIMITS};out[model]=dict(mean=avg,**comparison(actual,avg))
        res[name]=dict(rows=len(te),students=int(te.user_id.nunique()),schools=int(te.school_id.nunique()),actual=actual,models=out,teacher_forced_log_loss={'difficulty':log_loss(ys,basep),'modular':log_loss(ys,pred)},converged=bool(m.model.n_iter_[0]<300))
        print(name,[(k,round(v['normalized_error'],4),sum(v['passed'].values())) for k,v in out.items()],res[name]['teacher_forced_log_loss'],flush=True)
    return dict(seeds=seeds,splits=res,generated_events=sum(v['rows'] for v in res.values())*len(seeds)*3,independent_validation=False)
if __name__=='__main__':
    t=time.monotonic();r=run(sys.argv[1]);r['seconds']=time.monotonic()-t;Path('results_v04.json').write_text(json.dumps(r,indent=2,allow_nan=False))
