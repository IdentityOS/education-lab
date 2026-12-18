import math,json
import numpy as np
from dataclasses import dataclass,field
CLIP=1e-6
LAPSES=(.05,.15,.3,.5)
CS=(.5,1.,2.,4.)
GRID=[("chance",0.,0.),("base",0.,0.),("choice_base",0.,0.),("exact",0.,0.)]+[(m,c,l) for m in ("exemplar","prototype") for c in CS for l in LAPSES]+[("rule",0.,l) for l in LAPSES]
BITS=np.array([[(i>>2)&1,(i>>1)&1,i&1] for i in range(8)],dtype=float)
DIST=np.abs(BITS[:,None,:]-BITS[None,:,:]).sum(2)
RULES=np.array([[(j>>i)&1 for i in range(8)] for j in range(256)],dtype=float)
def clip(x):return min(1-CLIP,max(CLIP,float(x)))
def loss(p,y):return -math.log(p if y else 1-p)
def idx(v):
    if len(v)!=3 or any(x not in (0,1) for x in v):raise ValueError("invalid binary stimulus")
    return int(v[0])*4+int(v[1])*2+int(v[2])
@dataclass
class Learner:
    counts:list=field(default_factory=lambda:[[0,0] for _ in range(8)])
    choices:list=field(default_factory=lambda:[0,0])
    weights:list=field(default_factory=lambda:[.25]*4)
    def probabilities(self,i,configs):
        counts=np.array(self.counts,dtype=float)
        total=counts.sum(0)
        ret={}
        for m,c,l in configs:
            if m=="chance":p=.5
            elif m=="base":p=(total[1]+1)/(sum(total)+2)
            elif m=="choice_base":p=(self.choices[1]+1)/(sum(self.choices)+2)
            elif m=="exact":p=(counts[i,1]+1)/(sum(counts[i])+2)
            elif m=="exemplar":
                mass=np.exp(-c*DIST[i])@counts+.5;p=mass[1]/sum(mass)
            elif m=="prototype":
                if min(total)==0:p=.5
                else:
                    means=(counts.T@BITS)/total[:,None]
                    mass=np.exp(-c*np.abs(means-BITS[i]).sum(1));p=mass[1]/sum(mass)
            elif m=="rule":
                wrong=RULES@counts[:,0]+(1-RULES)@counts[:,1]
                logw=wrong*math.log(.05/.95);w=np.exp(logw-max(logw));p=(w@RULES[:,i])/sum(w)
            else:raise ValueError(m)
            ret[(m,c,l)]=clip((1-l)*p+l*.5)
        return ret
    def predict(self,i,configs):
        ps=self.probabilities(i,configs);components=[ps[k] for k in configs]
        return components,clip(sum(components)/4),clip(sum(w*p for w,p in zip(self.weights,components)))
    def update(self,i,y,correct,components=None):
        if components is not None:
            w=[a*((p if y else 1-p)**.25) for a,p in zip(self.weights,components)];z=sum(w)
            self.weights=[.98*a/z+.005 for a in w]
        self.choices[y]+=1
        self.counts[i][correct]+=1
    def snapshot(self):return {"counts":self.counts,"choices":self.choices,"weights":self.weights}
    @classmethod
    def restore(cls,state):return cls(**json.loads(json.dumps(state)))
