import unittest
from calibration_engine import CalibratedEngine,CalibratedLearner,generate_calibrated
class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=[(u,1+i%2,10+i%2,int((i+u)%3!=0),1000+i*100,int((i+u)%3==0),1+int((i+u)%3==0)) for u in range(1,21) for i in range(40)];cls.engine=CalibratedEngine(minimum=5).fit(cls.rows)
    def test_adjustment(self):
        a,b=CalibratedLearner(1),CalibratedLearner(2)
        for _ in range(10):a.observe_calibrated(1,(0,1,1,2),.1);b.observe_calibrated(1,(0,1,1,2),.9)
        self.assertGreater(a.rate(.65,10,'adjusted'),b.rate(.65,10,'adjusted'));self.assertEqual(a.rate(.65,10,'raw'),b.rate(.65,10,'raw'))
    def test_shrinkage(self):
        a=CalibratedLearner(1);a.observe_calibrated(1,(0,1,1,2),.9);self.assertGreater(a.rate(.65,20,'adjusted'),a.rate(.65,2,'adjusted'))
    def test_checkpoint(self):
        e=self.engine;a=CalibratedLearner(3)
        for _ in range(30):e.step(a,1,10)
        b=CalibratedLearner.restore(a.checkpoint());self.assertEqual(a.checkpoint(),b.checkpoint());self.assertEqual([e.step(a,2,11) for _ in range(100)],[e.step(b,2,11) for _ in range(100)]);self.assertEqual(a.checkpoint(),b.checkpoint())
    def test_isolation_and_unknown(self):
        a,b=CalibratedLearner(3),CalibratedLearner(4);before=b.checkpoint();self.assertIn(self.engine.step(a,999,999)[0],(0,1));self.assertEqual(b.checkpoint(),before)
    def test_schedule_only(self):
        with self.assertRaises(ValueError):generate_calibrated(self.engine,[(1,1,10,0)],42)
    def test_determinism(self):
        s=[(1,1,10),(1,2,11)]*50;self.assertEqual(generate_calibrated(self.engine,s,42),generate_calibrated(self.engine,s,42))
    def test_supported_events(self):
        events={r[3:] for r in self.rows};a=CalibratedLearner(3);self.assertTrue(all(self.engine.step(a,1,10) in events for _ in range(100)))
    def test_refit(self):
        e=CalibratedEngine(minimum=5).fit(self.rows);n=len(e.buckets[()]);e.fit(self.rows);self.assertEqual(n,len(e.buckets[()]))
if __name__=='__main__':unittest.main()
