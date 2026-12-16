"""Build a private Workbench options file and check out-of-study delay predictions."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
import pandas as pd
from actions import summarize,registry

src=Path(sys.argv[1])
assert hashlib.sha256(src.read_bytes()).hexdigest()=='21bf1ccfa9f7cafe6adec700f1cffe0fcdb5e106dfe6c876af1277f36c899d15'
d=pd.read_csv(ZipFile(src).open('data_and_analyses/Processed data/es.csv'),encoding='latin1')
r=d[d.SRP_type=='Retrieval']
rows=[]
for x in r[r.c_tp_tt=='Restudy'].itertuples():
    assert x.i_tp_tt=='Short-answer'
    ids=[]
    if x.i_ri_min==x.c_ri and x.i_ri_min in (5,10080):
        ids.append('R01' if x.i_ri_min==10080 else 'R02')
    if x.setting=='Classroom':
        ids.append('R04')
    for i in ids:
        spec=registry()[i]
        rows.append(dict(case=i,study=str(x.study_id),contrast=str(x.es_id),
                         measure='accuracy',context=spec['contexts'],
                         a=dict(action=spec['left'],mean=x.i_pt_mean),
                         b=dict(action=spec['right'],mean=x.c_pt_mean)))
with Path(sys.argv[2]).open('x') as f:
    json.dump(dict(source='Murray et al. OSF qtfcu. R04 classroom proxy. Overlapping contrasts.',development=rows),f)
s=r.dropna(subset=['RI_uni'])
loss=[]
for x in s.itertuples():
    train=s[s.study_id!=x.study_id]
    base=train.groupby('study_id').yi.mean().mean()
    timed=train[train.RI_uni==x.RI_uni].groupby('study_id').yi.mean().mean()
    if pd.isna(timed):
        timed=base
    loss.append(dict(study=x.study_id,constant=abs(base-x.yi),delay=abs(timed-x.yi),
                     constant_sign=int(base*x.yi>0),delay_sign=int(timed*x.yi>0)))
df=pd.DataFrame(loss)
out=dict(cases={i:v for i,v in summarize(rows).items() if v['by_context']},
         unique_contrasts=len({x['contrast'] for x in rows}),paired_rows=len(s),
         studies=df.study.nunique(),equal_study=df.groupby('study').mean().mean().to_dict(),
         per_row=df.drop(columns='study').mean().to_dict())
print(json.dumps(out,indent=2))
