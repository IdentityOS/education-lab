"""Statistical trait and state separation; not a neural model."""
from dataclasses import dataclass,field
from collections import defaultdict
import json,math,random
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
@dataclass
class CognitiveLearner:
    seed:int
    trait:float=0.
    state:float=0.
    previous:int=2
    skills:dict=field(default_factory=dict)
    n:int=0
    def __post_init__(self):self.rng=random.Random(self.seed)
    def features(self,skill,p):
        n,last=self.skills.get(skill,(0,2));q=min(.98,max(.02,p))
        return [1.,math.log(q/(1-q)),math.log1p(min(n,50)),float(last==1),float(last==0),self.state]
    def observe(self,skill,p,event):
        y=event[0];n,_=self.skills.get(skill,(0,2));self.skills[skill]=(n+1,y);self.state=.75*self.state+.25*(y-p);self.previous=y;self.n+=1
    def checkpoint(self):
        return json.dumps(dict(seed=self.seed,trait=self.trait,state=self.state,previous=self.previous,skills=self.skills,n=self.n,rng=self.rng.getstate()),sort_keys=True)
    @classmethod
    def restore(cls,payload):
        d=json.loads(payload);r=d.pop('rng');d['skills']={int(k):tuple(v) for k,v in d['skills'].items()};a=cls(**d);a.rng.setstate((r[0],tuple(r[1]),r[2]));return a
class CognitiveEngine:
    def __init__(self,sd=1.,minimum=30):self.sd=sd;self.minimum=minimum
    def fit(self,rows):
        total=defaultdict(lambda:[0,0]);fold=defaultdict(lambda:[0,0]);sk=defaultdict(lambda:[0,0]);sf=defaultdict(lambda:[0,0]);ft=defaultdict(lambda:[0,0]);ys=0
        for uid,skill,item,y,*_ in rows:
            f=uid%5;ys+=y
            for a in (total[item],fold[f,item],sk[skill],sf[f,skill],ft[f]):a[0]+=y;a[1]+=1
        self.mean=ys/len(rows);self.items={k:(y+20*self.mean)/(n+20) for k,(y,n) in total.items()};self.skills={k:(y+20*self.mean)/(n+20) for k,(y,n) in sk.items()}
        uids={u:i for i,u in enumerate(sorted({r[0] for r in rows}))};X=[];Y=[];U=[];self.pools=defaultdict(list);prev=None
        for uid,skill,item,y,ms,h,a in rows:
            if uid!=prev:s=CognitiveLearner(uid);prev=uid
            f=uid%5;mu=(ys-ft[f][0])/(len(rows)-ft[f][1]);iy,inn=total[item];fy,fn=fold[f,item];sy,sn=sk[skill];gy,gn=sf[f,skill]
            p=(iy-fy+20*mu)/(inn-fn+20) if inn>fn else (sy-gy+20*mu)/(sn-gn+20)
            X.append(s.features(skill,p));Y.append(y);U.append(uids[uid]);event=(y,ms,h,a)
            for k in self.keys(skill,p,s.previous,y):self.pools[k].append(event)
            s.observe(skill,p,event)
        X=np.asarray(X);Y=np.asarray(Y);U=np.asarray(U);dim=X.shape[1];n=len(uids)
        def objective(v):
            b=v[:dim];z=v[dim:];eta=X@b+z[U];r=expit(eta)-Y;loss=np.logaddexp(0,eta).sum()-Y@eta+.5*(z@z)/self.sd**2+.5*(b[1:]@b[1:]);g=X.T@r;g[1:]+=b[1:]
            return loss,np.r_[g,np.bincount(U,weights=r,minlength=n)+z/self.sd**2]
        opt=minimize(objective,np.zeros(dim+n),jac=True,method='L-BFGS-B',options={'maxiter':400,'ftol':1e-8});self.coef=opt.x[:dim];self.fit_info=dict(converged=bool(opt.success),iterations=int(opt.nit),coefficients=self.coef.tolist(),prior_sd=self.sd,message=str(opt.message));return self
    @staticmethod
    def keys(skill,p,prev,y):
        b=min(9,int(10*p));return [(skill,b,prev,y),(b,prev,y),(b,y),(prev,y),(y,)]
    def difficulty(self,skill,item):return self.items.get(item,self.skills.get(skill,self.mean))
    def new_learner(self,seed,trait=True):
        a=CognitiveLearner(seed);z=a.rng.gauss(0,self.sd);a.trait=z if trait else 0.;return a
    def probability(self,s,skill,item,dynamic=True):
        x=s.features(skill,self.difficulty(skill,item))
        if not dynamic:x[2:]=[0.]*4
        return float(expit(sum(b*v for b,v in zip(self.coef,x))+s.trait))
    def step(self,s,skill,item,dynamic=True):
        p=self.difficulty(skill,item);y=int(s.rng.random()<self.probability(s,skill,item,dynamic));prev=s.previous if dynamic else 2
        for k in self.keys(skill,p,prev,y):
            pool=self.pools.get(k,())
            if len(pool)>=self.minimum or (k==(y,) and pool):event=s.rng.choice(pool);break
        else:raise RuntimeError('No supported training outcome')
        s.observe(skill,p,event);return event
def generate_cognitive(engine,inputs,seed,trait=True,dynamic=True):
    out=[];old=None
    for uid,skill,item in inputs:
        if uid!=old:s=engine.new_learner(seed+uid*100003,trait);old=uid
        out.append((uid,skill,item,*engine.step(s,skill,item,dynamic)))
    return out
