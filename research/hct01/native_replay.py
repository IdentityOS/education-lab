import sys,json,hashlib,subprocess
from pathlib import Path
from learner import Learner
from runtime.persistence import JSONFileBackend
CONFIGS=[("exact",0.,0.),("exemplar",2.,.15),("prototype",2.,.15),("rule",0.,.15)]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def phase(mode,root):
    db=JSONFileBackend(str(root))
    m=Learner()
    for i in range(32):
        x=i%8;y=int(x>=4);ps,_,_=m.predict(x,CONFIGS);m.update(x,y,y,ps)
    expected=[m.predict(i,CONFIGS) for i in range(8)]
    if mode=="write":
        db.save("iel-hct01-synthetic","state",m.snapshot())
    else:
        state=db.load("iel-hct01-synthetic","state")
        assert canon(state)==canon(m.snapshot())
        assert [Learner.restore(state).predict(i,CONFIGS) for i in range(8)]==expected
        print("native synthetic learner state restored; 8 predictions and mixture decisions identical")
if __name__=="__main__":
    if sys.argv[1]=="both":
        for mode in ("write","read"):subprocess.run([sys.executable,__file__,mode,sys.argv[2]],check=True)
    else:phase(sys.argv[1],Path(sys.argv[2]))
