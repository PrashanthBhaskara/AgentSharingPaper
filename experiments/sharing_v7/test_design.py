"""Assignment, evidence, compression and choice invariants. No service calls."""
from collections import Counter
from itertools import product
import unittest

from .bank import (REG,BANK,CUT,BUDGETS,SETTINGS,SPLITS,N,RECEIVERS,BRANCHES,TEST_BRANCHES,
                   read,digest)
from .design import schedule,choose_proposals,render,payload,response,width


class Protocol(unittest.TestCase):
    def test_partitions(self):
        rows=read(REG)
        obs=[(r['corpus'],i) for r in rows for i in sum(r['source_ids'],r['probe_ids']+r['test_ids'])]
        self.assertEqual(len(set(obs)),len(obs))
        self.assertEqual(len(obs),92*N)
        self.assertEqual(len({(r['corpus'],frozenset((r['positive'],r['negative']))) for r in rows}),132)
        self.assertEqual(set(Counter(r['cluster'] for r in rows).values()),{2})
        for split,n in zip(SPLITS,[96,168],strict=True):
            sub=[r for r in rows if r['split']==split]
            self.assertEqual(len(sub),n)
            self.assertEqual(sum(r['shifts'].count('1') for r in sub),n*3//2)
            self.assertEqual(Counter((r['budget'],(r['model'],r['effort'])) for r in sub),
                             {k:n//8 for k in product(BUDGETS,SETTINGS)})
        for a,b in zip(rows[::2],rows[1::2],strict=True):
            self.assertEqual(a['cluster'],b['cluster'])
            self.assertTrue(all(x!=y for x,y in zip(a['shifts'],b['shifts'])))
            self.assertEqual([a['budget'],b['budget']],list(BUDGETS))

    def test_schedule(self):
        s=schedule('scout')
        jobs=schedule('receive')
        self.assertEqual(len({j['id'] for j in s+jobs}),4*N+RECEIVERS)
        self.assertEqual(Counter(j['mask'] for j in jobs[:CUT]),{k:96 for k in BRANCHES})
        self.assertEqual(Counter(j['mask'] for j in jobs[CUT:]),{k:168 for k in TEST_BRANCHES})
        self.assertEqual({j['split'] for j in jobs[:CUT]},{'calibration'})
        self.assertEqual({j['split'] for j in jobs[CUT:]},{'test'})

    def test_compression(self):
        for r,b in zip(read(REG),read(BANK),strict=True):
            self.assertEqual(digest(b),r['evidence'])
            self.assertEqual(len({digest(p) for g in b['panels'][1:] for p in g}),9)
            for letter in 'ABC':
                _,state=choose_proposals(b,[letter]*4)
                for m in TEST_BRANCHES:
                    msg=payload(state,m)
                    self.assertLessEqual(len(msg.encode()),144 if m=='wide' else b['budget'])
                    self.assertEqual(len(msg.splitlines()),3 if m in ('wide','repeat') else m.count('1'))
                def prompt(m):
                    return render(dict(stage='receive',task=b['task'],mask=m),state)
                self.assertEqual(prompt('111'),prompt('repeat'))
                self.assertEqual(len(set(map(prompt,BRANCHES))),8)
                self.assertEqual(payload(state,'000'),'')
        self.assertEqual(width(48,'111'),16)
        self.assertEqual(width(96,'111'),32)

    def test_visibility(self):
        j=dict(stage='receive',mask='010')
        for c in 'ABCD':
            raw='{"choice":"'+c+'"}'
            if c in 'AC':
                self.assertEqual(response(j,None,raw),c)
            else:
                with self.assertRaises(AssertionError):
                    response(j,None,raw)
