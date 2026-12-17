"""Run privately with the original UCI zip as argument."""
import hashlib, json, sys, tempfile, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from research.sb03.sdk_check import verified_backend

def replay(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == 'f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4'
    with zipfile.ZipFile(path) as z:
        x = pd.read_csv(z.open('studentAssessment.csv')).merge(
            pd.read_csv(z.open('assessments.csv')), on='id_assessment', validate='m:1')
    x['score'] = pd.to_numeric(x.score.replace('?',np.nan))
    seen = set(x.loc[x.code_presentation.str.startswith('2013'),'id_student'])
    x = x.query("assessment_type != 'Exam' and is_banked == 0").dropna(subset=['score','date_submitted'])
    keys = ['id_student','code_module','code_presentation']
    x = x.sort_values(keys+['date_submitted','id_assessment']).drop_duplicates(keys+['date_submitted'])
    a = x[x.code_presentation.str.startswith('2013')]
    b = x[(x.code_presentation=='2014J') & ~x.id_student.isin(seen)]
    assert set(a.id_student).isdisjoint(b.id_student)
    backend = verified_backend()
    with tempfile.TemporaryDirectory() as d:
        frames = []
        for label,f in [('train',a),('test',b)]:
            f = f[f.code_module.isin(set(a.code_module)&set(b.code_module))].copy()
            f['user'] = pd.factorize(f.id_student)[0]
            f['seq'] = f.groupby(keys).ngroup()
            data = dict(rows=f[['user','seq','code_module','date_submitted','score']].values.tolist())
            sid = backend(root_dir=d).save_snapshot(label,data)
            saved = backend(root_dir=d).load(label,'snapshot:'+sid)['data']
            assert saved == data
            frames.append(pd.DataFrame(saved['rows'],columns=['u','seq','m','day','mark']))
        return frames

def features(f):
    f = f.copy()
    f['y'] = (f.mark>=40).astype(int)
    g = f.groupby('seq')
    f['n'] = g.cumcount()
    f['wins'] = g.y.cumsum()-f.y
    f['miss'] = f.n-f.wins
    f['last'] = g.mark.shift()/100
    f['gap'] = np.log1p(g.day.diff())
    for k in [0,1]:
        w = (f.y==k)*np.exp2(f.day/30)
        f['r'+str(k)] = (w.groupby(f.seq).cumsum()-w)/np.exp2(f.day/30)
    return f

def trace(params, steps):
    prior, learn, guess, slip = params
    state = np.full(len(steps[0][0]),prior)
    for ids,y in steps:
        p = state[ids]*(1-slip)+(1-state[ids])*guess
        yield ids,p,y
        post = state[ids]*np.where(y,(1-slip)/p,slip/(1-p))
        state[ids] = post+(1-post)*learn

def steps(f):
    return [(v.seq.to_numpy(),v.y.to_numpy()) for _,v in f.groupby('n')]

def bkt(a,b):
    out = pd.Series(index=b.index,dtype=float)
    for m,v in a.groupby('m'):
        train = steps(v.assign(seq=pd.factorize(v.seq)[0]))
        def loss(t):
            return sum(-np.log(np.where(y,p,1-p)).sum() for _,p,y in trace(t,train))
        fits = [minimize(loss,t,bounds=[(.001,.999),(.0001,.999),(.001,.95),(.001,.49)],
                         constraints=[dict(type='ineq',fun=lambda z:.999-z[2]-z[3])],
                         method='SLSQP',options={'maxiter':500})
                for t in [[.8,.1,.4,.05],[.3,.3,.6,.1],[.5,.05,.2,.2]]]
        best = min((r for r in fits if r.success),key=lambda r:r.fun)
        test = b[b.m==m].copy()
        test['seq'] = pd.factorize(test.seq)[0]
        for (_,rows),(_,p,_) in zip(test.groupby('n'),trace(best.x,steps(test)),strict=True):
            out.loc[rows.index] = p
    return out

def run(path):
    a,b = map(features,replay(path))
    pred = pd.DataFrame({'BKT':bkt(a,b)})
    a,b = a[a.n>0],b[b.n>0]
    pred = pred.loc[b.index]
    pred['module'] = b.m.map(a.groupby('m').y.mean())
    for name,cols in [('last',['last']),('PFA',['wins','miss']),('recent',['wins','miss','r0','r1','gap'])]:
        def design(f):
            return pd.concat([pd.get_dummies(f.m,dtype=float),f[cols]],axis=1)
        model = LogisticRegression(max_iter=1000,tol=1e-9).fit(design(a),a.y)
        assert model.n_iter_[0]<1000
        pred[name] = model.predict_proba(design(b))[:,1]
    assert pred.index.equals(b.index) and ((pred>0)&(pred<1)).all().all()
    loss = pred.sub(b.y,axis=0)**2
    per = loss.groupby(b.u).mean()
    ll = -np.log(pred.where(b.y.astype(bool),1-pred,axis=0))
    def interval(d):
        h = 1.96*d.std()/np.sqrt(len(d))
        return [d.mean()-h,d.mean(),d.mean()+h]
    assert b.groupby('m').u.nunique().min()>30
    return dict(train_rows=len(a),test_rows=len(b),test_users=len(per),
                brier=per.mean().to_dict(),logloss=ll.groupby(b.u).mean().mean().to_dict(),
                by_module=loss.groupby([b.m,b.u]).mean().groupby(level=0).mean().to_dict(),
                versus_module={k:interval(per[k]-per.module) for k in per},
                recent_vs_PFA=interval(per.recent-per.PFA))

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
