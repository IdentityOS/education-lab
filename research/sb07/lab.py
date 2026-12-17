"""Local CPU adaptation for binary outcomes. Store only in a private directory."""
import argparse, hashlib, json, math
from pathlib import Path
from statistics import NormalDist
import numpy as np
import pandas as pd
from research.sb03.sdk_check import verified_backend
from workbench.native import PINNED_SDK_COMMIT

def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,allow_nan=False).encode()).hexdigest()

def check(c):
    if set(c)!={'person','group','features','target','baseline','options','alpha','margin','minimum','loss','prior'}:
        raise ValueError('Unexpected or missing configuration keys')
    fields=[c['person'],c['group'],c['target'],*c['features']]
    if not isinstance(c['features'],list) or any(not isinstance(x,str) or not x for x in fields) or len(set(fields))!=len(fields):
        raise ValueError('Use distinct fields. Target cannot be an input.')
    opts=c['options']
    if not isinstance(opts,list) or not opts or len(set(opts+[c['baseline']]))!=len(opts)+1:
        raise ValueError('Give distinct alternatives')
    for n in opts+[c['baseline']]:
        if n!='pool' and (type(n) not in (int,float) or not math.isfinite(n) or n<0):
            raise ValueError('Invalid pooling strength')
    if not (0<c['alpha']<.5 and 0<=c['margin']<1 and type(c['minimum']) is int and c['minimum']>=2
            and c['loss'] in ('brier','log') and 0<c['prior']<1e9):
        raise ValueError('Invalid policy')

def table(x,c,labels):
    keys=[c['person'],c['group'],*c['features']]
    if labels:
        keys.append(c['target'])
    if x.empty or x[keys].isna().any().any():
        raise ValueError('Missing inputs')
    a=pd.DataFrame({'u':x[c['person']].astype(str),'g':x[c['group']].astype(str)})
    a['f']=pd.Series(list(map(tuple,x[c['features']].astype(str).to_numpy())),index=x.index).map(json.dumps) if c['features'] else '[]'
    if labels:
        if not x[c['target']].isin([0,1]).all():
            raise ValueError('Target must be binary')
        a['y']=x[c['target']].astype(float)
    return a.reset_index(drop=True)

def fit(a,c):
    g=a.groupby('g').y.mean()
    z=a.groupby(['g','f']).y.agg(['sum','size']).reset_index()
    z['p']=(z['sum']+c['prior']*z.g.map(g))/(z['size']+c['prior'])
    u=a.groupby(['u','g','f']).y.agg(['sum','size']).reset_index()
    return dict(config=c,overall=float(a.y.mean()),groups=g.to_dict(),
                population=z[['g','f','p']].values.tolist(),personal=u.values.tolist(),rules={})

def inputs(model,a):
    z=a.merge(pd.DataFrame(model['population'],columns=['g','f','p']),how='left',on=['g','f'],validate='m:1')
    z=z.merge(pd.DataFrame(model['personal'],columns=['u','g','f','s','n']),how='left',on=['u','g','f'],validate='m:1')
    z.p=z.p.fillna(z.g.map(model['groups'])).fillna(model['overall'])
    return z.fillna({'s':0,'n':0})

def predict(z,w):
    if w=='pool':
        return z.p
    return ((z.s+w*z.p)/(z.n+w).replace(0,np.nan)).fillna(z.p)

def applied(z,m):
    p=predict(z,m['config']['baseline']).copy()
    for k,w in m['rules'].items():
        idx=z.g==k
        p.loc[idx]=predict(z.loc[idx],w)
    return p

def loss(y,p,c):
    if c['loss']=='brier':
        return (p-y)**2
    p=p.clip(1e-10,1-1e-10)
    return -y*np.log(p)-(1-y)*np.log1p(-p)

def select(m,v):
    c=m['config']
    z=inputs(m,v)
    guard=NormalDist().inv_cdf(1-c['alpha']/len(c['options']))
    trace={}
    for k,a in z.groupby('g'):
        scores=pd.DataFrame({str(w):loss(a.y,predict(a,w),c) for w in [c['baseline'],*c['options']]}).groupby(a.u).mean()
        if len(scores)<c['minimum']:
            trace[k]={'decision':'retain: insufficient sample'}
            continue
        w=min(c['options'],key=lambda w:scores[str(w)].mean())
        d=scores[str(w)]-scores[str(c['baseline'])]
        upper=float(d.mean()+guard*d.sem())
        if upper < -c['margin']:
            m['rules'][k]=w
        trace[k]=dict(best=w,upper=upper,chosen=m['rules'].get(k,c['baseline']),validation_people=len(d))
    return trace

def save(store,name,m):
    db=verified_backend()(root_dir=str(store))
    payload={'model':m,'sdk':PINNED_SDK_COMMIT,'code':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    sid=db.save_snapshot(name,dict(payload=payload,checksum=digest(payload)))
    return sid

def restore(store,name,sid):
    rec=verified_backend()(root_dir=str(store)).load(name,'snapshot:'+sid)
    if not rec or rec['identity_id']!=name or rec['snapshot_id']!=sid:
        raise ValueError('Snapshot identity or handle mismatch')
    obj=rec['data']
    if digest(obj['payload'])!=obj['checksum'] or obj['payload']['sdk']!=PINNED_SDK_COMMIT or obj['payload']['code']!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError('Snapshot integrity or version mismatch')
    return obj['payload']['model']

def experiment(x,c,store,name):
    check(c)
    a=table(x,c,True)
    g=a.groupby(['u','g'])
    i,n=g.cumcount(),g.y.transform('size')
    if n.min()<4:
        raise ValueError('At least four rows per person/group required')
    train=a[i<n//2]
    valid=a[(i>=n//2)&(i<3*n//4)]
    test=a[i>=3*n//4]
    m=fit(train,c)
    m['source']=digest(pd.util.hash_pandas_object(a[i<3*n//4]).values.tobytes().hex())
    original=save(store,name,m)
    trace=select(m,valid)
    m['parent']=original
    chosen=save(store,name,m)
    locked=restore(store,name,chosen)
    before=restore(store,name,original)
    if locked!=m or before['rules'] or before['personal']!=locked['personal']:
        raise ValueError('Roundtrip failed')
    z=inputs(locked,test)
    errors=pd.DataFrame({k:loss(z.y,p,c) for k,p in [('baseline',applied(z,before)),('selected',applied(z,locked)),('pool',z.p)]}).groupby(z.u).mean()
    d=errors.selected-errors.baseline
    h=1.96*d.sem()
    if len(d)<2:
        raise ValueError('Need multiple participants')
    return dict(people=len(d),fit=len(train),validation=len(valid),held=len(test),trace=trace,
                loss=errors.mean().to_dict(),change=[d.mean()-h,d.mean(),d.mean()+h],
                original=original,selected=chosen)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['run','predict'])
    for k in ('csv','store','name','version'):
        p.add_argument(k,help='JSON config path for run or snapshot ID for predict' if k=='version' else k)
    args=p.parse_args()
    if args.mode=='run':
        cfg=json.loads(Path(args.version).read_text())
        check(cfg)
        data=pd.read_csv(args.csv,dtype=str)
        data[cfg['target']]=pd.to_numeric(data[cfg['target']])
        print(json.dumps(experiment(data,cfg,args.store,args.name),indent=2))
    else:
        model=restore(args.store,args.name,args.version)
        z=inputs(model,table(pd.read_csv(args.csv,dtype=str),model['config'],False))
        print(applied(z,model).to_csv(index=False,header=['probability']),end='')
