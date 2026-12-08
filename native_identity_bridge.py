"""Opt-in IdentityOS SDK integration, with no chat/LLM calls.
A native identity owns an isolated IEL checkpoint namespace. No production store.
"""
from pathlib import Path
import hashlib,json,re,uuid
from learner_engine import Learner

NAMESPACE='iel:learner:v1'
PIN='91ae328e69b3edf14491ac85c8e3b27ed5fd661f'
MARKER='.iel-research-store-v1'

def canonical(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(d):return hashlib.sha256(canonical(d)).hexdigest()
def valid_id(i):
    if not isinstance(i,str) or not re.fullmatch(r'iel-[0-9a-f]{32}',i):raise ValueError('not a synthetic IEL identity ID')
    return i

def model_fingerprint(engine):
    # Hash all model behavior inputs; never serialize/publish donor pools.
    h=hashlib.sha256();h.update(Path(__file__).with_name('learner_engine.py').read_bytes());h.update(canonical({'minimum':engine.minimum,'mean':engine.mean,'item':engine.item,'skill':engine.skill}))
    for key in sorted(engine.buckets):h.update(canonical([key,engine.buckets[key]]))
    return h.hexdigest()

class IdentityPopulation:
    def __init__(self,root,model_sha,*,create=False,identity_api=None,backend_factory=None):
        if not re.fullmatch(r'[0-9a-f]{64}',model_sha):raise ValueError('model fingerprint required')
        self.root=Path(root).resolve();self.model_sha=model_sha
        if create:
            self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
            if any(self.root.iterdir()):raise ValueError('new store must be empty')
            with (self.root/MARKER).open('x') as f:f.write('IEL synthetic research only\n')
        elif not (self.root/MARKER).is_file() or (self.root/MARKER).read_text()!='IEL synthetic research only\n':raise ValueError('not a dedicated IEL store')
        if identity_api is None and backend_factory is None:
            from identityos import Identity
            from runtime.persistence import JSONFileBackend
            identity_api,backend_factory=Identity,JSONFileBackend
        elif identity_api is None or backend_factory is None:raise ValueError('both test dependencies required')
        self.api=identity_api;self.backend=backend_factory(root_dir=str(self.root))
    def _write(self,i,learner,parent):
        body={'schema':NAMESPACE,'id':i,'model_sha256':self.model_sha,'parent':parent,'checkpoint':learner.checkpoint()}
        self.backend.save(i,NAMESPACE,dict(body,sha256=digest(body)))
    def create(self,seed,*,checkpoint=None,parent=None):
        i='iel-'+uuid.uuid4().hex
        learner=Learner(seed) if checkpoint is None else Learner.restore(checkpoint)
        self.api.create(name='Synthetic IEL learner',identity_id=i,identity_class='agent',role='research learner (synthetic)',storage_path=str(self.root))
        self._write(i,learner,parent);return i
    def read(self,i):
        valid_id(i);body=self.backend.load(i,NAMESPACE)
        if not body:raise KeyError(i)
        b=dict(body);sha=b.pop('sha256',None)
        if sha!=digest(b) or b.get('schema')!=NAMESPACE or b.get('id')!=i or b.get('model_sha256')!=self.model_sha:raise ValueError('checkpoint integrity, identity, version or model mismatch')
        return b
    def load(self,i):
        b=self.read(i)
        native=self.api.load(i,storage_path=str(self.root))
        if native.id!=i:raise ValueError('native identity mismatch')
        return Learner.restore(b['checkpoint'])
    def commit(self,i,learner,*,expected_checkpoint):
        b=self.read(i)
        if b['checkpoint']!=expected_checkpoint:raise ValueError('stale checkpoint')
        # Single-writer CAS check; not a concurrent transaction guarantee.
        if learner.seed!=Learner.restore(expected_checkpoint).seed or learner.n<Learner.restore(expected_checkpoint).n:raise ValueError('invalid transition')
        self._write(i,learner,b['parent'])
    def fork(self,i):
        b=self.read(i);self.load(i)
        return self.create(0,checkpoint=b['checkpoint'],parent={'identity':i,'checkpoint_sha256':digest(b)})
