import unittest
import numpy as np
import discovery as d
class DiscoveryTests(unittest.TestCase):
    def test_fixed_exact(self):
        for w in d.BANK:
            for n in (2,4,8):
                q=1-(1-np.array([.2,.55]))*(1-w['T'])**(n//2)
                for delay in (0,1):
                    self.assertAlmostEqual(d.expected(w,('A','fixed',n,delay)),.2+.66*q.mean()*(w['r'] if delay else 1),places=12)
    def test_anchor_and_certificate(self):
        p,e=d.matrices(); B=[i for i,x in enumerate(d.DESIGNS) if x[0]=='B']; I=[i for i,x in enumerate(d.DESIGNS) if x[-1]==0]
        np.testing.assert_allclose(p[:18,B],np.broadcast_to(p[0,B],(18,len(B))),atol=1e-12)
        np.testing.assert_allclose(p[6,I],p[10,I],atol=1e-12)
        self.assertLess(e[6],-.05);self.assertGreater(e[10],.05)
    def test_likelihood_and_values(self):
        p,e=d.matrices();l,h,delta=d.setup(p,e);post=np.full((2,18),1/18)
        np.testing.assert_allclose(l.sum(-1),1)
        for m in ('eig','sign_mi','evsi'):
            v=d.values(post,l,h,delta,m);self.assertEqual(v.shape,(2,24));self.assertGreaterEqual(v.min(),-1e-12)
            # B probabilities are identical for the bank: no information.
            self.assertLess(abs(v[:,12:]).max(),1e-12)
        out=d.posterior_update(post,l,np.array([0,23]),np.array([4,8]));np.testing.assert_allclose(out.sum(1),1);np.testing.assert_allclose(out[1],post[1])
    def test_adaptive_independent_latent_mc(self):
        rng=np.random.default_rng(8001);n=100000;w=d.BANK[10];state=rng.random((n,2))<np.array([.2,.55]);rows=np.arange(n);k=np.zeros(n,int);y=np.ones(n,bool)
        for t in range(8):
            k=np.where(y,t%2,k);q=state[rows,k];base=np.where(q,.86,.2);odds=base/(1-base)*np.exp(w['s']);y=rng.random(n)<odds/(1+odds);state[rows,k]=q|(rng.random(n)<w['T'])
        obs=.2+.66*state.mean()*w['r'];self.assertLess(abs(obs-d.expected(w,('A','reactive',8,1))),.004)
    def test_audit_union_bound(self):
        n=16*np.arange(1,33);rad=np.sqrt(np.log(128/.05)/(2*n));self.assertAlmostEqual(2*sum(2*np.exp(-2*n*rad**2)),.05,places=12)
if __name__=='__main__': unittest.main()
