"""Experimental native persistence for a synthetic BKT mechanism, not a deployment."""
from __future__ import annotations
import hashlib,json,math,random,re,uuid
from pathlib import Path
from fcntl import flock,LOCK_EX

SCHEMA="iel:bkt:1"
PIN="91ae328e69b3edf14491ac85c8e3b27ed5fd661f"
MARKER=".iel-bkt-synthetic"
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def sigmoid(x):
    return 1/(1+math.exp(-max(-40.,min(40.,x))))
def logit(x):
    return math.log(x/(1-x))

class Learner:
    """Two-class BKT with separate prior/transition and item-adjusted emissions."""
    def __init__(self,theta,seed):
        self.theta=tuple(float(x) for x in theta)
        if len(self.theta)!=7 or not all(0<x<1 for x in self.theta[:6]) or not 0<=self.theta[6]<=2 or self.theta[4]+self.theta[5]>=1:
            raise ValueError("invalid parameters")
        self.state={};self.logw=[math.log(.5)]*2;self.rng=random.Random(seed)
    def step(self,skill,z,outcome=None):
        if not isinstance(skill,str) or not skill or not math.isfinite(z):
            raise ValueError("invalid opportunity")
        if outcome is not None and type(outcome) is not bool:
            raise ValueError("outcome must be bool")
        t=self.theta;k=self.state.get(skill,list(t[:2]))
        g=sigmoid(logit(t[4])+t[6]*z);h=sigmoid(logit(1-t[5])+t[6]*z)
        p=[g+(h-g)*v for v in k];prob=min(1-1e-12,max(1e-12,sum(math.exp(w)*q for w,q in zip(self.logw,p))))
        y=self.rng.random()<prob if outcome is None else outcome
        e=[q if y else 1-q for q in p];a=[w+math.log(v) for w,v in zip(self.logw,e)];m=max(a);norm=m+math.log(sum(math.exp(v-m) for v in a));self.logw=[v-norm for v in a]
        post=[v*(h if y else 1-h)/d for v,d in zip(k,e)]
        self.state[skill]=[v+(1-v)*t[i+2] for i,v in enumerate(post)]
        return prob,y
    def checkpoint(self):
        return json.loads(json.dumps({"theta":self.theta,"state":self.state,"logw":self.logw,"rng":self.rng.getstate()},allow_nan=False))
    @classmethod
    def restore(cls,p):
        s=cls(p["theta"],0);s.state={k:list(v) for k,v in p["state"].items()};s.logw=list(p["logw"]);r=p["rng"];s.rng.setstate((r[0],tuple(r[1]),r[2]));return s

class Population:
    """Isolated research identities, using actual IdentityOS JSON backend."""
    def __init__(self,root,create=False):
        from identityos import Identity
        from runtime.persistence import JSONFileBackend
        self.root=Path(root).resolve();self.api=Identity
        marker=self.root/MARKER
        if create:
            self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
            if any(self.root.iterdir()):raise ValueError("research store must be empty")
            marker.write_text(SCHEMA+"\n")
        elif not marker.is_file() or marker.read_text()!=SCHEMA+"\n":
            raise ValueError("not an isolated BKT store")
        self.backend=JSONFileBackend(root_dir=str(self.root))
    def read(self,i):
        if not isinstance(i,str) or not re.fullmatch("bkt-[0-9a-f]{32}",i):raise ValueError("invalid identity")
        e=self.backend.load(i,SCHEMA)
        if not e:raise ValueError("missing checkpoint")
        body={k:v for k,v in e.items() if k!="digest"}
        if e.get("digest")!=digest(body) or e.get("id")!=i or e.get("schema")!=SCHEMA or e.get("pin")!=PIN:
            raise ValueError("invalid envelope")
        return e
    def _write(self,i,p,version,parent):
        body={"id":i,"schema":SCHEMA,"pin":PIN,"version":version,"parent":parent,"checkpoint":p}
        self.backend.save(i,SCHEMA,dict(body,digest=digest(body)))
    def _create(self,p,parent):
        i="bkt-"+uuid.uuid4().hex
        self.api.create(name="Synthetic BKT learner",identity_id=i,identity_class="agent",role="research learner",storage_path=str(self.root))
        self._write(i,p,0,parent)
        return i
    def create(self,theta,seed):
        return self._create(Learner(theta,seed).checkpoint(),None)
    def load(self,i):
        e=self.read(i);native=self.api.load(i,storage_path=str(self.root))
        if native.id!=i:raise ValueError("native identity mismatch")
        return Learner.restore(e["checkpoint"]),e["version"]
    def fork(self,i):
        e=self.read(i)
        return self._create(e["checkpoint"],{"identity":i,"digest":e["digest"]})
    def commit(self,i,learner,expected_version):
        self.read(i)
        with (self.root/("."+i+".lock")).open("a") as lock:
            flock(lock,LOCK_EX);e=self.read(i)
            if e["version"]!=expected_version:raise ValueError("stale version")
            p=learner.checkpoint()
            if p["theta"]!=e["checkpoint"]["theta"]:raise ValueError("parameter change prohibited")
            self._write(i,p,expected_version+1,e["parent"])
