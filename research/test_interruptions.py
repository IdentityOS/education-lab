import unittest
import numpy as np
import pandas as pd
from interruptions import synthetic, ambiguity, features, score, KEY
class InterruptionTests(unittest.TestCase):
    def test_known_truth_and_censoring(self):
        a=synthetic(2026,5000);self.assertEqual(a,synthetic(2026,5000))
        t=a['truth'];self.assertAlmostEqual(sum(t[k] for k in ('mastery','exit','cap','unresolved')),1)
        self.assertGreater(t['ever_resume'],0)
        h=a['horizons'];self.assertGreater(h['5']['short'],h['30']['short']);self.assertGreater(h['5']['short_with_later_response'],.3)
        self.assertEqual(h['30']['later_response'],0)
    def test_identical_prefix_distinct_causes(self):self.assertTrue(ambiguity())
    def test_observable_transition_and_future_isolation(self):
        d=pd.DataFrame([(1,1,1,10,1,0),(1,1,1,11,1,1),(1,2,2,12,2,0),(1,1,1,13,3,1)],columns=KEY+['order_id','block','correct'])
        d['hint_count']=0;d['attempt_count']=1;d['ms_first_response']=2000
        _,x,y=features(d);self.assertEqual(y.tolist(),[0,1,2,2]);self.assertEqual(x[3,2],2)
        _,xx,_=features(d.iloc[:2]);np.testing.assert_array_equal(x[:2],xx)
    def test_rare_class_failure_visible(self):
        y=np.array([0,0,1,2]);p=np.tile([.8,.1,.1],(4,1));r=score(y,p);self.assertEqual(r['class_recall'],[1.,0.,0.])
if __name__=='__main__':unittest.main()
