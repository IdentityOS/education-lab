import unittest
import numpy as np
import pandas as pd
from environment import synthetic, observations, KEY
class EnvironmentTests(unittest.TestCase):
    def test_seed_and_known_policy(self):
        r=synthetic(2026,3000)
        self.assertEqual(r,synthetic(2026,3000))
        self.assertEqual(r['fixed']['mean_practice'],12)
        self.assertEqual(r['fixed']['cap'],1)
        self.assertLess(r['mastery3']['mean_practice'],12)
        self.assertEqual(r['mastery3']['mastery_aligned_curve'][-3:],[1.,1.,1.])
        self.assertGreater(r['mastery3_exit']['synthetic_exit'],0)
        self.assertLess(r['mastery3_exit']['posttest'],r['mastery3']['posttest'])
        for a in r.values():self.assertAlmostEqual(sum(a[k] for k in ('mastery','synthetic_exit','cap')),1)
    def test_ambiguous_windows(self):
        d=pd.DataFrame([(1,1,1,1,1),(1,1,1,1,1),(1,1,1,2,1),(1,1,1,2,0),(2,1,1,1,0)],columns=KEY+['block','correct'])
        d['hint_count']=0;d['attempt_count']=1
        r=observations(d)
        self.assertEqual(r['groups'],2);self.assertEqual(r['multiple_blocks'],1)
        self.assertEqual(r['continue_after_streak'],1);self.assertEqual(r['shorter3'],1)
        self.assertEqual(r['no_streak'],1)
if __name__=='__main__':unittest.main()
