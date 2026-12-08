"""Train only on real training students; simulate held-out schedules without their outcomes."""
import argparse,json,hashlib,time
from collections import defaultdict
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.model_selection import GroupShuffleSplit
from learner_engine import Engine,Learner,Classroom
COLS=['user_id','skill_id','problem_id','correct','ms_first_response','hint_count','attempt_count']
LIMITS={'correct':.03,'hints':.03,'multiple':.03,'previous_correct':.04,'previous_incorrect':.04,'first_skill':.04,'student_q10':.06,'student_q50':.06,'student_q90':.06,'time_q10':.20,'time_q50':.20,'time_q90':.20,'hint_after_error':.04,'hint_after_correct':.04,'repeat_transition':.04}
def clean(path):
    raw=pd.read_csv(path,encoding='latin1',usecols=COLS+['order_id','original','school_id']); keys=['user_id','order_id'];d=raw[raw.original.eq(1)&raw.skill_id.notna()&raw.correct.isin([0,1])].copy();assert d.groupby(keys).correct.nunique().max()==1
    d=d.drop_duplicates(keys+['skill_id']);d=d[d.groupby(keys).skill_id.transform('size').eq(1)].sort_values(keys); assert not d.duplicated(keys).any();return d

def rows(d):
    a=d[COLS].copy();a['ms_first_response']=a.ms_first_response.fillna(-1);a['hint_count']=a.hint_count.fillna(0);a['attempt_count']=a.attempt_count.fillna(1);return list(a.astype(int).itertuples(index=False,name=None))
def schedule(d):return list(d[COLS[:3]].astype(int).itertuples(index=False,name=None))
def generate(engine, inputs, seed, baseline=False):
    out=[];old=None
    for uid,skill,item in inputs:
        if uid!=old: s=Learner(seed+uid*100003);old=uid
        out.append((uid,skill,item,*engine.step(s,skill,item,baseline)))
    return out

def stats(data):
    d=pd.DataFrame(data,columns=COLS);ok=d.correct;hint=d.hint_count.gt(0);g=d.groupby(['user_id','skill_id'],sort=False).correct.shift();p=d.groupby('user_id',sort=False).correct.shift(); student=d.groupby('user_id').correct.agg(['mean','size']); rates=student.loc[student['size']>=10,'mean'];times=d.loc[d.ms_first_response.gt(0),'ms_first_response']/1000
    m=dict(correct=ok.mean(),hints=hint.mean(),multiple=d.attempt_count.gt(1).mean(),previous_correct=ok[g.eq(1)].mean(),previous_incorrect=ok[g.eq(0)].mean(),first_skill=ok[g.isna()].mean(),hint_after_error=hint[p.eq(0)].mean(),hint_after_correct=hint[p.eq(1)].mean(),repeat_transition=ok[p.notna()].eq(p[p.notna()]).mean())
    for k,q in [('q10',.1),('q50',.5),('q90',.9)]:m['student_'+k]=rates.quantile(q);m['time_'+k]=times.quantile(q)
    return {k:float(v) for k,v in m.items()}
def comparison(actual,sim):
    errors={k:abs(sim[k]-actual[k])/(actual[k] if k.startswith('time_') else 1) for k in LIMITS};return dict(errors=errors,passed={k:v<=LIMITS[k] for k,v in errors.items()},normalized_error=float(np.mean([errors[k]/LIMITS[k] for k in LIMITS])))
def evaluate(train,test,seeds):
    assert not set(train.user_id)&set(test.user_id); tr=rows(train);engine=Engine().fit(tr); inputs=schedule(test);actual=stats(rows(test));results={}
    for name in ['iid','history']:
        ss=[stats(generate(engine,inputs,seed,name=='iid')) for seed in seeds];mean={k:float(np.mean([m[k] for m in ss])) for k in actual};results[name]=dict(mean=mean,replicates=ss,**comparison(actual,mean))
    # Test restart and a fully generated classroom whose teacher sees no real held-out outcomes.
    cur=defaultdict(set)
    for _,skill,item,*_ in tr:cur[skill].add(item)
    cur={k:sorted(v) for k,v in cur.items()}; first=inputs[:100];s=Learner(22)
    for _,skill,item in first[:50]:engine.step(s,skill,item)
    copy=Learner.restore(s.checkpoint());assert [engine.step(s,skill,item) for _,skill,item in first[50:]]==[engine.step(copy,skill,item) for _,skill,item in first[50:]];assert s.checkpoint()==copy.checkpoint()
    # Synthetic learners receive fresh teacher-selected schedules, not held-out trajectories.
    demo={}
    for policy in ['fixed','reactive','persistent']:
        z=[Classroom(engine,cur,seed).run(120,policy) for seed in range(100)];demo[policy]=dict(learners=len(z),events=sum(map(len,z)),skills_covered=float(np.mean([len({e[0] for e in seq}) for seq in z])),correct=float(np.mean([event[2][0] for seq in z for event in seq])))
    return dict(train_students=int(train.user_id.nunique()),test_students=int(test.user_id.nunique()),train_rows=len(train),test_rows=len(test),train_schools=int(train.school_id.nunique()),test_schools=int(test.school_id.nunique()),shared_schools=len(set(train.school_id)&set(test.school_id)),actual=actual,models=results,checkpoint_exact=True,teacher_demo=demo)
def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='results_v02.json');a=p.parse_args();t=time.monotonic();d=clean(a.csv);seeds=[2026,2027,2028,2029,2030];out={'dataset_sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'clean_rows':len(d),'clean_students':int(d.user_id.nunique()),'seeds':seeds,'thresholds':LIMITS,'splits':{}}
    for name,key,seed in [('student','user_id',42),('school','school_id',71)]:
        ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));train=d.iloc[ti];test=d.iloc[ei];print(name,len(train),len(test),flush=True);out['splits'][name]=evaluate(train,test,seeds);print(name,{k:(sum(v['passed'].values()),v['normalized_error']) for k,v in out['splits'][name]['models'].items()},flush=True)
    out['elapsed_seconds']=time.monotonic()-t;Path(a.out).write_text(json.dumps(out,indent=2,allow_nan=False));print('done',out['elapsed_seconds'],flush=True)
if __name__=='__main__':main()
