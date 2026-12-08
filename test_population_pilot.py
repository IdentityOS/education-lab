import unittest
import numpy as np
import pandas as pd
from population_pilot import offset,cohort,Sampler
from learner_engine import Engine,Learner
from calibration_engine import CalibratedEngine,CalibratedLearner

class PopulationTests(unittest.TestCase):
    def test_offset_direction_and_regularization(self):
        self.assertAlmostEqual(offset([.5]*100,[0,1]*50),0.)
        self.assertGreater(offset([.5]*100,[1]*100),0.)
        self.assertLess(offset([.5]*100,[0]*100),0.)
        self.assertLessEqual(offset([.01]*1000,[1]*1000),2.)
    def test_cohort_disjoint(self):
        d=pd.DataFrame({'user_id':np.repeat(np.arange(100),30)})
        a,b=cohort(d,123);self.assertEqual(a.user_id.nunique(),20);self.assertEqual(b.user_id.nunique(),80);self.assertFalse(set(a.user_id)&set(b.user_id));self.assertEqual(len(a)+len(b),len(d))
    def test_invalid_calibration(self):
        with self.assertRaises(ValueError):offset([.5],[.5])
    def test_small_cohort_rejected(self):
        self.assertIsNone(cohort(pd.DataFrame({'user_id':range(20)}),1))
    def test_joint_events_and_determinism(self):
        train=[(u,1,1,j%2,100+j,1-j%2,2-j%2) for u in range(10) for j in range(20)]
        for adjusted in (False,True):
            e=(CalibratedEngine('adjusted',10,minimum=2) if adjusted else Engine(2)).fit(train);s=Sampler(e,adjusted);inp=[(99,1,1)]*100
            a=s.generate(inp,10,.4);self.assertEqual(a,s.generate(inp,10,.4));self.assertTrue(all(r[3:] in {t[3:] for t in train} for r in a))
    def test_degenerate_pool(self):
        for y in (0,1):
            e=Engine(2).fit([(u,1,1,y,100,0,1) for u in range(10)]);s=Sampler(e,False);self.assertTrue(all(r[3]==y for r in s.generate([(99,1,1)]*10,1,2)))
if __name__=='__main__':unittest.main()
