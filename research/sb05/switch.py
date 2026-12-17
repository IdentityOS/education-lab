"""Private, aggregate-only SB05. Argument is a directory holding data.zip and both GGUFs."""
from contextlib import closing
import hashlib, json, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from llama_cpp import Llama
from research.sb04.contest import replay, features, verified_backend

root = Path(sys.argv[1])
weights = {'0.5':'74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db',
           '1.5':'6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'}

def score(size,rows):
    path = root/(size+'.gguf')
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==weights[size]
    with closing(Llama(model_path=str(path),n_ctx=256,n_threads=4,n_threads_batch=6,verbose=False)) as ll:
        def tokens(s):
            return ll.tokenize(s.encode(),add_bos=False,special=True)
        [a],[b]=tokens('A'),tokens('B')
        pred=[]
        for i,(module,rate,last,gap) in enumerate(rows):
            prefix = ('<|im_start|>system\nPredict whether a student scores at least 40 out of 100 on their next submitted assessment. Answer A or B only.<|im_end|>\n<|im_start|>user\n'
                      f'Module {module}. Historical pass rate {rate:.1%}. Previous mark {last}/100. Days since then {gap}. ')
            pair=[]
            for labels in ['A pass B fail','A fail B pass']:
                prompt=tokens(prefix+labels+'<|im_end|>\n<|im_start|>assistant\n')
                # Use generation's exact common-prefix cache and inspect unsampled logits.
                gen=ll.generate(prompt,temp=0,reset=True)
                next(gen)
                logits=ll._ctx.get_logits()
                assert np.isfinite([logits[a],logits[b]]).all() and logits[a]!=logits[b]
                pair.append(float(expit(logits[a]-logits[b])))
                gen.close()
            pred.append([pair[0],1-pair[1]])
            if i%64==0:
                print(size,i,file=sys.stderr,flush=True)
        return np.array(pred)

def experiment(d):
    train,test=map(features,replay(root/'data.zip'))
    train=train[train.n>0]
    test=test[test.n==1].drop_duplicates('u').sample(n=256,random_state=505)
    rate=test.m.map(train.groupby('m').y.mean()).to_numpy()
    def design(x):
        return pd.concat([pd.get_dummies(x.m,dtype=float),x[['wins','miss','r0','r1','gap']]],axis=1)
    lr=LogisticRegression(max_iter=1000,tol=1e-9).fit(design(train),train.y)
    pred={'rate':rate,'recent':lr.predict_proba(design(test))[:,1]}
    rows=[[m,float(r),round(v*100),round(np.expm1(g))] for m,r,v,g in zip(test.m,rate,test['last'],test.gap)]
    backend=verified_backend()
    db=backend(root_dir=str(d/'sdk'))
    state={'rows':rows}
    sid=db.save_snapshot('panel',state)
    def load():
        return backend(root_dir=str(d/'sdk')).load('panel','snapshot:'+sid)['data']['rows']
    def read(p):
        return json.loads((d/p).read_text())['rows']
    for p in ['current','v1']:
        (d/p).write_text(json.dumps(state))
    first=score('0.5',load())
    alt={'rows':[[m,r,(v+1)%101,g] for m,r,v,g in rows]}
    db.save_snapshot('panel',alt)
    for p in ['current','v2']:
        (d/p).write_text(json.dumps(alt))
    assert db.load_latest('panel')==alt and read('v2')==alt['rows']
    restored=load()
    assert restored==read('v1')==rows
    counts={k:sum(x==y for x,y in zip(v,rows,strict=True))
            for k,v in [('native',restored),('versioned',read('v1')),('current',read('current'))]}
    second=score('1.5',restored)
    again=score('0.5',load())
    y=test.y.to_numpy()
    pred.update(small=first.mean(1),large=second.mean(1))
    losses={k:(p-y)**2 for k,p in pred.items()}
    delta=losses['large']-losses['small']
    h=1.96*delta.std(ddof=1)/np.sqrt(len(y))
    return dict(n=len(y),passes=int(y.sum()),recovered=counts,
                max_replay_difference=float(abs(first-again).max()),
                order_gap=[float(abs(p[:,0]-p[:,1]).mean()) for p in (first,second)],
                brier={k:float(v.mean()) for k,v in losses.items()},
                difference=[delta.mean()-h,delta.mean(),delta.mean()+h])

with tempfile.TemporaryDirectory() as tmp:
    print(json.dumps(experiment(Path(tmp)),indent=2))
