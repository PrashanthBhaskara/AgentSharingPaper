"""Public preflight invariants for the new episodes."""
from collections import Counter,defaultdict
import unittest

from .design import *
from .bank import CORPORA


class Protocol(unittest.TestCase):
    def test_disjoint(self):
        rows=read(REG)
        self.assertEqual(Counter(r['corpus'] for r in rows),{k:v*4 for k,v in CORPORA.items()})
        self.assertEqual(len({r['fingerprint'] for r in rows}),288)
        used=set()
        groups=defaultdict(list)
        for r,d in zip(rows,read(BANK),strict=True):
            self.assertEqual(r['task'],d['task'])
            self.assertEqual(digest(d),r['evidence'])
            self.assertEqual([len(a) for a in r['training_ids']],[16,16,16])
            self.assertEqual(len(r['test_ids']),20)
            for i in sum(r['training_ids'],r['test_ids']):
                k=(r['corpus'],i)
                self.assertNotIn(k,used)
                used.add(k)
            self.assertEqual(r['split']=='test',r['corpus'] in ('forest','pen'))
            groups[r['cluster']].append(r)
        self.assertEqual(len(used),19584)
        self.assertEqual(len(groups),72)
        self.assertEqual(len({(v[0]['corpus'],tuple(sorted([v[0]['positive'],v[0]['negative']])))
                              for v in groups.values()}),72)
        for cases in groups.values():
            self.assertEqual({r['shifts'] for r in cases},set(MASKS))
            self.assertEqual({(r['model'],r['effort']) for r in cases},set(SETTINGS))
            self.assertEqual(len({(r['positive'],r['negative']) for r in cases}),1)

    def test_jobs(self):
        scout,receiver=schedule('scout'),schedule('receive')
        self.assertEqual(len({j['id'] for j in scout+receiver}),2304)
        self.assertEqual({j['split'] for j in receiver[:CUT]},{'calibration'})
        self.assertEqual({j['split'] for j in receiver[CUT:]},{'test'})
        self.assertEqual(len({(j['task'],j['mask']) for j in receiver}),1152)

    def test_visible(self):
        b=read(BANK)
        self.assertTrue(all(set(d)=={'task','panels','probe'} for d in b))
        d=b[0]
        _,state=choose_proposals(d,['A']*4)
        for mask in MASKS:
            j={'stage':'receive','mask':mask}
            prompt=render(j,state)
            for k,key in enumerate('CD'):
                self.assertEqual(key+' (not supplied)' in prompt,mask[k]=='0')
            for w in ([0,0,0,0,0],[11,0,0,0,0],[True,1,0,0,0]):
                with self.assertRaises(AssertionError):
                    response(j,state,json.dumps(dict(zip('ABCDU',w))))
            for w in ([1,2,0,0,0],[2,4,0,0,0],[0,0,0,0,10]):
                self.assertEqual(response(j,state,json.dumps(dict(zip('ABCDU',w)))),w)
        with self.assertRaises(AssertionError):
            response(dict(stage='receive',mask='00'),state,'{"A":1,"B":1,"C":1,"D":0,"U":0}')
        self.assertEqual(choose_proposals(d,[None]*4)[0],
                         [min(range(len(g)),key=lambda k:g[k]['loss2']) for g in d['panels']])


if __name__=='__main__':
    unittest.main()
