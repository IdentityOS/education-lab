"""IEL-006: stopping sensitivity and bounded/skill-specific mechanisms; local data only."""
import argparse, hashlib, json, platform
from pathlib import Path
import numpy as np
import pandas as pd
import scipy, sklearn, numba
from scipy.optimize import minimize
from scipy.special import expit, logit
from sklearn.metrics import log_loss
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LogisticRegression
from mechanisms import (SEEDS, clean, priors, arrays, feature_pass, bkt_pass, fit_bkt, summarize, metrics)
CAP=1.0
SHRINK=100.0
MIN_SKILL=200
EMISSION_BOUNDS=[(.001,.999),(.001,.999),(.01,.25),(.01,.20),(0.,2.)]

def gain(y,mask):
    return float((y[mask,3:6].mean(1)-y[mask,:3].mean(1)).mean())

def synthetic(seed=2026,n=20000):
    def trajectory(rng):
        p0=np.where(rng.random(n)<.5,.15,.65)
        learned=rng.random(n)<p0; y=np.empty((n,12),dtype=int)
        for j in range(12):
            y[:,j]=rng.random(n)<np.where(learned,.9,.2)
            learned |= rng.random(n)<.18
        return y
    y=trajectory(np.random.default_rng(seed)); replay=trajectory(np.random.default_rng(seed+100))
    length=np.full(n,12); streak=np.zeros(n,int)
    for j in range(12):
        streak=np.where(y[:,j],streak+1,0);length[(length==12)&(streak>=3)]=j+1
    mask=length>=6;full=np.ones(n,bool)
    return {'full_gain':gain(y,full),'selected_gain':gain(y,mask),'replay_gain':gain(replay,mask),'full_curve':y.mean(0).tolist(),'available_curve':[float(y[length>j,j].mean()) for j in range(12)],'selected_curve':y[mask,:6].mean(0).tolist(),'replay_curve':replay[mask,:6].mean(0).tolist(),'selected_fraction':float(mask.mean()),'count':n}

def selection_audit(d,y):
    q=d[['user_id','skill_id']].copy();q['y']=y;g=q.groupby(['user_id','skill_id'],sort=False)
    q['n']=g.cumcount()+1;q['length']=g.y.transform('size')
    first=q[q.n<=3].groupby(['user_id','skill_id']).agg(n=('y','size'),wins=('y','sum'),length=('length','first'))
    first=first[first.n==3]; rates={}
    for w in range(4):
        s=first[first.wins==w];rates[str(w)]={'n':len(s),'reach6':float(s.length.ge(6).mean())} if len(s)>=30 else None
    avail=q[q.n<=6].groupby('n').y.agg(['mean','size']);bal=q[q.length.ge(6)&q.n.le(6)].groupby('n').y.mean()
    return {'reach6_by_first3':rates,'available_curve':avail['mean'].tolist(),'available_counts':avail['size'].tolist(),'balanced_curve':bal.tolist()}

def bound_fit(X,y):
    m=LogisticRegression(max_iter=300).fit(X,y);start=np.r_[m.intercept_,m.coef_[0]]
    def fun(w):
        z=w[0]+X@w[1:];p=expit(z);err=p-y
        return (np.mean(np.logaddexp(0,z)-y*z)+.5*np.sum(w[1:]**2)/len(y),np.r_[err.mean(),X.T@err/len(y)+w[1:]/len(y)])
    bounds=[(None,None)]*len(start);bounds[6]=(0.,CAP);start[6]=np.clip(start[6],0,CAP)
    fit=minimize(fun,start,jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':300,'ftol':1e-11})
    if not fit.success:raise RuntimeError(str(fit.message))
    return fit.x

def constrained(arr):
    u,k,z,y=arr;zero=np.zeros(len(y))
    def expand(w):return np.array([w[0],w[0],w[1],w[1],w[2],w[3],w[4]])
    def fun(w):
        p,_=bkt_pass(u,k,z,y,zero,expand(w),False);return -np.mean(y*np.log(p)+(1-y)*np.log1p(-p))
    fits=[minimize(fun,x,bounds=EMISSION_BOUNDS,method='L-BFGS-B',options={'ftol':1e-8,'eps':1e-6,'maxiter':150}) for x in ([.25,.15,.2,.1,.7],[.65,.05,.15,.15,.5])]
    valid=[r for r in fits if r.success and np.isfinite(r.fun)]
    if not valid:
        r=minimize(fun,min(fits,key=lambda x:x.fun).x,bounds=EMISSION_BOUNDS,method="Powell",options={"maxiter":150,"ftol":1e-8})
        if not r.success:raise RuntimeError(str(r.message))
        valid=[r]
    r=min(valid,key=lambda x:x.fun)
    return expand(r.x)

def fit_skill(d,arr,base):
    u,k,z,y=arr;theta={};fallback=0;anchor=logit(base[[0,2]])
    for skill,ii in d.groupby('skill_id',sort=False).indices.items():
        if len(ii)<MIN_SKILL:fallback+=1;continue
        uu,zz,yy=u[ii],z[ii],y[ii];kk=np.zeros(len(ii),np.int64);zero=np.zeros(len(ii))
        def expand(w):
            p,t=expit(w);return np.array([p,p,t,t,*base[4:]])
        def obj(w):
            p,_=bkt_pass(uu,kk,zz,yy,zero,expand(w),False)
            return -np.mean(yy*np.log(p)+(1-yy)*np.log1p(-p))+SHRINK/(2*len(ii))*np.sum((w-anchor)**2)
        r=minimize(obj,anchor,bounds=[(-6.9,6.9)]*2,method='L-BFGS-B',options={'maxiter':100,'ftol':1e-8,'eps':1e-6})
        if not r.success:
            r=minimize(obj,r.x,bounds=[(-6.9,6.9)]*2,method='Powell',options={'maxiter':100,'ftol':1e-8})
            if not r.success:raise RuntimeError('skill optimizer failed')
        theta[skill]=expand(r.x)
    return theta,fallback

def skill_pass(d,arr,base,theta,draws,generated):
    u,k,z,y=arr;p=np.empty(len(y));ys=np.empty(len(y),np.int64)
    for skill,ii in d.groupby('skill_id',sort=False).indices.items():
        p[ii],ys[ii]=bkt_pass(u[ii],np.zeros(len(ii),np.int64),z[ii],y[ii],draws[ii],theta.get(skill,base),generated)
    return p,ys

def evaluate(d,key,seed):
    ti,ei=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=seed).split(d,groups=d[key]));tr=d.iloc[ti].reset_index(drop=True);te=d.iloc[ei].reset_index(drop=True);tr=tr[~tr.user_id.isin(te.user_id)].reset_index(drop=True);assert not set(tr.user_id)&set(te.user_id)
    z=np.empty(len(tr));f=tr.user_id.to_numpy(dtype=int)%5
    for i in range(5):z[f==i]=priors(tr[f!=i],tr[f==i])
    a=arrays(tr,z);b=arrays(te,priors(tr,te));idx=np.arange(11);X,_=feature_pass(*a,np.zeros(len(tr)),idx,np.zeros(11),0.,False);TX,_=feature_pass(*b,np.zeros(len(te)),idx,np.zeros(11),0.,False)
    draws=[np.random.default_rng(s).random(len(te)) for s in SEEDS];out={}
    def record(name,p,ys):out[name]={'loss':float(log_loss(b[3],p)),'generated':summarize(te,ys),'selection':selection_audit(te,ys[0])}
    for name,cols in [('full',np.arange(9)),('drop_global_accuracy',np.array([0,1,2,3,4,6,7,8])),('bounded',np.arange(9))]:
        if name=='bounded':w=bound_fit(X[:,cols],a[3]);i,c=w[0],w[1:]
        else:m=LogisticRegression(max_iter=300).fit(X[:,cols],a[3]);i,c=m.intercept_[0],m.coef_[0]
        p=expit(i+TX[:,cols]@c);record(name,p,[feature_pass(*b,r,cols,c,i,True)[1] for r in draws]);print(key,name,flush=True)
    base=fit_bkt(a,'item_bkt');con=constrained(a)
    for name,t in [('pooled',base),('constrained',con)]:
        p,_=bkt_pass(*b,np.zeros(len(te)),t,False);record(name,p,[bkt_pass(*b,r,t,True)[1] for r in draws]);print(key,name,flush=True)
    th,fall=fit_skill(tr,a,con);p,_=skill_pass(te,b,con,th,np.zeros(len(te)),False);record('skill_shrink',p,[skill_pass(te,b,con,th,r,True)[1] for r in draws]);print(key,'skill_shrink',len(th),flush=True)
    return {'actual':metrics(te,b[3]),'selection':selection_audit(te,b[3]),'models':out,'fit_skills':len(th),'fallback_train_skills':fall,'train_rows':len(tr),'test_rows':len(te)}

def main():
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('out');a=p.parse_args();d=clean(a.csv)
    r={'data_sha256':hashlib.sha256(Path(a.csv).read_bytes()).hexdigest(),'clean_rows':len(d),'seeds':SEEDS,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'scipy':scipy.__version__,'numba':numba.__version__},'synthetic':[synthetic(s) for s in SEEDS],'splits':{k:evaluate(d,k,s) for k,s in [('user_id',42),('school_id',71)]}}
    Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False));print('DONE',flush=True)
if __name__=='__main__':main()
