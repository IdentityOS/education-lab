"""D21-B: prospective fresh synthetic bank confirmation, no human data."""
import itertools as it, json, time, hashlib
from pathlib import Path
import numpy as np
import discovery as d

def configuration(name):
    if name=='H':
        prior=(.40,.70); T=(.10,.24,.36); R=(.45,.70,.92); S=(-.70,.70); offset=20000
        stress=[dict(T=.29,r=.63,s=.10,prior=prior),dict(T=.36,r=.35,s=.70,prior=prior,dose_ret=True)]
    elif name=='L':
        prior=(.10,.35); T=(.14,.24,.34); R=(.50,.72,.93); S=(-.05,.05); offset=30000
        stress=[dict(T=.19,r=.84,s=0.,prior=prior),dict(T=.24,r=.55,s=.05,prior=(.55,.80))]
    else: raise ValueError(name)
    return [dict(T=t,r=r,s=s,prior=prior) for t,r,s in it.product(T,R,S)],stress,offset

def evaluate(name):
    d.BANK,d.STRESS,offset=configuration(name);d.REPS=500
    P,D=d.matrices(); L,H,delta=d.setup(P,D); results=[];audit=[]
    for i in range(len(P)):
        # The core only reads P[wi] to draw observations; use the fresh seed offset.
        a,b=d.run_world({i+offset:P[i]},D,L,H,delta,i+offset);results.append(a);audit.append(b)
    eligible=np.flatnonzero(abs(D[:len(d.BANK)])>=.05);small=np.flatnonzero(abs(D[:len(d.BANK)])<.05);stress=np.arange(len(d.BANK),len(P));methods=d.METHODS+('audit',)
    per=[{m:d.summarize(v,D[i]) for m,v in r.items()} for i,r in enumerate(results)]
    def group(ids,m):return {k:float(np.mean([per[i][m][k] for i in ids])) for k in per[0][m]} if len(ids) else {}
    groups={n:{m:group(ids,m) for m in methods} for n,ids in [('eligible',eligible),('small',small),('stress',stress)]}
    g=groups['eligible']; q=[m for m in d.METHODS if m!='sign_mi' and g[m]['correct']>=.95];best=min(q,key=lambda m:g[m]['learners']) if q else None
    savings=1-g['sign_mi']['learners']/g[best]['learners'] if best else None
    gates=dict(accuracy=g['sign_mi']['correct']>=.95,efficiency=bool(best and savings>=.25),wrong_sign=bool(best and g['sign_mi']['wrong']<=g[best]['wrong']+.01),ood_wrong_sign=groups['stress']['sign_mi']['wrong']<=groups['stress']['direct']['wrong']+.01)
    rng=np.random.default_rng(offset+19000); idx=rng.integers(0,d.REPS,(500,len(eligible),d.REPS));w=np.arange(len(eligible))[None,:,None];boot={}
    for m in d.METHODS:
        if m=='sign_mi':continue
        a=np.array([results[i]['sign_mi'][1] for i in eligible]);b=np.array([results[i][m][1] for i in eligible]);ca=np.array([results[i]['sign_mi'][0]*np.sign(D[i])>0 for i in eligible]);cb=np.array([results[i][m][0]*np.sign(D[i])>0 for i in eligible]);wa=np.array([results[i]['sign_mi'][0]*np.sign(D[i])<0 for i in eligible]);wb=np.array([results[i][m][0]*np.sign(D[i])<0 for i in eligible])
        boot[m]=dict(savings_ci=np.quantile(1-a[w,idx].mean((1,2))/b[w,idx].mean((1,2)),[.025,.975]).tolist(),accuracy_diff_ci=np.quantile((ca[w,idx].astype(float)-cb[w,idx]).mean((1,2)),[.025,.975]).tolist(),wrong_diff_ci=np.quantile((wa[w,idx].astype(float)-wb[w,idx]).mean((1,2)),[.025,.975]).tolist())
    return dict(bank=d.BANK,stress=d.STRESS,probabilities=P.tolist(),effects=D.tolist(),eligible=eligible.tolist(),small=small.tolist(),groups=groups,per_world=per,bootstrap=boot,best_qualifying=best,savings=savings,gates=gates,audit_first_crossing_mean=[float(a.mean()) for a in audit])

def main():
    t=time.monotonic();out={k:evaluate(k) for k in ('H','L')};out['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();out['core_sha256']=hashlib.sha256(Path(d.__file__).read_bytes()).hexdigest();Path('confirmation.json').write_text(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+'\n');print('elapsed',time.monotonic()-t)
    for k in ('H','L'):
        r=out[k];print(k,r['gates'],r['best_qualifying'],r['savings'],len(r['eligible']));print(json.dumps(r['groups'],indent=2))
if __name__=='__main__':main()
