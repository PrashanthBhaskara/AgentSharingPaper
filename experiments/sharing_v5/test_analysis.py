"""Check stratification, policy reconstruction and paired variance on small arrays."""
import unittest

import numpy as np
from scipy.stats import t
from statsmodels.stats.multitest import multipletests

from .analyze import paired, policy_summary, holm, task_scores
from .design import ARMS


class Statistics(unittest.TestCase):
    def test_bootstrap_and_strata(self):
        values=np.arange(96.).reshape(8,12)
        m=paired(values,True)
        self.assertAlmostEqual(m['gain'],47.5)
        self.assertAlmostEqual(m['se'],np.sqrt(13/96))
        self.assertAlmostEqual(m['df'],88.)
        self.assertAlmostEqual(m['hi'],47.5+t.ppf(.975,88)*np.sqrt(13/96))
        self.assertAlmostEqual(m['loo_min'],47.5-.5/8)
        self.assertAlmostEqual(m['loo_max'],47.5+.5/8)
        self.assertLess(m['bootstrap'][0],m['gain'])
        self.assertGreater(m['bootstrap'][1],m['gain'])
        self.assertEqual(paired(values*0)['p'],1.)
        self.assertEqual(paired(np.ones_like(values))['lo'],1.)

    def test_holm(self):
        p=[.06,.015,.013,.004,.98,.00005]
        actual=holm(dict(enumerate(p)))
        np.testing.assert_allclose([actual[i] for i in range(6)],multipletests(p,method='holm')[1])

    def test_shared_control(self):
        rows=[]
        for j,arm in enumerate(ARMS[1:]):
            rows.append(dict(task='toy',stratum=0,model='m',effort='e',arm=arm,silent=1.,
                valid_task=1,gain=[-.1,.0,.2,-.1][j],prediction=[-.01,-.01,.08,.01][j],
                support_z=3-j,never=0,always=1,content=int(j>1),exact=int(j>0),
                statistical=int(j<2),filtered=int(j==2),ridge=int(j>1)))
        score=task_scores(rows)[0]
        self.assertEqual(score['chosen'],'peer')
        self.assertEqual(score['rank'],'peer')
        self.assertAlmostEqual(score['ridge'],.025)
        self.assertAlmostEqual(score['always'],0.)
        values=policy_summary(rows,.01)
        self.assertEqual(values['ridge']['sends'],1)
        self.assertAlmostEqual(values['ridge']['net'],.0475)
        self.assertAlmostEqual(values['always']['net'],-.01)


if __name__=='__main__':
    unittest.main()
