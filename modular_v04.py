"""Exploratory cognitive proxies, not a model of a child's brain."""
from dataclasses import dataclass, field, asdict
from collections import defaultdict
import math, random, json
from sklearn.linear_model import LogisticRegression

@dataclass
class Memory:
    skills: dict = field(default_factory=dict)
    def features(self,k,t):
        n,y,last,prev=self.skills.get(k,(0,0,2,t))
        return (math.log1p(n),(y+1)/(n+2),float(last==1),float(last==0),math.log1p(t-prev))
    def observe(self,k,y,t):
        n,c,_,_=self.skills.get(k,(0,0,2,t));self.skills[k]=(n+1,c+y,y,t)

@dataclass
class State:
    seed:int
    tick:int=0
    residual:float=0.
    recent:float=0.
    hint:int=0
    memory:Memory=field(default_factory=Memory)
    def __post_init__(self):self.rng=random.Random(self.seed)
    def features(self,k,p):return [math.log(p/(1-p)),self.residual/(10+self.tick),self.recent,self.hint,math.log1p(self.tick),*self.memory.features(k,self.tick)]
    def observe(self,k,p,e):
        y,_,h,_=e;self.residual+=y-p;self.recent=.75*self.recent+.25*(y-p);self.hint=int(h>0);self.memory.observe(k,y,self.tick);self.tick+=1
    def checkpoint(self):return json.dumps(dict(state=asdict(self),rng=self.rng.getstate()),sort_keys=True)
    @classmethod
    def restore(cls,s):
        d=json.loads(s);a=d['state'];a['memory']=Memory({int(k):tuple(v) for k,v in a['memory']['skills'].items()});o=cls(**a);r=d['rng'];o.rng.setstate((r[0],tuple(r[1]),r[2]));return o

class Modular:
    def fit(self,rows):
        total,fold,skill,sfold,ft=[defaultdict(lambda:[0,0]) for _ in range(5)];ys=0
        for u,k,i,y,*_ in rows:
            ys+=y;f=u%5
            for v in (total[i],fold[f,i],skill[k],sfold[f,k],ft[f]):v[0]+=y;v[1]+=1
        self.mean=ys/len(rows);self.items={i:(y+20*self.mean)/(n+20) for i,(y,n) in total.items()};self.skills={k:(y+20*self.mean)/(n+20) for k,(y,n) in skill.items()};self.pools=defaultdict(list);X=[];Y=[];old=None
        for u,k,i,y,ms,h,a in rows:
            if u!=old:s=State(u);old=u
            f=u%5;mu=(ys-ft[f][0])/(len(rows)-ft[f][1]);iy,n=total[i];fy,fn=fold[f,i];sy,sn=skill[k];gy,gn=sfold[f,k]
            p=(iy-fy+20*mu)/(n-fn+20) if n>fn else (sy-gy+20*mu)/(sn-gn+20);p=max(.001,min(.999,p));X.append(s.features(k,p));Y.append(y)
            for key in ((k,int(p*10),y),(int(p*10),y),(y,)):self.pools[key].append((y,ms,h,a))
            s.observe(k,p,(y,ms,h,a))
        self.model=LogisticRegression(max_iter=300).fit(X,Y);self.coef=self.model.coef_[0].tolist();self.intercept=float(self.model.intercept_[0]);return self
    def difficulty(self,k,i):return max(.001,min(.999,self.items.get(i,self.skills.get(k,self.mean))))
    def probability(self,s,k,i):
        p=self.difficulty(k,i);z=self.intercept+sum(a*b for a,b in zip(self.coef,s.features(k,p)));return 1/(1+math.exp(-max(-30,min(30,z))))
    def step(self,s,k,i):
        p=self.difficulty(k,i);y=int(s.rng.random()<self.probability(s,k,i))
        for key in ((k,int(p*10),y),(int(p*10),y),(y,)):
            pool=self.pools.get(key,())
            if len(pool)>=30 or (len(key)==1 and pool):
                e=s.rng.choice(pool);s.observe(k,p,e);return e
        raise ValueError('missing class')

@dataclass
class Sandbox:
    """Hypothetical mechanisms; not human calibrated."""
    attention:float=1.
    motivation:float=.6
    affect:float=0.
    capacity:int=3
    def experience(self,success,effort):
        if not 0<=effort<=1 or success not in (0,1):raise ValueError('invalid experience')
        self.attention=max(0.,self.attention-.12*effort);self.affect=.75*self.affect+.25*(2*success-1);self.motivation=max(0.,min(1.,self.motivation+.04*(2*success-1)))
    def rest(self):self.attention=min(1.,self.attention+.35);self.affect*=.5
    def recall(self,age,practices):
        if age<0 or practices<1:raise ValueError('invalid memory')
        return 1/(1+age/(10*practices))
    def solve(self,terms):return None if len(terms)>self.capacity else sum(terms)
