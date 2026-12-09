"""IEL-004: exploratory individual dynamics; authorized historical data only."""
import argparse, hashlib, json, math, platform
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, brier_score_loss
from fidelity import clean, priors

SEEDS = (2026, 2027, 2028, 2029, 2030)
MODELS = {'exposure': 2, 'skill_history': 5, 'individual_history': 9}

def sequence(d, z, model=None, seed=0, width=9):
    """Read each outcome after forming features; generated mode never reads it."""
    rng = np.random.default_rng(seed)
    X = np.empty((len(d), width)); ys = np.empty(len(d), dtype=int)
    user = None; skills = {}; total = successes = 0
    source = d.correct.to_numpy() if model is None else None
    for i, (uid, skill) in enumerate(zip(d.user_id, d.skill_id)):
        if uid != user:
            user = uid; skills = {}; total = successes = 0
        n, s, last, streak, last_at = skills.get(skill, (0, 0, -1, 0, -1))
        x = (z[i], math.log1p(n), last, (s+1)/(n+2), math.log1p(streak),
             (successes+1)/(total+2), math.log1p(total),
             math.log1p(total-last_at-1) if n else 0, (s+1)/(n+2)*math.log1p(n))[:width]
        X[i] = x
        y = int(source[i]) if model is None else int(rng.random() < 1/(1+math.exp(-float(model.intercept_[0]+model.coef_[0]@X[i]))))
        ys[i] = y; skills[skill] = (n+1, s+y, y, 0 if y else streak+1, total)
        total += 1; successes += y
    return X, ys

def metrics(d, y):
    q = d[['user_id','skill_id']].copy(); q['y'] = y
    g = q.groupby(['user_id','skill_id'], sort=False)
    q['n'] = g.cumcount()+1; q['prev'] = g.y.shift(); q['prev2'] = g.y.shift(2)
    q['length'] = g.y.transform('size')
    u = q.groupby('user_id').y.agg(['mean','size']); u = u[u['size']>=10]['mean']
    early = q[q.groupby('user_id').cumcount()<5].groupby('user_id').y.agg(['mean','size']); early = early[early['size']==5]['mean']
    e = q[q.length.ge(6)&q.n.le(6)].copy(); e['late'] = e.n.gt(3)
    if e.user_id.nunique()<30: raise ValueError('insufficient aggregate coverage')
    gain = e.groupby(['user_id','skill_id','late']).y.mean().unstack(); gain = (gain[True]-gain[False]).groupby('user_id').mean()
    if min(len(u),len(early),len(gain))<30: raise ValueError('insufficient aggregate coverage')
    mask = q.prev.eq(0)&q.prev2.eq(0)
    if mask.sum()<30: raise ValueError('insufficient repeated-error transitions')
    return {'learner_accuracy_sd':float(u.std(ddof=0)), 'learner_accuracy_quantiles':u.quantile([.1,.5,.9]).tolist(), 'first_five_sd':float(early.std(ddof=0)), 'gain_mean':float(gain.mean()), 'gain_sd':float(gain.std(ddof=0)), 'after_two_errors':float(q.loc[mask,'y'].mean()), 'after_error':float(q.loc[q.prev.eq(0),'y'].mean()), 'after_correct':float(q.loc[q.prev.eq(1),'y'].mean()), 'learners_10plus':len(u), 'learners_gain':len(gain), 'learners_first_five':len(early)}

def evaluate(d, key, seed):
    ti, ei = next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]))
    tr=d.iloc[ti].copy().reset_index(drop=True); te=d.iloc[ei].copy().reset_index(drop=True)
    tr=tr[~tr.user_id.isin(te.user_id)].reset_index(drop=True)
    assert not set(tr.user_id)&set(te.user_id)
    z=np.empty(len(tr)); f=tr.user_id.to_numpy(dtype=int)%5
    for i in range(5): z[f==i]=priors(tr[f!=i],tr[f==i])
    tz=priors(tr,te); X,y=sequence(tr,z); TX,ty=sequence(te,tz)
    actual=metrics(te,ty); out={}
    for name,w in MODELS.items():
        m=LogisticRegression(max_iter=300).fit(X[:,:w],y)
        p=m.predict_proba(TX[:,:w])[:,1]
        reps=[metrics(te,sequence(te,tz,m,s,w)[1]) for s in SEEDS]
        out[name]={'prequential_log_loss':float(log_loss(ty,p)), 'prequential_brier':float(brier_score_loss(ty,p)), 'generated':{k:np.mean([r[k] for r in reps],axis=0).tolist() for k in actual}, 'seed_ranges':{k:[min(r[k] for r in reps),max(r[k] for r in reps)] for k in ['learner_accuracy_sd','gain_sd','after_two_errors']}}
    return {'train_rows':len(tr),'test_rows':len(te),'test_learners':int(te.user_id.nunique()),'actual':actual,'models':out}

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=clean(a.csv)
    r={'dataset_sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'clean_rows':len(d),'seeds':SEEDS,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__},'splits':{k:evaluate(d,k,s) for k,s in [('user_id',42),('school_id',71)]}}
    Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print(json.dumps(r,allow_nan=False))
if __name__=='__main__':main()
