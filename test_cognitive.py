import unittest
from cognitive_engine import CognitiveEngine,CognitiveLearner,generate_cognitive
class CognitiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[(uid,1+i%2,10+i%2,int((i+uid)%3!=0),1000+i*100,int((i+uid)%3==0),1+int((i+uid)%3==0)) for uid in range(1,21) for i in range(40)]
        cls.engine=CognitiveEngine(.5,5).fit(cls.rows)
    def test_restart(self):
        e=self.engine;a=e.new_learner(12)
        for i in range(31):e.step(a,1,10)
        b=CognitiveLearner.restore(a.checkpoint());self.assertEqual(a.checkpoint(),b.checkpoint());self.assertEqual([e.step(a,2,11) for _ in range(100)],[e.step(b,2,11) for _ in range(100)]);self.assertEqual(a.checkpoint(),b.checkpoint())
    def test_trait_immutable(self):
        a=self.engine.new_learner(5);z=a.trait
        for i in range(500):a.observe(1,.7,(0,1000,1,2))
        self.assertEqual(a.trait,z);self.assertGreaterEqual(a.state,-.70000001);self.assertLess(a.state,-.69)
    def test_recovery(self):
        a=self.engine.new_learner(7)
        for i in range(100):a.observe(1,.6,(0,1000,1,2))
        self.assertLess(a.state,-.59)
        for i in range(10):a.observe(1,.6,(1,1000,0,1))
        self.assertGreater(a.state,.34)
    def test_isolation(self):
        a,b=[self.engine.new_learner(i) for i in (5,6)];before=b.checkpoint();self.engine.step(a,1,10);self.assertEqual(b.checkpoint(),before)
    def test_unknown(self):self.assertIn(self.engine.step(self.engine.new_learner(8),999,999)[0],(0,1))
    def test_schedule_only(self):
        with self.assertRaises(ValueError):generate_cognitive(self.engine,[(1,1,10,0)],42)
    def test_deterministic(self):
        s=[(1,1,10),(1,2,11)]*50;self.assertEqual(generate_cognitive(self.engine,s,3),generate_cognitive(self.engine,s,3))
    def test_supported_events(self):
        events={r[3:] for r in self.rows};a=self.engine.new_learner(3);self.assertTrue(all(self.engine.step(a,1,10) in events for _ in range(100)))
    def test_probability_finite(self):
        a=self.engine.new_learner(8)
        for _ in range(1000):a.observe(1,.7,(0,1,1,2))
        self.assertTrue(0<self.engine.probability(a,1,10)<1)
if __name__=='__main__':unittest.main()
