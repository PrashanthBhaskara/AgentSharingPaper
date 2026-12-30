"""Read-only invariants. No language model calls, remote requests or generated code."""
import itertools
from collections import Counter
import unittest

import numpy as np

from .design import (choose,read,REG,ARMS,SETTINGS,schedule,checkpoint,line,render,panels,
                    columns,baseline,job,build,digest,sha)


class TrialTests(unittest.TestCase):
    def test_reservation(self):
        r = read(REG)
        self.assertEqual(choose(),r)
        self.assertEqual(len(r),64)
        self.assertEqual(Counter(x['stratum'] for x in r),{k:8 for k in range(8)})
        for key in ('index','task','fingerprint','train_sha256'):
            self.assertEqual(len({x[key] for x in r}),64)

    def test_workers(self):
        scouts,receivers = [schedule(k) for k in ('scout','receive')]
        self.assertEqual(len(scouts),256)
        self.assertEqual(len(receivers),1536)
        self.assertEqual(len({j['id'] for j in scouts+receivers}),1792)
        expected = set(itertools.product([x['index'] for x in read(REG)],SETTINGS,(0,1),ARMS))
        self.assertEqual(expected,{(r['i'],(r['model'],r['effort']),r['side'],r['arm']) for r in receivers})

    def test_identical_disclosure_and_visibility(self):
        rng = np.random.default_rng(4411)
        x,y = rng.normal(size=(600,100)),rng.normal(size=600)
        for i in range(8):
            groups = columns(i)
            self.assertEqual(sorted(itertools.chain(*groups)),list(range(100)))
            views = panels(i,x,y)
            changed_x,changed_y = x.copy(),y.copy()
            changed_x[300:]=np.nan
            changed_y[300:]=np.nan
            self.assertEqual(views,panels(i,changed_x,changed_y))
            for scope,group in zip(groups,views):
                for finding in group:
                    self.assertIn(int(finding['feature'][1:])-1,scope)
            c = checkpoint(views,['A','B','C','D'])
            p = {}
            for side in (0,1):
                seen,new = c['pair'][side],c['pair'][1-side]
                for a in ARMS:
                    j=job('receive',i,side=side,arm=a)
                    p[side,a]=render(j,c)
                    text = p[side,a]
                    self.assertEqual(text.count(line(seen)),1+int(a=='repeat'))
                    self.assertEqual(text.count(new['feature']),int(a=='new'))
                silent = p[side,'silent'].rsplit('  ',1)[0]
                for a in ['new','repeat']:
                    self.assertEqual(p[side,a].rsplit('  ',1)[0],silent)
                self.assertEqual(len(p[side,'new'].encode()),len(p[side,'repeat'].encode()))
            for side in (0,1):
                self.assertEqual(p[side,'repeat'].splitlines()[-1],p[1-side,'new'].splitlines()[-1])

    def test_fit_and_truth(self):
        row=read(REG)[0]
        problem=build(row['index'])
        self.assertEqual(problem.fingerprint(),row['fingerprint'])
        t=problem.data
        x,y=t.X_train,t.y_train
        self.assertEqual(sha(x.tobytes()+y.tobytes()),row['train_sha256'])
        self.assertEqual(problem.score(problem.mean)['risk'],0)
        self.assertGreater(problem.score(np.full_like(problem.mean,y.mean()))['risk'],.2)
        h=len(y)//2
        info=checkpoint(panels(row['index'],x,y),[None]*4)
        v=baseline([t.X_val],x[h:],y[h:],info['base'])[0]
        xx=t.X_val.copy()
        for f in info['pair']:
            xx[:,int(f['feature'][1:])-1]=1e5
        w=baseline([xx],x[h:],y[h:],info['base'])[0]
        np.testing.assert_array_equal(v,w)
        self.assertTrue(np.isfinite(v).all())


if __name__=='__main__':
    unittest.main()
