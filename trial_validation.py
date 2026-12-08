"""Outcome-blind prediction freeze and aggregate randomized-trial scoring.
No raw student records; hash is integrity evidence, not proof of blinding.
"""
import argparse, hashlib, json, math
from pathlib import Path

KEYS=('trial_id','control','treatment','endpoint','unit')

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def key(row):
    k=tuple(row[x] for x in KEYS)
    if any(not isinstance(x,str) or not x.strip() for x in k) or k[1]==k[2]:raise ValueError('invalid trial identity')
    return k

def finite(x):
    if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('nonfinite or nonnumeric value')
    return x

def unique(rows):
    out={}
    for row in rows:
        k=key(row)
        if k in out:raise ValueError('duplicate trial contrast')
        out[k]=row
    return out

def freeze(designs,predictions):
    allowed=set(KEYS)|{'intervention','population','practical_margin'}
    d=unique(designs);p=unique(predictions)
    if not d or set(d)!=set(p):raise ValueError('all prespecified contrasts must be accounted for')
    result=[]
    for k in sorted(d):
        x=d[k];y=p[k]
        if set(x)!=allowed:raise ValueError('unexpected design fields; outcomes not permitted')
        if not all(isinstance(x[f],str) and x[f].strip() for f in ('intervention','population')):raise ValueError('missing design context')
        margin=finite(x['practical_margin'])
        if margin<0:raise ValueError('negative margin')
        status=y.get('status')
        if status=='unsupported':
            if set(y)!=set(KEYS)|{'status','reason'} or not isinstance(y['reason'],str) or not y['reason'].strip():raise ValueError('unsupported prediction must explain why')
        elif status=='predicted':
            if not set(KEYS)|{'status','effect'}<=set(y) or set(y)-(set(KEYS)|{'status','effect','simulation_interval'}):raise ValueError('invalid prediction fields')
            e=finite(y['effect'])
            if 'simulation_interval' in y:
                lo,hi=map(finite,y['simulation_interval'])
                if not lo<=e<=hi:raise ValueError('invalid simulation interval')
        else:raise ValueError('unknown applicability')
        result.append(dict(design=x,prediction=y))
    payload={'schema':'iel-trial-freeze-v1','contrasts':result}
    return {'payload':payload,'sha256':hashlib.sha256(canonical(payload)).hexdigest()}

def score(frozen,actual):
    p=frozen['payload']
    if p['schema']!='iel-trial-freeze-v1' or hashlib.sha256(canonical(p)).hexdigest()!=frozen['sha256']:raise ValueError('prediction integrity failed')
    if freeze([r['design'] for r in p['contrasts']],[r['prediction'] for r in p['contrasts']])!=frozen:raise ValueError('invalid frozen structure')
    a=unique(actual);expected={key(r['design']) for r in p['contrasts']}
    if set(a)-expected:raise ValueError('unregistered actual contrast')
    for x in a.values():
        if set(x)!=set(KEYS)|{'n_control','n_treatment','mean_control','mean_treatment','var_control','var_treatment'}:raise ValueError('unexpected outcome fields')
        for f in ('n_control','n_treatment'):
            if type(x[f]) is not int or x[f]<2:raise ValueError('need two or more per arm')
        for f in ('var_control','var_treatment'):
            if finite(x[f])<0:raise ValueError('negative variance')
        finite(x['mean_control']);finite(x['mean_treatment'])
    groups={};details=[]
    for r in p['contrasts']:
        d,y=r['design'],r['prediction'];k=key(d);base={x:d[x] for x in KEYS}
        if y['status']=='unsupported':details.append(dict(base,status='unsupported',reason=y['reason']));continue
        if k not in a:details.append(dict(base,status='missing_outcome'));continue
        x=a[k];actual_effect=x['mean_treatment']-x['mean_control'];pred=y['effect'];margin=d['practical_margin'];se=math.sqrt(x['var_control']/x['n_control']+x['var_treatment']/x['n_treatment'])
        # Simple individual-randomization approximation only; clustered designs need custodian-supplied adjusted contrasts in a future schema.
        def direction(e):return 1 if e>margin else -1 if e<-margin else 0
        z=dict(base,status='scored',actual_effect=actual_effect,predicted_effect=pred,absolute_error=abs(actual_effect-pred),zero_baseline_error=abs(actual_effect),direction_agreement=direction(pred)==direction(actual_effect),actual_naive_se=se)
        if 'simulation_interval' in y:
            lo,hi=y['simulation_interval'];z['actual_in_simulation_interval']=lo<=actual_effect<=hi
        groups.setdefault((d['endpoint'],d['unit']),[]).append(z);details.append(z)
    summary=[]
    for (endpoint,unit),zs in sorted(groups.items()):
        n=len(zs);ci=[z['actual_in_simulation_interval'] for z in zs if 'actual_in_simulation_interval' in z]
        summary.append(dict(endpoint=endpoint,unit=unit,n=n,mae=sum(z['absolute_error'] for z in zs)/n,zero_baseline_mae=sum(z['zero_baseline_error'] for z in zs)/n,direction_agreement=sum(z['direction_agreement'] for z in zs)/n,simulation_interval_coverage=sum(ci)/len(ci) if ci else None,interval_count=len(ci)))
    return dict(freeze_sha256=frozen['sha256'],registered=len(expected),scored=sum(z['status']=='scored' for z in details),unsupported=sum(z['status']=='unsupported' for z in details),missing=sum(z['status']=='missing_outcome' for z in details),groups=summary,details=details)

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('freeze');f.add_argument('designs');f.add_argument('predictions');f.add_argument('output')
    s=sub.add_parser('score');s.add_argument('frozen');s.add_argument('actual');s.add_argument('output')
    a=p.parse_args();load=lambda f:json.loads(Path(f).read_text());out=freeze(load(a.designs),load(a.predictions)) if a.cmd=='freeze' else score(load(a.frozen),load(a.actual))
    with Path(a.output).open('x') as h:json.dump(out,h,indent=2,allow_nan=False);h.write('\n')
if __name__=='__main__':main()
