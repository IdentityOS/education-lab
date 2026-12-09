"""Synthetic-only native and model equivalence tests."""
import tempfile,unittest
from pathlib import Path
import numpy as np
from mechanisms import bkt_pass
from native_bkt import Learner,Population
THETA=(.15,.7,.12,.12,.2,.1,.6)
TASKS=[("a",-.8),("b",.5),("a",.2),("a",-.4),("b",.7)]*8
class MechanismTests(unittest.TestCase):
    def test_known_bkt_update(self):
        l=Learner((.3,.3,.2,.2,.2,.1,0),1)
        p,y=l.step("a",0,True)
        self.assertAlmostEqual(p,.41)
        self.assertAlmostEqual(l.state["a"][0],.27/.41+(1-.27/.41)*.2)
    def test_optimized_reference(self):
        l=Learner(THETA,0);y=np.array([i%3!=0 for i in range(len(TASKS))],dtype=np.int64)
        obs=[l.step(k,z,bool(v))[0] for (k,z),v in zip(TASKS,y)]
        p,_=bkt_pass(np.zeros(len(y),dtype=np.int64),np.array([int(k=="b") for k,z in TASKS],dtype=np.int64),np.array([z for k,z in TASKS]),y,np.zeros(len(y)),np.array(THETA),False)
        np.testing.assert_allclose(obs,p,rtol=1e-12,atol=1e-12)
    def test_native_continuation_and_fork(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"store";pop=Population(root,True);i=pop.create(THETA,2026)
            a,v=pop.load(i)
            for k,z in TASKS[:10]:a.step(k,z)
            pop.commit(i,a,v);saved=pop.read(i);child=pop.fork(i)
            pop=Population(root);b,bv=pop.load(i);c,cv=pop.load(child)
            self.assertEqual(a.checkpoint(),b.checkpoint())
            self.assertEqual(a.checkpoint(),c.checkpoint())
            trace=[a.step(k,z) for k,z in TASKS[10:]]
            self.assertEqual(trace,[b.step(k,z) for k,z in TASKS[10:]])
            self.assertEqual(trace,[c.step(k,z) for k,z in TASKS[10:]])
            pop.commit(child,c,cv);self.assertEqual(saved,pop.read(i))
            pop.commit(i,b,bv)
            with self.assertRaisesRegex(ValueError,"stale"):pop.commit(i,b,bv)
            self.assertEqual(a.checkpoint(),Population(root).load(i)[0].checkpoint())
    def test_reject_unmarked(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"isolated"):Population(tmp)
if __name__=="__main__":unittest.main()
