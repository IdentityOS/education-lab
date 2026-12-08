"""Empirical stochastic learner model. Not a cognitive or causal model of children."""
from collections import defaultdict
from dataclasses import dataclass, field
import math, random, json

# Joint event: correctness, milliseconds, hint count, attempt count.
@dataclass
class Learner:
    seed: int
    n: int = 0
    successes: int = 0
    previous_hint: int = 0
    skills: dict = field(default_factory=dict)
    def __post_init__(self): self.rng = random.Random(self.seed)
    def keys(self, skill, difficulty):
        n, c, last = self.skills.get(skill, (0, 0, 2))
        rate = min(4, int(5*(self.successes+1)/(self.n+2)))
        exposure = 0 if n == 0 else 1 if n < 4 else 2
        return [(skill,difficulty,last,rate,exposure,self.previous_hint),
                (skill,difficulty,last,rate), (difficulty,last,rate,exposure,self.previous_hint),
                (difficulty,last,rate), (difficulty,last), (difficulty,), ()]
    def observe(self, skill, event):
        ok, _, hints, _ = event
        n,c,_ = self.skills.get(skill,(0,0,2))
        self.skills[skill] = (n+1,c+ok,ok)
        self.n += 1; self.successes += ok; self.previous_hint = int(hints>0)
    def checkpoint(self):
        return json.dumps(dict(seed=self.seed,n=self.n,successes=self.successes,previous_hint=self.previous_hint,skills=self.skills,rng=self.rng.getstate()))
    @classmethod
    def restore(cls, payload):
        d=json.loads(payload); r=d.pop('rng'); d['skills']={int(k):tuple(v) for k,v in d['skills'].items()}; s=cls(**d);s.rng.setstate((r[0],tuple(r[1]),r[2]));return s

class Engine:
    def __init__(self, minimum=40):
        self.minimum=minimum;self.buckets=defaultdict(list);self.item={};self.skill={};self.mean=.5
    def fit(self, rows):
        # Cross-fit item difficulty by learner fold, ensuring training events do not set their own difficulty.
        totals=defaultdict(lambda:[0,0]); fold=defaultdict(lambda:[0,0]); skills=defaultdict(lambda:[0,0]); sfold=defaultdict(lambda:[0,0]); ys=ns=0; ft=defaultdict(lambda:[0,0])
        for uid,skill,item,ok,ms,h,a in rows:
            f=uid%5;ys+=ok;ns+=1;ft[f][0]+=ok;ft[f][1]+=1
            for z in (totals[item],fold[f,item],skills[skill],sfold[f,skill]):z[0]+=ok;z[1]+=1
        self.mean=ys/ns;self.item={k:(s+20*self.mean)/(n+20) for k,(s,n) in totals.items()};self.skill={k:(s+20*self.mean)/(n+20) for k,(s,n) in skills.items()}
        prev=None
        for uid,skill,item,ok,ms,h,a in rows:
            if uid!=prev: s=Learner(uid);prev=uid
            f=uid%5; mu=(ys-ft[f][0])/(ns-ft[f][1]); y,n=totals[item]; fy,fn=fold[f,item]; sy,sn=skills[skill];fsy,fsn=sfold[f,skill]
            p=(y-fy+20*mu)/(n-fn+20) if n>fn else (sy-fsy+20*mu)/(sn-fsn+20)
            event=(ok,ms,h,a)
            for key in s.keys(skill,self.bin(p)):self.buckets[key].append(event)
            s.observe(skill,event)
        return self
    @staticmethod
    def bin(p):return min(9,int(10*p))
    def difficulty(self, skill, item):return self.bin(self.item.get(item,self.skill.get(skill,self.mean)))
    def step(self, learner, skill, item, baseline=False):
        keys=learner.keys(skill,self.difficulty(skill,item)); keys=keys[-2:] if baseline else keys
        for key in keys:
            pool=self.buckets.get(key,())
            if len(pool)>=self.minimum or (key==() and pool):
                event=learner.rng.choice(pool);learner.observe(skill,event);return event
        raise RuntimeError('No training events')

class Classroom:
    """Teacher supplies an item; learner generates and records its response."""
    def __init__(self, engine, curriculum, seed):
        self.engine=engine;self.curriculum=curriculum;self.learner=Learner(seed)
    def run(self, slots, policy='fixed'):
        items=sorted(self.curriculum); recent={};events=[]
        for t in range(slots):
            if policy=='fixed' or not recent: skill=items[t%len(items)]
            elif policy=='reactive':skill=events[-1][0] if not events[-1][2][0] else items[t%len(items)]
            elif policy=='persistent':skill=min(items,key=lambda k:(recent.get(k,[0,0])[0]+1)/(recent.get(k,[0,0])[1]+2)+.02*recent.get(k,[0,0])[1])
            else:raise ValueError(policy)
            item=self.curriculum[skill][t%len(self.curriculum[skill])];event=self.engine.step(self.learner,skill,item);v=recent.setdefault(skill,[0,0]);v[0]+=event[0];v[1]+=1;events.append((skill,item,event))
        return events
