"""Synthetic policy and leakage checks. No model inference, file writes or real labels."""
import math
import unittest
from unittest.mock import patch

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from .design import ARMS, SETTINGS, line, variant
from .fit import compute, forecasts, train
from .router import features, route, passes


def fixture(i,arm):
    m,e=SETTINGS[i%4]
    n=(150,375)[i%2]
    def p(j,a,b,form='linear'):
        return dict(feature=f'x{j:03d}',form=form,find=f'{a:+.4f}',check=f'{b:+.4f}',n=n)
    note=p(100,-.31,-.25)
    other=p(3,.26,.16+(i%5)*.02,'tanh__')
    alt=p(42,.16,-.03 if i%3 else .05,'square')
    return dict(model=m,effort=e,base_one=line(p(1,.11,.12)),base_two=line(p(2,.18,.17)),
                note=line(note),inbound=dict(exact=line(note),rewrite=variant(note),
                                             peer=line(other),alternate=line(alt))[arm])


def examples():
    gains=dict(peer=.12,alternate=-.02,exact=-.01,rewrite=.01)
    return [dict(task=f'cal{i}',arm=a,fold=i%3,gain=gains[a]+i*.0001,case=fixture(i,a))
            for i in range(96) for a in ARMS[1:]]


class RouterTests(unittest.TestCase):
    def test_schema(self):
        case=fixture(0,'exact')
        for k in ('task','arm','val','risk','noise_variance','stratum','unknown'):
            with self.assertRaises(ValueError):
                features(dict(case,**{k:0}))
        for key,val in [('model','arbitrary'),('effort','medium'),('inbound','malformed'),
                        ('inbound',case['inbound'].replace('0.3100','0.3111')),
                        ('inbound',case['inbound'].replace('150','375')),
                        ('inbound',case['inbound'].replace('0.3100','1.3100'))]:
            with self.assertRaises(ValueError):
                features(dict(case,**{key:val}))

    def test_baselines_and_boundary(self):
        model=train(examples())
        for arm,exact,new,stat in zip(ARMS[1:],(0,1,1,1),(0,0,1,1),(1,1,0,0)):
            case=fixture(0,arm)
            p=route(case,model)['policies']
            self.assertEqual((p['exact'],p['content'],p['statistical']),(exact,new,stat))
            self.assertTrue(p['always'])
            self.assertFalse(p['never'])
        self.assertFalse(passes(100,'none'))
        self.assertTrue(passes(-2,'all'))
        self.assertTrue(passes(2,2.))
        case=fixture(4,'peer')
        v=route(case,model)
        self.assertGreater(v['expected_gain'],0.)
        self.assertFalse(route(case,model,v['expected_gain'])['send'])
        self.assertTrue(route(case,model,v['expected_gain']*.5)['send'])
        for c in (-1,math.nan,math.inf):
            with self.assertRaises(ValueError):
                route(case,model,c)

    def test_sklearn(self):
        cases=examples()
        model=train(cases)
        x=np.array([list(features(r['case'])[0].values()) for r in cases])
        z=StandardScaler().fit_transform(x)
        pred=Ridge(alpha=10.,solver='svd').fit(z,[r['gain'] for r in cases]).predict(z)
        out=[r['prediction'] for r in forecasts(cases,model)]
        np.testing.assert_allclose(pred,out,atol=1e-12)
        self.assertEqual(train([dict(r,gain=0.) for r in cases])['cutoff'],'none')

    def test_untouched_test(self):
        rows=examples()
        held=[dict(r,task='new'+r['task'],gain=999) for r in rows]
        with patch(__package__+'.fit.labels',return_value=rows), \
             patch(__package__+'.fit.observations',return_value=held) as read:
            trained,oof,pred=compute()
            read.assert_called_once_with('test')
            for r in held:
                r['gain']=-999
            self.assertEqual(compute(),(trained,oof,pred))
            # Labels in one fold must never influence that fold's forecasts.
            for r in rows:
                if r['fold']==0:
                    r['gain']-=1
            _,changed,_=compute()
            self.assertEqual(oof[:128],changed[:128])
            self.assertNotEqual(oof[128:],changed[128:])


if __name__=='__main__':
    unittest.main()
