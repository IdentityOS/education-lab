"""Re-score already published aggregates only. No refit or individual inputs."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import binom

path=Path(__file__).resolve().parents[2]/'workbench/human/results/etrials-retro-1'
models=json.loads((path/'predictions.json').read_text())
test=[r for r in json.loads((path/'per_contrast.json').read_text())['contrasts'] if r['split']=='test']
key=lambda r:(r['experiment_id'],r['pair'])
truth={key(r):r['effect'] for r in test}
assert len(truth)==len(test)==27
models['zero']=[dict(r,prediction=0,ci_low=None,ci_high=None,abstain=True) for r in models['global_mean']]
ids=sorted(set(k[0] for k in truth))
out=dict(clusters=len(ids),test_rows=len(test),models={})
errors={}
for name, rows in models.items():
    assert sorted(key(r) for r in rows)==sorted(truth)
    assert all(r['truth']==truth[key(r)] for r in rows)
    err=[abs(r['prediction']-r['truth']) for r in rows]
    grouped=np.array([np.mean([v for v,r in zip(err,rows) if r['experiment_id']==eid]) for eid in ids])
    errors[name]=grouped
    covered=[r['ci_low']<=r['truth']<=r['ci_high'] for r in rows if r['ci_low'] is not None]
    material=[r for r in rows if abs(r['truth'])>=.02]
    correct=lambda r:bool(not r['abstain'] and r['prediction']*r['truth']>0)
    out['models'][name]=dict(mae=np.mean(err),experiment_mae=np.mean(grouped),
        material_n=len(material),correct=sum(map(correct,material)),
        positives_correct=sum(correct(r) for r in material if r['truth']>0),
        negatives_correct=sum(correct(r) for r in material if r['truth']<0),
        positive_n=sum(r['truth']>0 for r in material),
        abstentions=sum(bool(r['abstain']) for r in rows),
        covered=sum(covered) if covered else None,intervals=len(covered))
d=errors['ridge_metadata']-errors['zero']
boot=np.random.default_rng(412).choice(d,size=(10000,len(d))).mean(axis=1)
out['ridge_minus_zero']=dict(mean=d.mean(),interval=np.quantile(boot,[.025,.975]).tolist(),
                              improved=int((d<0).sum()))
for n in range(1,2000):
    # Symmetric two-sided exact conditional sign test
    k=int(binom.ppf(.025,n,.5))
    if binom.cdf(k,n,.5)>.025:
        k-=1
    power=binom.cdf(k,n,.65)+binom.sf(n-k-1,n,.65)
    if power>=.80:
        out['planning_only']=dict(discordances=n,lower=k,upper=n-k,
                                   alpha=2*binom.cdf(k,n,.5),power=power)
        break
print(json.dumps(out,indent=2,allow_nan=False))
