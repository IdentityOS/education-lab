"""L09b analysis with native snapshots and fixed new seed ranges."""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
from workbench.population import Population

root=Path(sys.argv[1])
root.mkdir(exist_ok=False)


def measure(start,n):
    rows=[]
    for first in range(start,start+n,32):
        pop=Population.initialize(root/str(first),'SB01L09b',seeds=list(range(first,first+32)))
        ids=pop.learner_ids()
        with pop.batch():
            for b in ids:
                seed=pop.state(b)['learner_seed']
                def quiz(k):
                    return pop.assess(b,'target',k)['item_draws']
                a=quiz(8)
                full=quiz(16)
                assert a==full[:8] and a==quiz(8)
                pop.advance(b,1)
                later=quiz(16)
                assert later[:8]==quiz(8)
                pop.advance(b,7)
                rows.append([seed,sum(a),sum(full),sum(later[:8]),sum(later),
                             pop.expected_score(b,'target')*100])
    rows.sort()
    assert [r[0] for r in rows]==list(range(start,start+n))
    _,a,b,c,d,y=np.array(rows).T
    return rows,dict(constant=[a*0],intake8=[a],repeat8=[a,a],intake16=[b],
                     halves=[a,b-a],separate=[a,c],pooled=[a+c],later16=[d]),y


tr,x,y=measure(201000,1024)
te,z,target=measure(211000,2048)
errors={}
for name in x:
    X=np.column_stack([np.ones(len(y))]+x[name])
    Z=np.column_stack([np.ones(len(target))]+z[name])
    errors[name]=abs(Z@np.linalg.lstsq(X,y,rcond=None)[0]-target)
diff=errors['separate']-errors['intake16']
rng=np.random.default_rng(412)
boot=np.concatenate([rng.choice(diff,(100,len(diff))).mean(axis=1) for _ in range(50)])
print(json.dumps(dict(train=len(tr),test=len(te),mae={k:v.mean() for k,v in errors.items()},
      difference=diff.mean(),interval=np.quantile(boot,[.025,.975]).tolist(),
      observations_sha256=hashlib.sha256(json.dumps(tr+te).encode()).hexdigest()),indent=2))
