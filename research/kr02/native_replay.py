import hashlib,json,sys,subprocess
from pathlib import Path
from runtime.persistence import JSONFileBackend

def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def digest(o): return hashlib.sha256(canon(o)).hexdigest()
def payload(i,v):
    return {"context":"historical" if v==0 else "revised","version":v,"parent":None if v==0 else digest(payload(i,0)),"slope":1+i%4,"offset":i%11-5+v*3,"evidence":[[x,(1+i%4)*x+i%11-5+v*3] for x in [-3,1,5]]}
def prediction(p,x): return p["slope"]*x+p["offset"]
def phase(root,mode):
    root.mkdir(parents=True,exist_ok=True)
    db=JSONFileBackend(str(root/"native"))
    plain=root/"plain";plain.mkdir(exist_ok=True)
    checks=0
    for i in range(128):
        key=f"iel-kr02-{i}"
        for v in (0,1):
            expected=payload(i,v); ns=f"version-{v}"; path=plain/f"{key}-{v}.json"
            if mode=="write":
                db.save(key,ns,expected)
                tmp=path.with_suffix(".tmp");tmp.write_bytes(canon(expected));tmp.replace(path)
            else:
                a=db.load(key,ns);b=json.loads(path.read_bytes())
                assert digest(a)==digest(b)==digest(expected)
                assert prediction(a,7)==prediction(b,7)==prediction(expected,7)
                if v==1: assert a["parent"]==digest(db.load(key,"version-0"))
                checks+=2
    print(json.dumps({"mode":mode,"checks":checks}))
if __name__=="__main__":
    if len(sys.argv)==3: phase(Path(sys.argv[1]),sys.argv[2])
    else:
        for mode in ("write","read"):
            subprocess.run([sys.executable,__file__,sys.argv[1],mode],check=True)
