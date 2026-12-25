"""Regression tests and deliberately perturbed inputs. Run in this directory."""
import copy
from pathlib import Path
import unittest
import json
import numpy as np
from check import info, parity, gradient, horizon


class TestAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(__file__).with_name('evidence.json').read_text())

    def test_fragment_gram_matches_schmidt_values(self):
        n, r, f = 3, 3, .92
        M=np.full((r,5), np.sqrt((1-f)/4))
        for i in range(r):
            M[i,i]=np.sqrt(f)
        psi=np.array([np.einsum('a,b,c->abc',x,x,x) for x in M])/np.sqrt(r)
        def entropy(mat):
            p=np.linalg.svd(mat,compute_uv=False)**2
            return -(p*np.log(np.maximum(p,1e-100))).sum()
        s=entropy(psi.reshape((r,-1)))
        sf=entropy(psi.reshape((5*r,-1)))
        t=entropy(psi.swapaxes(0,1).reshape((5,-1)))
        self.assertAlmostEqual(s+t-sf,info(r,n,f,1),places=12)

    def test_complement_does_not_prove_flatness(self):
        # The mean is S(S) even if different fragments carry very different information.
        seq=[info(5,5,.5,m) for m in range(1,5)]
        self.assertAlmostEqual(np.mean(seq),info(5,5,.5,5)/2)
        self.assertGreater(max(seq)-min(seq),.1)

    def test_false_exponent_detected(self):
        data=copy.deepcopy(self.data['ladder_base']['data'])
        data['part1c_summary_exponents']['global_full_proj_r1']['alpha_base5']+=.01
        with self.assertRaises(AssertionError):
            gradient(data)

    def test_false_ratio_detected(self):
        src=copy.deepcopy(self.data['horizon_base'])
        src['data']['part2b_syk_d2_N6']['theta_dyn_mean']*=1.02
        with self.assertRaises(AssertionError):
            horizon(src)

    def test_sine_breaks_conservation(self):
        for d in (3,5):
            self.assertLess(parity(d)['commutator_max'],1e-12)
            si=np.diag(np.sin(2*np.pi*np.arange(d)/d))
            R=np.eye(d)[(-np.arange(d))%d]
            self.assertGreater(np.max(abs(si@R-R@si)),1.)

    def test_archived_denominator_threshold(self):
        out=horizon(self.data['horizon_base'])['groups']['part2b_syk_scrambling']
        self.assertEqual(out['lower_bound_above_one_pct'],6)
        self.assertEqual(out['below_one_pct'],0)
        self.assertEqual(out['count'],7)


if __name__=='__main__':
    unittest.main()
