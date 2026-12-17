from pathlib import Path
import sys,json,hashlib,tempfile
import numpy as np
import pandas as pd
from research.sb07.lab import experiment
from research.sb06.run import panels

here=Path(__file__).parent
cfg=json.loads((here/'config.json').read_text())
ref={}
for f in ['results','extension']:
    ref.update(json.loads((here.parent/'sb06'/(f+'.json')).read_text()))
panels['zaxup']=(1,4)

def run(k,path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==ref[k]['sha256']
    lo,hi=panels[k]
    x=pd.read_csv(path)
    if 'Task' not in x:
        x['Task']='all'
    if 'Accuracy' not in x:
        x['Accuracy']=(x.Stimulus==x.Response).where(x.Stimulus.notna()&x.Response.notna())
    x=x[x.Confidence.between(lo,hi)&x.Accuracy.isin([0,1])].copy()
    x['participant']=x.Subj_idx
    x['task']=x.Task
    x['correct']=x.Accuracy
    x['confidence_bin']=np.minimum(3,((x.Confidence-lo)*4/(hi-lo)).astype(int))
    x['high']=(x.confidence_bin>=2).astype(int)
    n=x.groupby(['participant','task']).size().unstack(fill_value=0)
    x=x[x.participant.isin(n.index[n.min(axis=1)>=40])]
    out={}
    with tempfile.TemporaryDirectory() as d:
        for key,c in [('reported',cfg),('prior',dict(cfg,features=[])),('high',dict(cfg,target='high',features=[]))]:
            r=experiment(x,c,d,key)
            out[key]={a:b for a,b in r.items() if a not in ['original','selected']}
    return out

if __name__=='__main__':
    result={}
    for k in ['s23de','ya3k8','zaxup','5hcuz','48qns','qvp6y']:
        result[k]=run(k,Path(sys.argv[1])/k)
        print(k,result[k]['reported']['change'],file=sys.stderr)
    print(json.dumps(result,indent=2))
