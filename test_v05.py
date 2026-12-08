import copy,json,tempfile,unittest
from pathlib import Path
from learner_engine import Engine,Learner
from intervention_v05 import run_arm, trial, summarize
from native_identity_bridge import IdentityPopulation,NAMESPACE,model_fingerprint
from trial_validation import freeze,score

class DiskFakeBackend:
    """Contract fake only, not IdentityOS."""
    def __init__(self,root_dir):self.root=Path(root_dir)
    def path(self,i,n):return self.root/(i+'_'+n.replace(':','_')+'.json')
    def save(self,i,n,data):self.path(i,n).write_text(json.dumps(data))
    def load(self,i,n):
        p=self.path(i,n);return json.loads(p.read_text()) if p.exists() else None
class FakeObject:
    def __init__(self,i):self.id=i
class FakeIdentity:
    @classmethod
    def create(cls,identity_id,storage_path,**kw):
        (Path(storage_path)/identity_id).write_text(identity_id);return FakeObject(identity_id)
    @classmethod
    def load(cls,i,storage_path):return FakeObject((Path(storage_path)/i).read_text())

def engine():
    return Engine().fit([(u,1,1+j%2,int((u+j)%3!=0),1000+u,0,1) for u in range(1,81) for j in range(10)])

class TrialTests(unittest.TestCase):
    def setUp(self):
        self.k=dict(trial_id='synthetic',control='a',treatment='b',endpoint='accuracy',unit='fraction')
        self.d=dict(self.k,intervention='two versus three',population='test only',practical_margin=.02)
        self.p=dict(self.k,status='predicted',effect=.1,simulation_interval=[0,.2]);self.a=dict(self.k,n_control=100,n_treatment=100,mean_control=.5,mean_treatment=.6,var_control=.25,var_treatment=.24)
    def test_score(self):
        s=score(freeze([self.d],[self.p]),[self.a]);self.assertEqual(s['scored'],1);self.assertAlmostEqual(s['groups'][0]['mae'],0);self.assertEqual(s['groups'][0]['direction_agreement'],1)
    def test_tamper(self):
        f=freeze([self.d],[self.p]);f['payload']['contrasts'][0]['prediction']['effect']=.5
        with self.assertRaises(ValueError):score(f,[self.a])
    def test_no_outcomes_in_design(self):
        with self.assertRaises(ValueError):freeze([dict(self.d,mean_control=.5)],[self.p])
    def test_all_contrasts_required(self):
        with self.assertRaises(ValueError):freeze([self.d],[])
    def test_unsupported_missing(self):
        self.assertEqual(score(freeze([self.d],[dict(self.k,status='unsupported',reason='unknown mechanism')]),[self.a])['unsupported'],1)
        self.assertEqual(score(freeze([self.d],[self.p]),[])['missing'],1)
    def test_reject_duplicate_and_unregistered(self):
        f=freeze([self.d],[self.p])
        for a in [[self.a,self.a],[dict(self.a,trial_id='extra')]]:
            with self.assertRaises(ValueError):score(f,a)
    def test_policy_matched(self):
        e=engine();cp=Learner(1).checkpoint();a=run_arm(e,cp,1,[1]*40,[2]*12,3,8);self.assertEqual(a,run_arm(e,cp,1,[1]*40,[2]*12,3,8));self.assertTrue(3<=a[0]<=40)
    def test_paired_trial(self):
        a=trial(engine(),{1:([2],[1])},n=4);self.assertEqual(a.shape,(1,4,3,4));self.assertTrue((a[:,:,0,0]<=a[:,:,1,0]).all());self.assertTrue((a[:,:,1,0]<=a[:,:,2,0]).all())

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'store';self.e=engine();self.sha=model_fingerprint(self.e);self.pop=self.open(True)
    def tearDown(self):self.tmp.cleanup()
    def open(self,create=False):return IdentityPopulation(self.root,self.sha,create=create,identity_api=FakeIdentity,backend_factory=DiskFakeBackend)
    def test_restart_fork(self):
        i=self.pop.create(42);ref=Learner(42);x=self.pop.load(i);old=x.checkpoint()
        for j in range(17):self.assertEqual(self.e.step(x,1,1+j%2),self.e.step(ref,1,1+j%2))
        self.pop.commit(i,x,expected_checkpoint=old);p=self.open();x=p.load(i);self.assertEqual(x.checkpoint(),ref.checkpoint());c=p.fork(i);self.assertEqual(p.load(c).checkpoint(),ref.checkpoint());old=x.checkpoint()
        for j in range(43):self.assertEqual(self.e.step(x,1,1+j%2),self.e.step(ref,1,1+j%2))
        p.commit(i,x,expected_checkpoint=old);self.assertEqual(p.load(i).checkpoint(),ref.checkpoint());self.assertEqual(p.load(c).checkpoint(),old)
    def test_fail_closed(self):
        i=self.pop.create(4);b=self.pop.backend.load(i,NAMESPACE);b['checkpoint']='bad';self.pop.backend.save(i,NAMESPACE,b)
        with self.assertRaises(ValueError):self.pop.load(i)
    def test_stale_model_and_id(self):
        i=self.pop.create(4);x=self.pop.load(i);old=x.checkpoint();self.e.step(x,1,1);self.pop.commit(i,x,expected_checkpoint=old)
        with self.assertRaises(ValueError):self.pop.commit(i,x,expected_checkpoint=old)
        p=IdentityPopulation(self.root,'0'*64,identity_api=FakeIdentity,backend_factory=DiskFakeBackend)
        with self.assertRaises(ValueError):p.load(i)
        with self.assertRaises(ValueError):self.pop.load('aster')
    def test_no_existing_store(self):
        with self.assertRaises(ValueError):self.open(True)
        with self.assertRaises(ValueError):IdentityPopulation(Path(self.tmp.name),self.sha,identity_api=FakeIdentity,backend_factory=DiskFakeBackend)

if __name__=='__main__':unittest.main()
