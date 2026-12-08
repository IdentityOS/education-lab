import unittest
from modular_v04 import Memory,State,Sandbox,Modular
class Tests(unittest.TestCase):
    def test_memory(self):
        m=Memory();m.observe(1,1,2);self.assertGreater(m.features(1,8)[4],m.features(1,3)[4]);self.assertEqual(m.features(2,8)[0],0)
    def test_state_recovery(self):
        s=State(1)
        for _ in range(20):s.observe(1,.7,(0,1,0,1))
        a=s.recent
        for _ in range(20):s.observe(1,.7,(1,1,0,1))
        self.assertGreater(s.recent,a);self.assertLessEqual(s.recent,1)
    def test_restart(self):
        s=State(1);s.observe(1,.3,(1,1,0,1));r=State.restore(s.checkpoint());self.assertEqual(r.checkpoint(),s.checkpoint());self.assertEqual(r.rng.random(),s.rng.random())
    def test_independent(self):
        a,b=State(1),State(1);a.observe(1,.3,(1,1,0,1));self.assertEqual(b.tick,0);self.assertFalse(b.memory.skills)
    def test_sandbox(self):
        a=Sandbox();a.experience(0,1);self.assertLess(a.attention,1);self.assertLess(a.affect,0);a.rest();self.assertEqual(a.attention,1);self.assertGreater(a.affect,-.25)
    def test_memory_decay(self):
        a=Sandbox();self.assertLess(a.recall(20,1),a.recall(10,1));self.assertGreater(a.recall(20,2),a.recall(20,1))
    def test_reasoning_budget(self):
        a=Sandbox();self.assertEqual(a.solve([1,2,3]),6);self.assertIsNone(a.solve([1,2,3,4]))
    def test_joint_sampling(self):
        data=[(u,1,1,(u+j)%2,100,0,1) for u in range(20) for j in range(10)];m=Modular().fit(data);s=State(1);r=State.restore(s.checkpoint());self.assertEqual([m.step(s,1,1) for _ in range(20)],[m.step(r,1,1) for _ in range(20)]);self.assertEqual(s.checkpoint(),r.checkpoint())
if __name__=='__main__':unittest.main()
