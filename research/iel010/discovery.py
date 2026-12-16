"""IEL-010: exact finite-bank educational design benchmark; synthetic only."""
import itertools as it, json, math, hashlib, time, platform
from collections import defaultdict
from pathlib import Path
import numpy as np
import scipy
from scipy.special import xlogy
from scipy.stats import binom

BATCH=16; ROUNDS=64; REPS=100; NBOOT=500
DESIGNS=list(it.product(('A','B'),('fixed','reactive'),(2,4,8),(0,1)))
TARGET=[DESIGNS.index((a,'reactive',8,1)) for a in ('A','B')]
METHODS=('balanced','direct','eig','sign_mi','evsi','target_evsi')
BANK=[dict(T=t,r=r,s=s) for t,r,s in it.product((.12,.22,.32),(.5,.75,.95),(-.4,.4))]
STRESS=[dict(T=.27,r=.65,s=0),dict(T=.17,r=.85,s=.1),dict(T=.22,r=.55,s=.4,prior=(.55,.8)),dict(T=.32,r=.35,s=.4,dose_ret=True)]

def expected(w,d):
    arm,policy,n,delay=d
    T,r,s=(w['T'],w['r'],w['s']) if arm=='A' else (.22,.75,0.)
    if arm=='A' and w.get('dose_ret'):r={2:.95,4:.75,8:.35}[n]
    prior=w.get('prior',(.2,.55)); mass={}
    for a,b in it.product((0,1),repeat=2):
        mass[a,b,0,0]=(prior[0] if a else 1-prior[0])*(prior[1] if b else 1-prior[1])
    for t in range(n):
        nxt=defaultdict(float)
        for (a,b,last,y),v in mass.items():
            k=t%2 if policy=='fixed' or t==0 or y else last
            q=(a,b)[k]; e=.86 if q else .20
            odds=e/(1-e)*math.exp(s); p=odds/(1+odds)
            for ok,py in ((0,1-p),(1,p)):
                acq=1. if q else T
                for new,pq in ((0,1-acq),(1,acq)):
                    state=(new,b,k,ok) if k==0 else (a,new,k,ok)
                    nxt[state]+=v*py*pq
        mass=nxt
        assert abs(sum(mass.values())-1)<1e-12
    return sum(v*(.20+.66*(a+b)/2*(r if delay else 1)) for (a,b,_,_),v in mass.items())

def matrices():
    P=np.array([[expected(w,d) for d in DESIGNS] for w in BANK+STRESS]); delta=P[:,TARGET[0]]-P[:,TARGET[1]]
    return P,delta

def entropy(p,axis=-1):return -xlogy(p,p).sum(axis=axis)

def setup(P,delta):
    # design, model, count
    L=binom.pmf(np.arange(BATCH+1)[None,None,:],BATCH,P[:len(BANK)].T[:,:,None]); assert np.allclose(L.sum(-1),1)
    return L,entropy(L),delta[:len(BANK)]

def values(post,L,H,D,method):
    # joint posterior mass over model and potential count, predictive marginal
    pred=np.einsum('rm,dmk->rdk',post,L,optimize=True)
    if method=='eig':return entropy(pred)-post@H.T
    pos=D>0; neg=~pos
    if method=='sign_mi':
        j=np.einsum('rm,dmk->rdk',post*pos,L,optimize=True)
        other=np.maximum(0,pred-j)
        return entropy(np.stack((post[:,pos].sum(1),post[:,neg].sum(1)),axis=1))[:,None]-(-xlogy(j,np.divide(j,pred,out=np.zeros_like(j),where=pred>0))-xlogy(other,np.divide(other,pred,out=np.zeros_like(other),where=pred>0))).sum(-1)
    posloss=post*np.maximum(D,0); negloss=post*np.maximum(-D,0)
    # baseline loss when choose B vs A; future expectation integrates count
    j1=np.einsum('rm,dmk->rdk',posloss,L,optimize=True);j2=np.einsum('rm,dmk->rdk',negloss,L,optimize=True)
    return np.minimum(posloss.sum(1),negloss.sum(1))[:,None]-np.minimum(j1,j2).sum(-1)

def posterior_update(post,L,d,k):
    p=post*L[d,:,k]; return p/p.sum(1,keepdims=True)

def run_world(P,D,L,H,delta,wi):
    r=np.random.default_rng(10000+wi); draws=r.binomial(BATCH,P[wi][None,:,None],size=(REPS,len(DESIGNS),ROUNDS)); results={}
    for method in METHODS:
        post=np.full((REPS,len(BANK)),1/len(BANK)); visits=np.zeros((REPS,len(DESIGNS)),int); decision=np.zeros(REPS,int); rounds=np.full(REPS,ROUNDS); costs=np.zeros(REPS,int); delayed=np.zeros(REPS,int)
        for t in range(ROUNDS):
            ix=np.flatnonzero(decision==0)
            if len(ix)==0:break
            p=post[ix]
            if method=='balanced':d=np.full(len(ix),t%len(DESIGNS))
            elif method=='direct':d=np.full(len(ix),TARGET[t%2])
            else:
                val=values(p,L,H,delta,method)
                if method=='target_evsi':d=np.array(TARGET)[val[:,TARGET].argmax(1)]
                else:d=val.argmax(1)
            k=draws[ix,d,visits[ix,d]];visits[ix,d]+=1
            post[ix]=posterior_update(p,L,d,k)
            costs[ix]+=BATCH*np.array([DESIGNS[j][2] for j in d]);delayed[ix]+=BATCH*np.array([DESIGNS[j][3] for j in d]);
            q=post[ix][:,delta>0].sum(1); a=np.where(q>=.95,1,np.where(q<=.05,-1,0));done=ix[a!=0];decision[done]=a[a!=0];rounds[done]=t+1
        results[method]=(decision,rounds*BATCH,costs,delayed)
    # Separate full-cap direct trial. First crossing recorded, no posterior assumption.
    counts=draws[:,TARGET,:ROUNDS//2].cumsum(axis=2); n=BATCH*np.arange(1,ROUNDS//2+1);rad=np.sqrt(np.log(2*2*(ROUNDS//2)/.05)/(2*n)); dif=(counts[:,0]-counts[:,1])/n
    signs=np.where(dif>2*rad,1,np.where(dif< -2*rad,-1,0)); found=(signs!=0).any(1); first=(signs!=0).argmax(1);dec=np.where(found,signs[np.arange(REPS),first],0);audit=np.where(found,(first+1)*2*BATCH,ROUNDS*BATCH)
    results['audit']=(dec,np.full(REPS,ROUNDS*BATCH),np.full(REPS,ROUNDS*BATCH*8),np.full(REPS,ROUNDS*BATCH));return results,audit

def summarize(a,delta):
    dec,n,cost,delay=a; correct=dec*np.sign(delta)>0; wrong=dec*np.sign(delta)<0
    return dict(correct=float(correct.mean()),wrong=float(wrong.mean()),abstain=float((dec==0).mean()),learners=float(n.mean()),practice=float(cost.mean()),delayed=float(delay.mean()),wrong_regret=float(wrong.mean()*abs(delta)),conditional_correct=float(correct.sum()/max(1,(dec!=0).sum())))

def main():
    start=time.monotonic();P,D=matrices();L,H,delta=setup(P,D); immediate=[i for i,d in enumerate(DESIGNS) if not d[-1]];cert=[]
    for a,b in it.combinations(range(len(BANK)),2):
        if max(abs(P[a,immediate]-P[b,immediate]))<1e-12 and D[a]*D[b]<0 and min(abs(D[a]),abs(D[b]))>=.05:cert.append((a,b))
    print('effects',D,'certificate',cert,flush=True); allruns=[]; aud=[]
    for wi in range(len(P)):
        res,au=run_world(P,D,L,H,delta,wi);allruns.append(res);aud.append(au);print('world',wi,flush=True)
    eligible=np.flatnonzero(abs(D[:len(BANK)])>=.05); small=np.flatnonzero(abs(D[:len(BANK)])<.05); stress=np.arange(len(BANK),len(P)); allmethods=METHODS+('audit',)
    def group(ids,m):
        vals=[summarize(allruns[i][m],D[i]) for i in ids];return {k:float(np.mean([v[k] for v in vals])) for k in vals[0]} if len(vals) else {}
    groups={name:{m:group(ids,m) for m in allmethods} for name,ids in [('eligible',eligible),('small',small),('stress',stress)]}
    qualifiers=[m for m in METHODS if m!='evsi' and groups['eligible'][m]['correct']>=.95];best=min(qualifiers,key=lambda m:groups['eligible'][m]['learners']) if qualifiers else None
    gate1=groups['eligible']['evsi']['correct']>=.95; savings=None if best is None else 1-groups['eligible']['evsi']['learners']/groups['eligible'][best]['learners']; gate2=bool(savings is not None and savings>=.25)
    # Paired within-world bootstrap, preserving truth counts. Compare EVSI to every competitor.
    rng=np.random.default_rng(19999); idx=rng.integers(0,REPS,(NBOOT,len(eligible),REPS)); boot={}
    for m in METHODS:
        if m=='evsi':continue
        ea=np.array([allruns[i]['evsi'][1] for i in eligible]); eb=np.array([allruns[i][m][1] for i in eligible]);ca=np.array([allruns[i]['evsi'][0]*np.sign(D[i])>0 for i in eligible]);cb=np.array([allruns[i][m][0]*np.sign(D[i])>0 for i in eligible]);w=np.arange(len(eligible))[None,:,None];ratio=1-ea[w,idx].mean((1,2))/eb[w,idx].mean((1,2)); diff=(ca[w,idx].astype(float)-cb[w,idx]).mean((1,2));boot[m]=dict(savings_ci=np.quantile(ratio,[.025,.975]).tolist(),accuracy_diff_ci=np.quantile(diff,[.025,.975]).tolist())
    out=dict(designs=DESIGNS,target=TARGET,bank=BANK,stress=STRESS,probabilities=P.tolist(),effects=D.tolist(),eligible=eligible.tolist(),small=small.tolist(),certificates=cert,groups=groups,per_world=[{m:summarize(a,D[i]) for m,a in v.items()} for i,v in enumerate(allruns)],audit_first_crossing_mean=[float(a.mean()) for a in aud],bootstrap=boot,best_qualifying=best,savings=savings,gates=dict(accuracy=gate1,efficiency=gate2,certificate=bool(cert)),versions=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    Path('results.json').write_text(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+'\n');print(json.dumps(groups,indent=2));print('GATES',out['gates'],'best',best,'savings',savings,'elapsed',time.monotonic()-start)
if __name__=='__main__':main()
