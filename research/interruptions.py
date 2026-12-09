"""IEL-008: distinguish latent termination from recorded continuation. Local only."""
import argparse, hashlib, json, platform
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from environment import KEY, SEEDS

# Active tick: respond, acquire, then mastery / exit / pause / continue.
# Pauses consume ticks, not practice. Observation horizon never changes truth.
def synthetic(seed,n=20000):
    rng=np.random.default_rng(seed); ticks=30; cap=12
    learned=rng.random(n)<np.where(rng.random(n)<.5,.15,.65)
    length=np.zeros(n,int); streak=np.zeros(n,int); wait=np.zeros(n,int)
    reason=np.full(n,-1); finish=np.full(n,ticks+1); event=np.full((n,ticks),-1,int)
    pauses=np.zeros(n,int); resumes=np.zeros(n,int); pending=np.zeros(n,bool)
    for t in range(ticks):
        active=(reason==-1)&(wait==0); paused=(reason==-1)&(wait>0)
        resumes+=active&pending;pending[active]=False;wait[paused]-=1
        y=rng.random(n)<np.where(learned,.90,.20)
        event[active,t]=y[active];length+=active;streak=np.where(active,np.where(y,streak+1,0),streak)
        learned|=active&(rng.random(n)<.18)
        mastered=active&(streak>=3); capped=active&~mastered&(length>=cap)
        eligible=active&~mastered&~capped
        exit_=eligible&(rng.random(n)<np.where(y,.02,.08))
        pause=eligible&~exit_&(rng.random(n)<np.where(y,.08,.25))
        for mask,code in ((mastered,0),(exit_,1),(capped,2)):
            reason[mask]=code;finish[mask]=t
        wait[pause]=rng.integers(1,5,size=n)[pause];pauses+=pause;pending[pause]=True
    assert np.all(length<=cap) and np.all(resumes<=pauses)
    assert np.all((event>=0).sum(1)==length)
    result={'truth':{'mastery':float((reason==0).mean()),'exit':float((reason==1).mean()),'cap':float((reason==2).mean()),'unresolved':float((reason<0).mean()),'ever_pause':float((pauses>0).mean()),'ever_resume':float((resumes>0).mean())},'horizons':{}}
    for h in (5,10,30):
        seen=(event[:,:h]>=0).sum(1);later=(event[:,h:]>=0).any(1);known=(finish<h)
        # With event-only logs, even terminal cause is not directly visible.
        short=(seen<3); result['horizons'][str(h)]={'mean_observed':float(seen.mean()),'short':float(short.mean()),'later_response':float(later.mean()),'short_with_later_response':float(later[short].mean()) if short.any() else None,'true_exit_among_short':float((reason[short]==1).mean()) if short.any() else None,'terminal_by_horizon':float(known.mean()),'unresolved_at_horizon':float((~known).mean())}
    return result

def ambiguity():
    # Same recorded prefix, different future/latent status. No classifier can
    # distinguish the causes using only this prefix.
    prefix=((0,0),(1,1))
    worlds=[{'events':prefix,'cause':'exit'}, {'events':prefix+((8,1),(9,1)),'cause':'resume'}]
    projected=[tuple(e for e in w['events'] if e[0]<5) for w in worlds]
    assert projected[0]==projected[1] and worlds[0]['cause']!=worlds[1]['cause']
    return True

def load(path):
    cols=KEY+['order_id','original','correct','type','tutor_mode','answer_type','hint_count','attempt_count','ms_first_response','school_id']
    d=pd.read_csv(path,encoding='latin1',usecols=cols);d=d[d.original.eq(1)&d.correct.isin([0,1])].copy()
    keys=['user_id','order_id'];assert not d[KEY+['order_id']].isna().any().any()
    check=KEY[1:]+['correct','type','tutor_mode','answer_type','school_id','hint_count','attempt_count','ms_first_response']
    assert d.groupby(keys)[check].nunique(dropna=False).max().max()==1
    d=d.drop_duplicates(keys).sort_values(keys)
    switch=d.groupby('user_id').assignment_id.shift().ne(d.assignment_id)|d.groupby('user_id').sequence_id.shift().ne(d.sequence_id)
    d['block']=switch.groupby(d.user_id).cumsum()
    return d[d.type.eq('MasterySection')&d.tutor_mode.eq('tutor')&~d.answer_type.eq('open_response')].copy().reset_index(drop=True)

def features(d):
    d=d.sort_values(['user_id','order_id']).copy();g=d.groupby(KEY,sort=False)
    n=g.cumcount()+1;lastblock=g.block.shift(-1)
    # Class 0 next event within same block; 1 later block; 2 no later recorded event in window.
    y=np.where(lastblock.isna(),2,np.where(lastblock.eq(d.block),0,1))
    streak=d.correct.eq(1).groupby([d.user_id,d.assignment_id,d.sequence_id, (d.correct.eq(0)).groupby([d.user_id,d.assignment_id,d.sequence_id]).cumsum()]).cumsum().clip(upper=3)
    hint=d.hint_count.fillna(0).clip(lower=0);attempt=d.attempt_count.fillna(0).clip(lower=0);ms=d.ms_first_response
    base=np.column_stack([np.log1p(n),d.correct,streak,n.eq(1)])
    extra=np.column_stack([np.log1p(hint),np.log1p(attempt),np.log1p(ms.fillna(0).clip(lower=0,upper=600000)),ms.isna()|ms.lt(0),d.hint_count.isna(),d.attempt_count.isna(),g.correct.cumsum()/n])
    return d,np.column_stack([base,extra]),y

def score(y,p):
    pred=p.argmax(1);return {'loss':float(log_loss(y,p,labels=[0,1,2])),'accuracy':float((pred==y).mean()),'class_recall':[float((pred[y==k]==k).mean()) for k in range(3)],'class_loss':[float(-np.log(np.maximum(p[y==k,k],1e-15)).mean()) for k in range(3)],'actual':np.bincount(y,minlength=3).__truediv__(len(y)).tolist(),'predicted':p.mean(0).tolist()}

def historical(d,key,seed):
    ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr=d.iloc[ti];te=d.iloc[ei];tr=tr[~tr.user_id.isin(te.user_id)];assert not set(tr.user_id)&set(te.user_id)
    # Learner-disjoint training; labels only within each observed partition,
    # not from future external school records.
    tr,X,y=features(tr);te,TX,ty=features(te)
    assert set(y)==set(ty)=={0,1,2};out={'constant':score(ty,np.tile(np.bincount(y,minlength=3)/len(y),(len(ty),1)))}
    for name,w in [('position_streak',4),('behavior',11)]:
        m=LogisticRegression(max_iter=300).fit(X[:,:w],y);p=m.predict_proba(TX[:,:w]);out[name]=score(ty,p)
    groups=te.groupby(KEY,sort=False);first=groups.head(1);first_y=ty[te.index.get_indexer(first.index)] if te.index.is_unique else None
    return {'train':len(tr),'test':len(te),'groups':groups.ngroups,'models':out,'first_event_no_later':float((first_y==2).mean()),'first_event_later_block':float((first_y==1).mean())}

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=load(a.csv)
    r={'sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'events':len(d),'ambiguous_prefix_verified':ambiguity(),'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__},'synthetic':[synthetic(s) for s in SEEDS],'historical':{k:historical(d,k,s) for k,s in [('user_id',42),('school_id',71)]}}
    Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print(json.dumps(r['historical']));print(json.dumps({k: {j:float(np.mean([x[k][j] for x in r['synthetic']])) for j in r['synthetic'][0][k]} for k in ['truth']}));print(json.dumps({h:{j:float(np.mean([x['horizons'][h][j] for x in r['synthetic']])) for j in r['synthetic'][0]['horizons'][h]} for h in ['5','10','30']}))
if __name__=='__main__':main()
