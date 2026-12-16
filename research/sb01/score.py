"""Score SB01's frozen questions. No tuning, fitting only for L09 and L10."""
import json
import sys
import csv
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from collect import QUESTIONS,GAPS

rows=sorted(map(json.loads,Path(sys.argv[1]).read_text().splitlines()),key=lambda r:r['seed'])
assert [r['seed'] for r in rows]==[b+i for b in (121000,131000) for i in range(128)]
output={}
def corr(x,y):
    return float(spearmanr(x,y).statistic)
def interval(x):
    draws=np.random.default_rng(412).choice(x,(2000,len(x))).mean(axis=1)
    return np.quantile(draws,[.025,.975]).tolist()
def summary(x):
    return dict(mean_pp=x.mean(),sd_pp=x.std(ddof=1),interval=interval(x),min=x.min(),max=x.max())
def groups(x,y):
    return [y[x==v] for v in np.unique(x)]
def span(x,y):
    return max(np.ptp(g) for g in groups(x,y))
def collisions(x,y):
    return sum(len(g) for g in groups(x,y) if np.ptp(g)>1e-9)/len(y)
def residual(x,y):
    return sum(len(g)*np.var(g) for g in groups(x,y))/len(y)

for block in (0,1):
    data=rows[128*block:128*(1+block)]
    def vec(key):
        return np.array([r[key] for r in data])
    q=vec('q')
    later=vec('q1')
    low=np.argsort(np.argsort(q,kind='stable'))<64
    rnd=np.random.default_rng(700).permutation(128)<64
    def arm(code,k=0):
        if code[0] in 'AHBJ':
            mask={'A':low,'H':~low,'B':rnd,'J':~rnd}[code[0]]
            return np.where(mask,vec('M4'+code[1:])[:,k],vec('M0'+code[1:])[:,k])
        return vec(code)[:,k]
    start=arm('W0')
    gain=arm('M4')-start
    future=arm('M4.W8')
    benefit=future-arm('W8')
    y=arm('W8')
    X=np.column_stack([np.ones(128),q,later])
    if block==0:
        train=X,y,q,benefit
    def score(i,c):
        if c.startswith('!'):
            return dict(missing=c[1:])
        if ':' in c:
            left,right,*transfer=c.split(':')
            diff=arm(left,int(bool(transfer)))-arm(right,int(bool(transfer)))
            if i in ('C08','I08'):
                assert vec('cloneT' if i=='C08' else 'clone').all()
            return summary(diff)
        if c.startswith('gap'):
            d=int(c[3:])
            means={g:arm(f'S1.W{g}.S1.W{d}').mean() for g in GAPS[d]}
            return dict(means=means,best=[g for g,x in means.items() if max(means.values())-x<=1e-9],
                        human_peak={7:1,35:11,70:21,350:21}[d])
        if c.startswith('curvature'):
            pre='M6.' if c.endswith('6') else ''
            return summary(arm('M6' if pre else 'W0')-2*arm(pre+'W4')+arm(pre+'W8'))
        if c.startswith('specificity'):
            code='S4' if c.endswith('S') else 'M4'
            return summary(arm(code)-start-arm(code,1)+arm('W0',1))
        if c in ('rank','rankDelay','gain','observedRank','adaptiveRank','transferRank'):
            v={'rank':arm('M4'),'rankDelay':future,'gain':gain,'observedRank':q,
               'adaptiveRank':arm('A.W4')-arm('M2.W4'),'transferRank':arm('M8',1)-arm('W0',1)}
            return dict(rho=corr(start,v[c]))
        if c in ('fraction','fractionS','gainRate'):
            frac=(arm('S4' if c=='fractionS' else 'M4')-start)/(90-start)
            return dict(fraction=frac.mean(),fraction_sd=frac.std(ddof=1),gain_sd_pp=(arm('S4' if c=='fractionS' else 'M4')-start).std(ddof=1))
        if c in ('repeat','order','parent'):
            return dict(equal=int(vec(c).sum()),n=len(q))
        if c.startswith('collision'):
            s=q if c=='collision' else vec('long')
            return dict(fraction=collisions(s,start),max_range_pp=span(s,start))
        if c in ('future','futureT','policy'):
            z={'future':future,'futureT':arm('M4.W8',1),'policy':benefit}[c]
            return dict(max_range_pp=span(q,z),mean_within_score_sd_pp=residual(q,z)**.5)
        if c=='uncertainty':
            return dict(before_pp2=residual(q,start),after_pp2=residual(9*q+later,start))
        tx,ty,tq,tb=train
        if c=='predict':
            errors=[abs(X[:,:j]@np.linalg.lstsq(tx[:,:j],ty,rcond=None)[0]-y) for j in [1,2,3]]
            oracle=abs(12+(start-12)*np.exp(-.16*.915*8)-y)
            return dict(mae_constant_first_both_oracle=[v.mean() for v in errors+[oracle]],
                        both_minus_first=summary(errors[2]-errors[1]))
        if c=='abstain':
            decisions=[]
            for v in q:
                g=tb[tq==v]-10
                decisions.append(0 if not len(g) else 1 if min(g)>0 else -1 if max(g)<0 else 0)
            a=np.array(decisions)
            return dict(decided=int((a!=0).sum()),wrong=int((a*(benefit-10)<0).sum()),
                        always_review_wrong=int((benefit<10).sum()),n=len(a),
                        review=int((a==1).sum()),skip=int((a==-1).sum()))
        raise ValueError(c)
    for item in QUESTIONS:
        i,c=item['id'],item['test']
        track=('unsupported' if c.startswith('!') else 'published proxy' if i in
               ['S01','S02','S03','S04','S05','F07'] else 'holdout' if i in ('L09','L10')
               else 'control' if i in ('S08','F08','R08','C08','M08','T08','B07','B08','I08','L07','L08')
               else 'synthetic')
        rec=output.setdefault(i,dict(**item,track=track))
        if track=='unsupported' or (track=='holdout' and block==0):
            continue
        rec[['first','second'][block]]=score(i,c)
    for i in ('S05','F07'):
        for scale in (1,2,4,8):
            a=arm(f'S2.W{scale}.S2.W{scale}') if i=='S05' else arm(f'M4.W{scale}')
            b=arm(f'M4.W{scale}') if i=='S05' else arm(f'M2.W{scale}')
            output[i].setdefault('scales',{}).setdefault(scale,[]).append((a-b).mean())
assert len(output)==100
print(json.dumps(output,allow_nan=False,indent=1))
