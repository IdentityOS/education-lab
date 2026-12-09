import unittest
from types import SimpleNamespace
import numpy as np
import pandas as pd
from individual_dynamics import sequence, metrics

class IndividualDynamicsTests(unittest.TestCase):
    def setUp(self):
        self.d = pd.DataFrame({'user_id':[1,1,1,1,2], 'skill_id':[7,7,8,7,7], 'correct':[0,0,1,1,0]})
        self.z = np.zeros(len(self.d))
    def test_lag_and_reset(self):
        x,y = sequence(self.d,self.z)
        self.assertEqual(x[0,2],-1)
        self.assertEqual(x[1,2],0)
        self.assertAlmostEqual(x[3,4],np.log1p(2))
        self.assertAlmostEqual(x[3,7],np.log1p(1))
        np.testing.assert_array_equal(x[0],x[4])
        self.assertEqual(y.tolist(),self.d.correct.tolist())
    def test_current_outcome_not_in_features(self):
        changed=self.d.copy(); changed.loc[1,'correct']=1
        x,_=sequence(self.d,self.z); xx,_=sequence(changed,self.z)
        np.testing.assert_array_equal(x[:2],xx[:2])
        self.assertFalse(np.array_equal(x[3],xx[3]))
    def test_generated_mode_needs_no_outcomes(self):
        model=SimpleNamespace(intercept_=np.array([.1]),coef_=np.ones((1,9))*.1)
        x,y=sequence(self.d,self.z,model,2026)
        xx,yy=sequence(self.d.drop(columns='correct'),self.z,model,2026)
        np.testing.assert_array_equal(x,xx); np.testing.assert_array_equal(y,yy)
    def test_small_sample_rejected(self):
        with self.assertRaises(ValueError): metrics(self.d,self.d.correct.to_numpy())
if __name__=='__main__':unittest.main()
