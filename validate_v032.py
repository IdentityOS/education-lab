"""Frozen grouped replication; export only aggregate evidence."""
import argparse, hashlib, json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from evaluate import COLS, LIMITS, clean, rows, schedule, stats, comparison, generate
from calibration_engine import CalibratedEngine, generate_calibrated
from learner_engine import Engine

SEEDS=(3201,3202,3203)
MODELS=('iid','v02','adjusted10')

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def external(path):
    required=COLS+['school_id','original','problem_log_id','start_time','problem_type']
    d=pd.read_csv(path,usecols=required,encoding='latin1',on_bad_lines='error',low_memory=False)
    raw=len(d)
    for k in COLS+['school_id','original','problem_log_id']:d[k]=pd.to_numeric(d[k],errors='coerce')
    d['start_time']=pd.to_datetime(d.start_time,errors='coerce',utc=True,format='mixed')
    d=d[d.original.eq(1)&d.correct.between(0,1)&~d.problem_type.eq('open_response')&d.problem_type.notna()].dropna(subset=required).copy()
    integer=[k for k in COLS+['school_id','problem_log_id'] if k!='correct']
    for k in integer:d=d[np.isfinite(d[k])&d[k].eq(np.floor(d[k]))]
    d=d[d.hint_count.ge(0)&d.attempt_count.ge(0)&d.ms_first_response.ge(0)]
    keys=['user_id','problem_log_id'];d=d[COLS+['school_id','start_time','problem_log_id']].drop_duplicates()
    d=d[~d.duplicated(keys,keep=False)].copy();d['correct']=d.correct.eq(1).astype(int)
    d=d.sort_values(['user_id','start_time','problem_log_id']);d[integer]=d[integer].astype('int64')
    return d,dict(raw_rows=raw,retained_rows=len(d),excluded_rows=raw-len(d))

def folds(d):
    if d.empty or d[['user_id','school_id']].isna().any().any():raise ValueError('Missing school/learner or empty data')
    if d.groupby('user_id').school_id.nunique().max()!=1:raise ValueError('Learners cross schools; connected-group split required')
    if d.school_id.nunique()<5:raise ValueError('Need at least five schools')
    for a,b in GroupKFold(n_splits=5).split(d,groups=d.school_id):
        tr,te=d.iloc[a],d.iloc[b]
        if set(tr.user_id)&set(te.user_id) or set(tr.school_id)&set(te.school_id):raise ValueError('Leakage')
        yield tr,te

def average(ss):return {k:float(np.mean([s[k] for s in ss])) for k in LIMITS}
def finite(m):return all(np.isfinite(list(m.values()))) and all(m[k]>0 for k in LIMITS if k.startswith('time_'))
def score(actual,ss):
    m=average(ss)
    if not finite(actual) or not finite(m) or not all(finite(s) for s in ss):raise ValueError('Undefined metrics')
    return dict(mean=m,**comparison(actual,m),seed_errors=[comparison(actual,s)['normalized_error'] for s in ss])

def bootstrap(deltas):
    if len(deltas)<5:return None
    x=np.asarray(deltas);rng=np.random.default_rng(3204);means=x[rng.integers(0,len(x),(2000,len(x)))].mean(axis=1)
    return dict(schools=len(x),mean=float(x.mean()),ci95=np.quantile(means,[.025,.975]).tolist())

def evaluate(d):
    results=[];pool_actual=[];pool={n:[[] for _ in SEEDS] for n in MODELS};school_deltas=[];excluded=eligible=excluded_rows=0
    for i,(tr,te) in enumerate(folds(d),1):
        train=rows(tr);actual_rows=rows(te);inputs=schedule(te);actual=stats(actual_rows);pool_actual.extend(actual_rows)
        base=Engine().fit(train);adj=CalibratedEngine('adjusted',10).fit(train)
        sims={n:[generate_calibrated(adj,inputs,s) if n=='adjusted10' else generate(base,inputs,s,n=='iid') for s in SEEDS] for n in MODELS}
        m={n:score(actual,[stats(r) for r in sims[n]]) for n in MODELS}
        for n in MODELS:
            for j,r in enumerate(sims[n]):pool[n][j].extend(r)
        for ix in te.reset_index(drop=True).groupby('school_id').indices.values():
            sub=te.iloc[ix];counts=sub.groupby('user_id').size()
            if len(ix)<200 or counts.ge(10).sum()<20:
                excluded+=1;excluded_rows+=len(ix);continue
            try:
                a=stats([actual_rows[j] for j in ix]);b=score(a,[stats([r[j] for j in ix]) for r in sims['v02']]);c=score(a,[stats([r[j] for j in ix]) for r in sims['adjusted10']]);school_deltas.append(b['normalized_error']-c['normalized_error']);eligible+=1
            except ValueError:excluded+=1;excluded_rows+=len(ix)
        results.append(dict(fold=i,train_rows=len(tr),test_rows=len(te),test_schools=int(te.school_id.nunique()),test_students=int(te.user_id.nunique()),cold_items=float((~te.problem_id.isin(tr.problem_id)).mean()),actual=actual,models=m))
        print('fold',i,len(te),{n:round(m[n]['normalized_error'],4) for n in MODELS},flush=True)
    actual=stats(pool_actual);pooled={n:score(actual,[stats(r) for r in pool[n]]) for n in MODELS};macro={n:float(np.mean([f['models'][n]['normalized_error'] for f in results])) for n in MODELS};ci=bootstrap(school_deltas)
    gate=dict(macro=macro['adjusted10']<macro['v02'],pooled=pooled['adjusted10']['normalized_error']<pooled['v02']['normalized_error'],school_ci=ci is not None and ci['ci95'][0]>0,lower_tail=all(f['models']['adjusted10']['errors']['student_q10']<=f['models']['v02']['errors']['student_q10'] for f in results),all_targets=all(pooled['adjusted10']['passed'].values()))
    return dict(folds=results,pooled_actual=actual,pooled=pooled,fold_macro=macro,school_bootstrap=ci,eligible_schools=eligible,excluded_schools=excluded,excluded_school_rows=excluded_rows,gate=gate,robustness_pass=all(gate.values()),generated_events=len(d)*len(SEEDS)*len(MODELS))

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--schema',choices=['2009','2012'],required=True);p.add_argument('--out',required=True);a=p.parse_args();t=time.monotonic()
    sha=digest(a.csv);old=json.loads(Path(__file__).with_name('results_v02.json').read_text())['dataset_sha256']
    if a.schema=='2012' and sha==old:raise ValueError('Original dataset cannot be independent')
    if a.schema=='2009':d=clean(a.csv);audit=dict(retained_rows=len(d))
    else:d,audit=external(a.csv)
    r=dict(schema=a.schema,dataset_sha256=sha,audit=audit,seeds=SEEDS,thresholds=LIMITS,students=int(d.user_id.nunique()),schools=int(d.school_id.nunique()),external_provenance='requires human verification' if a.schema=='2012' else 'previously inspected',**evaluate(d));r['elapsed_seconds']=time.monotonic()-t
    Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print('done',r['elapsed_seconds'],flush=True)
if __name__=='__main__':main()
