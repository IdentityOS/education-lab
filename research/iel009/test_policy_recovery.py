import unittest
import numpy as np
import policy_recovery as p

class RecoveryTests(unittest.TestCase):
    def test_reactive_depends_on_observed_response(self):
        k=np.array([0,0]); y=np.array([False,True]);
        np.testing.assert_array_equal(p.choose('reactive',1,k,y),[0,1])
        np.testing.assert_array_equal(p.choose('fixed',1,k,y),[1,1])
    def test_two_step_forward_likelihood(self):
        k=np.array([[0,0]]); f=np.array([[1,0]]); x=np.zeros((1,2)); y=np.array([[1,0]])
        params=[.35,.20,.86,.65,.06,.28]
        prior=.35; first=.65*.20+.35*.86
        post=.35*.86/first; acquired=post+(1-post)*.28
        second=(1-acquired)*.80+acquired*.14
        self.assertAlmostEqual(p.nll(params,(k,f,x,y),'full'),-np.log(first*second)/2,places=13)
    def test_oracle_known_positive_null_and_reversal(self):
        a=p.oracle('reactive',1,p.WORLDS['positive'])-p.oracle('reactive',0,p.WORLDS['positive'])
        b=p.oracle('reactive',1,p.WORLDS['null'])-p.oracle('reactive',0,p.WORLDS['null'])
        c=p.oracle('reactive',1,(.28,.06))-p.oracle('reactive',0,(.28,.06))
        self.assertGreater(a,.03);self.assertAlmostEqual(b,0,places=13);self.assertAlmostEqual(a,-c,places=13)
    def test_candidate_equal_arm_and_no_acquisition(self):
        q=(.35,.20,.86,.65,0.,0.)
        self.assertEqual(p.candidate(q,'reactive',1,9401,1000),p.candidate(q,'reactive',0,9401,1000))
        self.assertEqual(p.candidate(q,'reactive',1,9401,1000),p.candidate(q,'reactive',1,9401,1000))
if __name__=='__main__': unittest.main()
