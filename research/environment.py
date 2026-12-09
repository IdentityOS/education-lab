"""IEL-007: response-driven environments and conservative observation windows."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
SEEDS=(2026,2027,2028,2029,2030)
CAP=12
KEY=['user_id','assignment_id','sequence_id']

def synthetic(seed,n=20000):
    rng=np.random.default_rng(seed)
    prior=rng.random(n)<np.where(rng.random(n)<.5,.15,.65)
    response=rng.random((n,CAP)); helpdraw=rng.random((n,CAP)); acquire=rng.random((n,CAP)); exitdraw=rng.random((n,CAP)); assess=rng.random((n,6))
    out={}
    for name,threshold,exit_prob in [('fixed',None,0),('mastery3',3,0),('mastery3_exit',3,.08)]:
        learned=prior.copy(); alive=np.ones(n,bool); streak=np.zeros(n,int); length=np.zeros(n,int); reason=np.full(n,2); history=np.full((n,CAP),-1); helps=np.zeros(n,int)
        for j in range(CAP):
            hint=helpdraw[:,j]<np.where(learned,.04,.20)
            correct=(response[:,j]<np.where(learned,.9,.2))&~hint
            history[alive,j]=correct[alive];helps+=alive&hint;length+=alive
            streak=np.where(alive,np.where(correct,streak+1,0),streak)
            learned|=alive&(acquire[:,j]<.18)
            done=alive&(streak>=threshold) if threshold else np.zeros(n,bool)
            reason[done]=0;alive &= ~done
            if j<CAP-1:
                leave=alive&~correct&(exitdraw[:,j]<exit_prob);reason[leave]=1;alive &=~leave
        score=(assess<np.where(learned,.9,.2)[:,None]).mean(1)
        out[name]={'mean_practice':float(length.mean()),'mastery':float((reason==0).mean()),'synthetic_exit':float((reason==1).mean()),'cap':float((reason==2).mean()),'posttest':float(score.mean()),'latent_mastery':float(learned.mean()),'mean_hints':float(helps.mean()),'available_curve':[float(history[history[:,j]>=0,j].mean()) if (history[:,j]>=0).any() else None for j in range(CAP)],'mastery_aligned_curve':[float(np.mean([history[i,length[i]-1-k] for i in np.flatnonzero((reason==0)&(length>k))])) if ((reason==0)&(length>k)).any() else None for k in range(5,-1,-1)]}
        assert np.all(length<=CAP) and np.all(length>0)
        assert abs(sum(out[name][k] for k in ('mastery','synthetic_exit','cap'))-1)<1e-12
    return out

def load(path):
    cols=KEY+['order_id','original','correct','type','tutor_mode','answer_type','hint_count','attempt_count','school_id']
    d=pd.read_csv(path,encoding='latin1',usecols=cols);d=d[d.original.eq(1)&d.correct.isin([0,1])].copy()
    assert not d[KEY+['order_id','correct']].isna().any().any()
    assert d.groupby(['user_id','order_id'])[KEY[1:]+['correct','type','tutor_mode','answer_type','school_id']].nunique().max().max()==1
    d=d.drop_duplicates(['user_id','order_id']).sort_values(['user_id','order_id'])
    d['switch']=d.groupby('user_id').assignment_id.shift().ne(d.assignment_id)|d.groupby('user_id').sequence_id.shift().ne(d.sequence_id)
    d['block']=d.groupby('user_id').switch.cumsum()
    d=d[d.type.eq('MasterySection')&d.tutor_mode.eq('tutor')&~d.answer_type.eq('open_response')].copy()
    return d.sort_values(KEY+['order_id']).reset_index(drop=True)

def observations(d):
    g=d.groupby(KEY,sort=False);q=d.assign(n=g.cumcount()+1,length=g.correct.transform('size'),streak3=d.correct.eq(1)&g.correct.shift().eq(1)&g.correct.shift(2).eq(1))
    last=q[q.n==q.length];first=q[q.streak3].drop_duplicates(KEY)
    return {'groups':len(last),'events':len(q),'multiple_blocks':int(g.block.nunique().gt(1).sum()),'shorter3':int(last.length.lt(3).sum()),'no_streak':len(last)-len(first),'first_streak_terminal':int(first.n.eq(first.length).sum()),'continue_after_streak':int(first.n.lt(first.length).sum()),'mean_length':float(last.length.mean()),'hint_on_correct':int((q.correct.eq(1)&q.hint_count.gt(0)).sum()),'retry_on_correct':int((q.correct.eq(1)&q.attempt_count.gt(1)).sum())}

def fit(tr):
    tr=tr.copy();tr['prev']=tr.groupby(KEY,sort=False).correct.shift().fillna(-1).astype(int)
    by=tr.groupby(['sequence_id','prev']).correct.agg(['sum','size']);global_p=tr.groupby('prev').correct.mean().to_dict();p={k:(v['sum']+30*global_p[k[1]])/(v['size']+30) for k,v in by.iterrows()}
    return p,global_p

def historical(d,key,seed):
    ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr=d.iloc[ti];te=d.iloc[ei];tr=tr[~tr.user_id.isin(te.user_id)];assert not set(tr.user_id)&set(te.user_id)
    p,gp=fit(tr);groups=te.groupby(KEY,sort=False).correct.agg(list);seq=np.array(groups.index.get_level_values('sequence_id'));n=len(seq)
    probs=np.array([[p.get((s,k),gp[k]) for k in (-1,0,1)] for s in seq]);lengths=np.array([len(x) for x in groups]);first=np.array([next((i+3 for i in range(len(x)-2) if all(x[i:i+3])),0) for x in groups]); obs={'mean_length':float(lengths.mean()),'shorter3':float((lengths<3).mean()),'any_streak':float((first>0).mean()),'first_streak_by_cap':float(((first>0)&(first<=CAP)).mean()),'continue_after_streak':float(((first>0)&(first<lengths)).mean())}
    sims=[]
    for s in SEEDS:
        r=np.random.default_rng(s);prev=np.zeros(n,int);streak=np.zeros(n,int);alive=np.ones(n,bool);length=np.zeros(n,int);mastery=np.zeros(n,bool)
        for j in range(CAP):
            y=r.random(n)<probs[np.arange(n),prev];length+=alive;streak=np.where(y,streak+1,0);prev=y.astype(int)+1;done=alive&(streak>=3);mastery|=done;alive &=~done
        sims.append({'mean_length':float(length.mean()),'shorter3':float((length<3).mean()),'any_streak':float(mastery.mean())})
    return {'train_events':len(tr),'test_events':len(te),'test_groups':n,'unknown_sequences':int((~np.isin(seq,tr.sequence_id.unique())).sum()),'observed':obs,'policy_only':{k:float(np.mean([r[k] for r in sims])) for k in sims[0]}}

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=load(a.csv);r={'sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'audit':observations(d),'synthetic':[synthetic(s) for s in SEEDS],'historical':{k:historical(d,k,s) for k,s in [('user_id',42),('school_id',71)]}};Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print(json.dumps(r['audit']));print(json.dumps(r['historical']));print({name:{k:np.mean([x[name][k] for x in r['synthetic']]) for k in ('mean_practice','mastery','synthetic_exit','cap','posttest','latent_mastery','mean_hints')} for name in r['synthetic'][0]})
if __name__=='__main__':main()
