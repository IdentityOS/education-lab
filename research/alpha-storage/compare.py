import hashlib,json,random,sys,time,subprocess
from pathlib import Path
from runtime.persistence import JSONFileBackend

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def profile(seed,i,version):
    r=random.Random(seed*10000+i+version*1000000000)
    return {'correct':r.randrange(20),'attempts':20,'history':[r.randrange(2) for _ in range(20)]}
def predict(p):
    return (p['correct']+1)/(p['attempts']+2)
def phase(root,kind,seed,version,mode):
    root.mkdir(parents=True,exist_ok=True)
    db=JSONFileBackend(str(root)) if kind=='native' else None
    start=time.perf_counter()
    mismatches=0
    for i in range(1000):
        key=f'iel-synthetic-{i}'
        p=profile(seed,i,version)
        path=root/(key+'.json')
        if mode=='write':
            if db: db.save(key,'profile',p)
            else:
                tmp=path.with_suffix('.tmp')
                tmp.write_bytes(canonical(p))
                tmp.replace(path)
        else:
            got=db.load(key,'profile') if db else json.loads(path.read_bytes())
            mismatches+=int(hashlib.sha256(canonical(got)).digest()!=hashlib.sha256(canonical(p)).digest() or predict(got)!=predict(p))
    return {'seconds':time.perf_counter()-start,'mismatches':mismatches,'bytes':sum(p.stat().st_size for p in root.rglob('*') if p.is_file())}
if __name__=='__main__':
    if len(sys.argv)>2:
        print(json.dumps(phase(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5])))
    else:
        root=Path(sys.argv[1])
        rows=[]
        for seed in range(20261216,20261219):
            for kind in (('native','plain') if seed%2==0 else ('plain','native')):
                for version in (0,1):
                    for mode in ('write','read'):
                        out=subprocess.check_output([sys.executable,__file__,str(root/f'{seed}-{kind}'),kind,str(seed),str(version),mode],text=True)
                        rows.append(dict(seed=seed,backend=kind,version=version,mode=mode,**json.loads(out)))
        print(json.dumps({'evidence':'synthetic engineering only','rows':rows,'pass':all(r['mismatches']==0 for r in rows)},indent=2))
        sys.exit(int(any(r['mismatches'] for r in rows)))
