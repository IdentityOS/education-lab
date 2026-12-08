"""Regularized difficulty-adjusted history, not measured cognitive traits."""
from collections import defaultdict
from dataclasses import dataclass
import json
from learner_engine import Engine, Learner

@dataclass
class CalibratedLearner(Learner):
    expected: float = 0.
    def rate(self, mean, prior, mode):
        if mode == 'raw': return (self.successes+prior*mean)/(self.n+prior)
        return max(0.,min(1.,mean+(self.successes-self.expected)/(self.n+prior)))
    def calibrated_keys(self, skill, difficulty, mean, prior, mode):
        n,_,last=self.skills.get(skill,(0,0,2));rate=min(4,int(5*self.rate(mean,prior,mode)))
        exposure=0 if n==0 else 1 if n<4 else 2
        return [(skill,difficulty,last,rate,exposure,self.previous_hint),(skill,difficulty,last,rate),(difficulty,last,rate,exposure,self.previous_hint),(difficulty,last,rate),(difficulty,last),(difficulty,),()]
    def observe_calibrated(self,skill,event,p):
        self.observe(skill,event);self.expected+=p
    def checkpoint(self):
        d=json.loads(super().checkpoint());d['expected']=self.expected;return json.dumps(d,sort_keys=True)

class CalibratedEngine(Engine):
    def __init__(self,mode='adjusted',prior=10,minimum=40):
        super().__init__(minimum)
        if mode not in ('raw','adjusted') or prior<=0:raise ValueError('invalid calibration')
        self.mode,self.prior=mode,prior
    def fit(self,rows):
        self.buckets.clear();total,fold,skills,sfold,ft=[defaultdict(lambda:[0,0]) for _ in range(5)];ys=0
        for uid,skill,item,y,*_ in rows:
            f=uid%5;ys+=y
            for z in (total[item],fold[f,item],skills[skill],sfold[f,skill],ft[f]):z[0]+=y;z[1]+=1
        self.mean=ys/len(rows);self.item={k:(y+20*self.mean)/(n+20) for k,(y,n) in total.items()};self.skill={k:(y+20*self.mean)/(n+20) for k,(y,n) in skills.items()}
        previous=None
        for uid,skill,item,y,ms,h,a in rows:
            if uid!=previous:s=CalibratedLearner(uid);previous=uid
            f=uid%5;mu=(ys-ft[f][0])/(len(rows)-ft[f][1]);iy,inn=total[item];fy,fn=fold[f,item];sy,sn=skills[skill];gy,gn=sfold[f,skill]
            p=(iy-fy+20*mu)/(inn-fn+20) if inn>fn else (sy-gy+20*mu)/(sn-gn+20);event=(y,ms,h,a)
            for k in s.calibrated_keys(skill,self.bin(p),mu,self.prior,self.mode):self.buckets[k].append(event)
            s.observe_calibrated(skill,event,p)
        return self
    def step(self,learner,skill,item,baseline=False):
        p=self.item.get(item,self.skill.get(skill,self.mean));keys=learner.calibrated_keys(skill,self.bin(p),self.mean,self.prior,self.mode)
        for k in keys[-2:] if baseline else keys:
            pool=self.buckets.get(k,())
            if len(pool)>=self.minimum or (k==() and pool):
                event=learner.rng.choice(pool);learner.observe_calibrated(skill,event,p);return event
        raise RuntimeError('No training events')

def generate_calibrated(engine,inputs,seed):
    out=[];previous=None
    for uid,skill,item in inputs:
        if uid!=previous:s=CalibratedLearner(seed+uid*100003);previous=uid
        out.append((uid,skill,item,*engine.step(s,skill,item)))
    return out
