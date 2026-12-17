"""Aggregate-only analysis, python -m research.sb06.run PRIVATE_DIR."""
import json, hashlib, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from research.sb03.sdk_check import verified_backend

panels={'s23de':(0,10),'5hcuz':(1,11),'4ybmt':(1,6),'ya3k8':(1,4),
        'qwa3u':(0,1),'48qns':(0,1),'wgrys':(0,1),'9a7mw':(0,1),
        'y4a9s':(1,2),'qvp6y':(1,5)}

def ci(x):
    x=np.asarray(x)
    h=1.96*x.std(ddof=1)/np.sqrt(len(x))
    return [x.mean()-h,x.mean(),x.mean()+h]

def restore(records):
    backend=verified_backend()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        db=backend(root_dir=tmp)
        handles=[]
        for i,r in enumerate(records):
            key='p'+str(i)
            sid=db.save_snapshot(key,r)
            db.save_snapshot(key,records[i-1])
            (d/key).write_text(json.dumps([dict(owner=key,data=r),dict(owner=key,data=records[i-1])]))
            handles.append(sid)
        db=backend(root_dir=tmp)
        native=[]
        labeled=[]
        for i,sid in enumerate(handles):
            key='p'+str(i)
            v=db.load(key,'snapshot:'+sid)
            j=json.loads((d/key).read_text())
            assert v['snapshot_id']==sid and db.load_latest(key)==j[1]['data']==records[i-1]
            assert v['identity_id']==j[0]['owner']==key and v['data']==j[0]['data']==records[i]
            native.append(v)
            labeled.append(j[0])
        # Inject a whole-record misroute after lookup. Owner checks are application code.
        for i in range(len(records)):
            assert native[i-1]['identity_id']!= 'p'+str(i) and labeled[i-1]['owner']!='p'+str(i)
            assert 'owner' not in records[i-1]
        return [r['data'] for r in native]

def evaluate(k,path):
    lo,hi=panels[k]
    x=pd.read_csv(path)
    if 'Task' not in x:
        x['Task']='all'
    if 'Accuracy' not in x:
        x['Accuracy']=(x.Stimulus==x.Response).where(x.Stimulus.notna()&x.Response.notna())
    x=x.rename(columns={'Subj_idx':'u','Task':'t','Accuracy':'y','Confidence':'c'})
    total=len(x)
    x=x.loc[x.c.between(lo,hi)&x.y.isin([0,1]),['u','t','y','c']].dropna().copy()
    x.y=x.y.astype(float)
    x['bin']=np.minimum(3,((x.c-lo)*4/(hi-lo)).astype(int))
    tasks=sorted(x.t.unique())
    n=x.groupby(['u','t']).size().unstack(fill_value=0)
    x=x[x.u.isin(n.index[n.min(axis=1)>=40])].copy()
    g=x.groupby(['u','t'])
    early=g.cumcount()<g.y.transform('size')//2
    a,b=x[early],x[~early].copy()
    idx=pd.MultiIndex.from_product([sorted(a.u.unique()),tasks,range(4)])
    counts=a.groupby(['u','t','bin']).y.agg(['sum','size']).reindex(idx,fill_value=0)
    raw=counts.to_numpy().reshape(-1,len(tasks),4,2)
    assert len(raw)>=30
    restored=restore([dict(bins=v) for v in raw.tolist()])
    r=np.array([v['bins'] for v in restored])
    assert np.array_equal(raw,r)
    hits,num=r.sum(axis=2).transpose(2,0,1)
    rates=hits/num
    base=rates.mean(axis=0)
    general=(rates.mean(axis=1,keepdims=True)+base-base.mean()).clip(0,1)
    task=(hits+20*general)/(num+20)
    conf=(r[:,:,:,0]+10*task[:,:,None])/(r[:,:,:,1]+10)
    u,t,c=pd.factorize(b.u,sort=True)[0],pd.factorize(b.t,sort=True)[0],b.bin.to_numpy()
    assert set(b.u)==set(a.u) and set(b.t)==set(tasks)
    # Exploratory strong control after frozen comparisons. Same confidence input.
    pooled=(r[:,:,:,0].sum(0)+base[:,None]*10)/(r[:,:,:,1].sum(0)+10)
    blend=(r[:,:,:,0]+50*pooled)/(r[:,:,:,1]+50)
    models={'blend':blend[u,t,c],'pooled':pooled[t,c],'population':base[t],'general':general[u,t],'task':task[u,t],
            'confidence':conf[u,t,c],'rotated':conf[u-1,t,c]}
    loss=pd.DataFrame({m:(b.y-p)**2 for m,p in models.items()})
    avg=loss.groupby(b.u).mean()
    h=b.groupby(['u','t'])
    b['rank']=h.c.rank()*b.y
    z=h.y.agg(['sum','size'])
    auc=((h['rank'].sum()-z['sum']*(z['sum']+1)/2)/
         (z['sum']*(z['size']-z['sum'])).replace(0,np.nan)).dropna()
    personal=auc.groupby(level=0).mean()
    bytask=loss.groupby([b.u,b.t]).mean().groupby(level=1).mean()
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_rows=total,
                participants=len(avg),fit=len(a),held=len(b),errors=int((1-b.y).sum()),
                brier=avg.mean().to_dict(),by_task=bytask.to_dict('index'),
                task_minus_general=ci(avg.task-avg.general),
                confidence_minus_task=ci(avg.confidence-avg.task),
                blend_minus_pooled=ci(avg.blend-avg.pooled),
                matched_minus_pooled=ci(avg.confidence-avg.pooled),
                matched_minus_rotated=ci(avg.confidence-avg.rotated),
                auc_people=len(personal),auc=ci(personal),auc_by_task=auc.groupby(level=1).mean().to_dict())

if __name__=='__main__':
    results={}
    for k in panels:
        print(k,file=sys.stderr)
        results[k]=evaluate(k,Path(sys.argv[1])/k)
    print(json.dumps(results,indent=2))
