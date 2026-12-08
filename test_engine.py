import unittest
from learner_engine import Engine,Learner,Classroom
from evaluate import generate,stats,comparison,LIMITS
class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[(uid,1+(i%2),10+(i%2),int((i+uid)%3!=0),1000+i*100,int((i+uid)%3==0),1+int((i+uid)%3==0)) for uid in range(1,21) for i in range(40)]
        cls.engine=Engine(minimum=5).fit(cls.rows)
    def test_determinism(self):
        s=[(901,1,10),(901,2,11)]*25
        self.assertEqual(generate(self.engine,s,42),generate(self.engine,s,42))
    def test_checkpoint(self):
        a=Learner(42)
        for _ in range(31):self.engine.step(a,1,10)
        b=Learner.restore(a.checkpoint());self.assertEqual(a.checkpoint(),b.checkpoint())
        self.assertEqual([self.engine.step(a,2,11) for _ in range(100)],[self.engine.step(b,2,11) for _ in range(100)])
    def test_joint_support(self):
        support={r[3:] for r in self.rows};a=Learner(42)
        self.assertTrue(all(self.engine.step(a,1,10) in support for _ in range(100)))
    def test_state_isolation(self):
        a,b=Learner(42),Learner(43);self.engine.step(a,1,10);self.assertEqual(b.n,0);self.assertEqual(b.skills,{})
    def test_unknown_items(self):
        self.assertIn(self.engine.step(Learner(42),999,999)[0],(0,1))
    def test_schedule_only(self):
        self.assertRaises(ValueError,generate,self.engine,[(1,1,10,0)],42)
    def test_teacher_budget(self):
        for policy in ['fixed','reactive','persistent']:
            c=Classroom(self.engine,{1:[10],2:[11]},42);events=c.run(60,policy);self.assertEqual(len(events),60);self.assertEqual(c.learner.n,60)
if __name__=='__main__':unittest.main()
