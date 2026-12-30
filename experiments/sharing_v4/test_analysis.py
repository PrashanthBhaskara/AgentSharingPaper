"""Numerical, assignment and visibility tests. No checkout writes or provider calls."""
import unittest
import itertools
import numpy as np
from statsmodels.stats.multitest import multipletests

from .analyze import paired,holm
from .score import losses,relevant,build
from .design import panels,checkpoint,baseline,line,render,job


class AnalysisTests(unittest.TestCase):
    def test_variance(self):
        # Integer ramp gives exactly 6 within each row and 6/64 for the mean.
        x=np.arange(64,dtype=float).reshape(8,8)
        r=paired(x,True)
        self.assertAlmostEqual(r['gain'],31.5)
        self.assertAlmostEqual(r['se']**2,6/64)
        self.assertAlmostEqual(r['df'],56)
        self.assertEqual((r['improved'],r['harmed'],r['tied']),(63,0,1))
        self.assertEqual(paired(x-x)['p'],1.)
        r2=paired(-x,True)
        np.testing.assert_allclose(r['bootstrap'],[-q for q in r2['bootstrap'][::-1]])
        self.assertAlmostEqual(r['lo'],-r2['hi'])

    def test_multiplicity(self):
        for values in itertools.permutations([.01,.031,.04]):
            p=dict(enumerate(values))
            adj=holm(p)
            np.testing.assert_allclose([adj[k] for k in p],multipletests(values,method='holm')[1])

    def test_sums_and_oracle(self):
        p=build(3)
        t=p.data
        metrics,blocks=losses(t.y_val,p.mean,t,p.mean)
        self.assertEqual(metrics['val'],0.)
        self.assertEqual(metrics['risk'],0.)
        self.assertEqual(len(blocks['noisy']),10)
        self.assertAlmostEqual(metrics['noisy'],float(np.mean((p.mean-t.y_test)**2)))
        for term in p.key['terms']:
            q=dict(form='square' if term['type']=='gated_square' else 'linear',
                 feature=term['feature_names'][0],find=term['coef'],check=term['coef'])
            self.assertEqual(relevant(q,p.key)[1],int(term['type']!='sin_product'))
            q['check']=-term['coef']
            self.assertFalse(relevant(q,p.key)[1])

    def test_disclosure_mutations(self):
        rng=np.random.default_rng(195)
        x,y=rng.normal(size=(600,100)),rng.normal(size=600)
        groups=panels(0,x,y)
        with self.assertRaises(AssertionError):
            checkpoint([groups[0]]*4,['A']*4)
        with self.assertRaises(AssertionError):
            bad=checkpoint(groups,['B']*4)
            bad['pair'][0]=bad['base'][0]
            render(job('receive',0,side=1,arm='new'),bad)
        state=checkpoint(groups,['A','B','C','D'])
        # Verify that all arms can use any feature during fitting and that the
        # prompt contains no privileged score or generator labels.
        for a in ('silent','repeat','new'):
            text=render(job('receive',0,side=0,arm=a),state)
            self.assertIn('any of the 100 columns',text)
            self.assertNotIn('gated_square',text)
            self.assertNotIn('wide_',text)
            self.assertNotIn('risk=',text)


if __name__=='__main__':
    unittest.main()
