import unittest
import numpy as np
import pandas as pd
from selection_dynamics import synthetic, selection_audit, bound_fit, skill_pass, CAP
from mechanisms import bkt_pass

class SelectionTests(unittest.TestCase):
    def test_known_selection_bias(self):
        r=synthetic(2026,20000)
        self.assertEqual(r,synthetic(2026,20000))
        self.assertGreater(r['selected_gain']-r['replay_gain'],.04)
        self.assertLess(abs(r['full_gain']-r['replay_gain']),.02)
    def test_selection_groups(self):
        rows=[];out=[]
        for u in range(120):
            long=u>=60
            rows.extend([(u,0)]*(6 if long else 3))
            out.extend([0,0,0,1,1,1] if long else [1,1,1])
        a=selection_audit(pd.DataFrame(rows,columns=['user_id','skill_id']),np.array(out))
        self.assertEqual(a['reach6_by_first3']['0']['reach6'],1)
        self.assertEqual(a['reach6_by_first3']['3']['reach6'],0)
        self.assertEqual(a['balanced_curve'],[0,0,0,1,1,1])
    def test_bounded_coefficient(self):
        r=np.random.default_rng(10);x=r.normal(size=(300,9));y=(x[:,5]>0).astype(int)
        w=bound_fit(x,y);self.assertGreaterEqual(w[6],0);self.assertLessEqual(w[6],CAP+1e-12)
    def test_pooled_equivalence_and_outcome_isolation(self):
        d=pd.DataFrame({'user_id':[1,1,1,2,2,2],'skill_id':[7,8,7,8,7,8]})
        u=d.user_id.to_numpy();k=pd.factorize(d.skill_id)[0];z=np.linspace(-1,1,6);y=np.array([0,1,1,0,0,1]);r=np.random.default_rng(1).random(6)
        t=np.array([.3,.3,.2,.2,.2,.1,.5]);a=(u,k,z,y)
        p,v=skill_pass(d,a,t,{},r,False);q,w=bkt_pass(*a,r,t,False)
        np.testing.assert_allclose(p,q,atol=1e-12);np.testing.assert_array_equal(v,w)
        p,v=skill_pass(d,a,t,{},r,True);q,w=skill_pass(d,(u,k,z,1-y),t,{},r,True)
        np.testing.assert_allclose(p,q,atol=1e-12);np.testing.assert_array_equal(v,w)
if __name__=='__main__':unittest.main()
