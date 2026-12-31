"""Protocol invariants independent of any model call or test label."""
import unittest
from collections import Counter
from .design import (REG, PRIOR, read, choose, ARMS, SETTINGS, CUT, panels, build, render,
                     schedule, check_previous, make_state, packet, line, job)


class Protocol(unittest.TestCase):
    def test_split(self):
        rows=read(REG)
        self.assertEqual(choose(),rows)
        check_previous(rows)
        for key in ('fingerprint','train_sha256','index','task'):
            self.assertEqual(len({r[key] for r in rows+read(PRIOR/'RESERVED_v4.json')}),256)
        self.assertEqual(Counter((r['split'],r['stratum'],r['model'],r['effort']) for r in rows),
            {(split,s,m,e):3 for split in ('calibration','test') for s in range(8) for m,e in SETTINGS})
        self.assertEqual(Counter(r['fold'] for r in rows),{None:96,0:32,1:32,2:32})
        self.assertEqual(set(Counter((r['split'],r['stratum'],r['side']) for r in rows).values()),{6})

    def test_schedule(self):
        a,b=schedule('scout'),schedule('receive')
        self.assertEqual(len({j['id'] for j in a+b}),1728)
        self.assertEqual(CUT,480)
        self.assertEqual({j['split'] for j in b[:CUT]},{'calibration'})
        self.assertEqual({j['split'] for j in b[CUT:]},{'test'})
        self.assertEqual(len({(j['i'],j['arm']) for j in b}),960)

    def test_packet(self):
        for row in read(REG)[:4]:
            i=row['index']
            t=build(i).data
            raw=panels(i,t.X_train,t.y_train)
            for choices in [list('ABCD'),[None]*4]:
                x=make_state(row,raw,choices)
                a,b,c,d=[packet(x,arm) for arm in ARMS[1:]]
                self.assertEqual(a,line(x['note']))
                self.assertNotEqual(a,b)
                self.assertEqual(sorted(a.split()),sorted(b.split()))
                self.assertEqual(len(set(map(len,[a,b,c,d]))),1)
                silent=render(job('receive',i,arm='silent'),x)
                self.assertNotIn(c,silent)
                self.assertNotIn(d,silent)
                for arm in ARMS[1:]:
                    self.assertEqual(render(job('receive',i,arm=arm),x),silent.replace('(none)',packet(x,arm)))


if __name__=='__main__':
    unittest.main()
