"""Read the two public aggregate archives. Emit summaries only."""
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile
import numpy as np
import pandas as pd
import pyreadr
from workbench.population import Population

archive,rda=map(Path,sys.argv[1:])
assert hashlib.sha256(rda.read_bytes()).hexdigest()=='5172c2d0911c924682d39c97301b56c173582311ef165995d6d6c422abc6dccf'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='21bf1ccfa9f7cafe6adec700f1cffe0fcdb5e106dfe6c876af1277f36c899d15'
m=pyreadr.read_r(str(rda))['dat.mccurdy2020']
pairs=[]
for _,z in m.groupby('pairing'):
    read=z[z.condition=='read']
    gen=z[z.condition=='generate']
    if len(read)!=1 or not len(gen) or not z.yi.between(0,1).all() or z.article.nunique()!=1:
        continue
    typ='mixed' if z.memory_type.nunique()!=1 else ('item' if z.memory_type.iloc[0]=='item' else 'context')
    pairs.append((z.article.iloc[0],typ,100*(gen.yi.mean()-read.yi.iloc[0])))
p=pd.DataFrame(pairs,columns=['article','kind','pp'])
g=dict(rows=len(m),articles=m.article.nunique(),groups=m.pairing.nunique(),eligible=len(p))
def stats(z):
    a=z.groupby('article').pp.mean().values
    return dict(n_pairs=len(z),articles=len(a),positive=int(sum(a>0)),mean_pp=a.mean(),zero_mae=np.abs(a).mean())
g['all']=stats(p)
g['by_type']={k:stats(v) for k,v in p.groupby('kind')}
a=p.groupby('article').pp.mean().values
n=len(a)
g['loao_mae']=np.mean(abs(a-(a.sum()-a)/(n-1)))
weights=np.random.default_rng(412).multinomial(n,np.ones(n)/n,5000)
assert weights.max()<n
means=((weights*a).sum(axis=1)[:,None]-weights*a)/(n-weights)
change=((abs(a-means)-abs(a))*weights).sum(axis=1)/n
g['mae_change_interval']=np.quantile(change,[.025,.975]).tolist()
g['mean_pp_interval']=np.quantile((weights*a).sum(axis=1)/n,[.025,.975]).tolist()

d=pd.read_csv(zipfile.ZipFile(archive).open('data_and_analyses/Processed data/es.csv'),encoding='latin1')
s=dict(rows=len(d),studies=d.study_id.nunique(),counts=d.SRP_type.value_counts().to_dict())
isi=d[d.SRP_type=='ISI'].copy()
assert ((isi.i_pt_mean-isi.c_pt_mean)*isi.yi>=0).all()
z=isi[(isi.num_expo>0)&(isi.i_ns>=2)&(isi.i_ns%1==0)&(isi.c_ns==1)&
      (isi.num_expo%isi.i_ns==0)&(isi.mean_ISI>=0)&(isi.i_ri_min>=0)&(isi.c_ri>=0)].copy()
s.update(eligible=len(z),study_count=z.study_id.nunique())
def tick(x,scale):
    return math.floor(x/1440*scale+.5)
def design(r,scale,shared):
    count=int(r.num_expo)
    sessions=int(r.i_ns)
    gap=tick(r.mean_ISI,scale)
    return ((sessions,count//sessions,gap,tick(r.i_ri_min,scale),'massed' if shared else 'spaced'),
            (1,count,0,tick(r.c_ri,scale),'massed'))
scales={'day':1,'week':1/7,'halfday':2}
plans=sorted({arm for r in z.itertuples() for scale in scales.values()
              for shared in [True,False] for arm in design(r,scale,shared)})
values={a:[] for a in plans}
for first in range(321000,321128,8):
    pop=Population.initialize('math'+str(first),'S',seeds=list(range(first,first+8)))
    bases=pop.learner_ids()
    with pop.batch():
        for b in bases:
            for j,plan in enumerate(plans):
                sessions,count,gap,delay,mode=plan
                child=pop.fork(b,'v'+str(j))['learner_id']
                events=[]
                for k in range(sessions):
                    if k:
                        events.append(dict(type='advance',ticks=gap))
                    events.append(dict(type='practice',items=count,mode=mode))
                events.append(dict(type='advance',ticks=delay))
                pop.apply_many(child,events)
                values[plan].append(pop.expected_score(child,'target')*100)
def delta(r,scale,shared):
    left,right=design(r,scale,shared)
    return np.mean(np.subtract(values[left],values[right]))
z['truth']=np.sign(z.yi)
z['positive']=1
for label,scale in scales.items():
    for shared in (True,False):
        col=label+('_shared' if shared else '')
        z[col]=[delta(r,scale,shared) for r in z.itertuples()]
def describe(frame):
    v=dict(contrasts=len(frame),studies=frame.study_id.nunique(),first_author_labels=frame.l_author.nunique(),
           positive=int(sum(frame.truth>0)),zero=int(sum(frame.truth==0)),methods={})
    for col in ['positive','day','day_shared','week','week_shared','halfday','halfday_shared']:
        sign=np.sign(frame[col].where(frame[col].abs()>1e-9,0))
        ok=(sign*frame.truth>0)
        v['methods'][col]=dict(correct=int(ok.sum()),abstain=int(sum(sign==0)),
            equal_study=ok.groupby(frame.study_id).mean().mean(),predict_positive=int(sum(sign>0)))
    return v
new=z[~z.study_id.isin([22,27])]
s['primary']=describe(new)
s['aligned']=describe(new[new.i_ri_min==new.c_ri])
s['unaligned']=describe(new[new.i_ri_min!=new.c_ri])
s['including_pilots']=describe(z)
print(json.dumps(dict(generation=g,spacing=s),indent=2,allow_nan=False))
