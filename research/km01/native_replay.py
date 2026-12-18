import json,hashlib,sys,subprocess
from pathlib import Path
from runtime.persistence import JSONFileBackend
def canonical(x): return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def phase(mode,root,src,out):
    root.mkdir(parents=True,exist_ok=True)
    db=JSONFileBackend(str(root/"native"))
    plain=root/"plain";plain.mkdir(exist_ok=True)
    expected=json.loads(src.read_text())
    recovered=[]
    for i,r in enumerate(expected):
        k=f"iel-km01-{i}";path=plain/f"{k}.json"
        if mode=="write":
            old={"historical":r["state"]["model"]["historical"]}
            current={"parent":digest(old),"state":r["state"]}
            db.save(k,"historical",old);db.save(k,"current",current)
            tmp=path.with_suffix(".tmp");tmp.write_bytes(canonical({"old":old,"current":current}));tmp.replace(path)
        else:
            old=db.load(k,"historical");cur=db.load(k,"current");p=json.loads(path.read_text())
            assert digest(old)==digest(p["old"])==cur["parent"]
            assert digest(cur)==digest(p["current"])
            assert digest(cur["state"])==digest(r["state"])
            assert old["historical"]==r["state"]["model"]["historical"]
            recovered.append({"state":cur["state"],"expected":r["expected"]})
    if mode=="read": out.write_text(json.dumps(recovered))
    print(json.dumps({"mode":mode,"identities":len(expected),"recovered":len(recovered)}))
if __name__=="__main__":
    if sys.argv[1]=="both":
        for mode in ("write","read"):
            subprocess.run([sys.executable,__file__,mode,*sys.argv[2:]],check=True)
    else: phase(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
