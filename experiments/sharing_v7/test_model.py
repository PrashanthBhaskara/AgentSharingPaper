"""Tests on controlled fixtures, without any held-out labels or model calls."""
import copy
import math
import unittest

import numpy as np
from scipy.optimize import check_grad
from scipy.stats import ttest_ind

from .analyze import paired,sequence
from .bank import ACTIONS, BANK, REG, SEND, read
from .design import choose_proposals
from .fit import case_from, cluster_draws, fit, likelihood, ridge
from .router import choose, encode, forward, predict, route, threshold, validate
from .score import truth_score


def example():
    r=read(REG)[0]
    _,offers=choose_proposals(read(BANK)[0],'ABCA')
    case=case_from(r,offers)
    a=case['records'][0]
    case['records'][1]=dict(a,kind='R')
    for p,kind in zip(case['records'][2:],'TX',strict=True):
        p.update(kind=kind,r1=70,r2=50,raw_r1=.7,raw_r2=.5)
    validate(case)
    return case


def fixture(case,no_adoption=False):
    rows=[]
    for i in range(8):
        labels={m:0 if no_adoption or m[1]=='0' else 2 for m in ACTIONS}
        rows.append(dict(task=str(i),cluster=str(i//2),corpus=str(i//4),case=case,
                    gain={m:int(bool(j))*.01 for m,j in labels.items()},decision=labels))
    return rows


class Router(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case=example()
        cls.model=fit(fixture(cls.case),reps=3)

    def test_choice_gradient(self):
        rng=np.random.default_rng(22)
        z=rng.normal(size=(4,3,6))
        valid=np.array([[1,0,1],[1,1,0],[1,0,1],[0,0,0]],bool)
        args=z,valid,np.array([1,2,3,0])
        err=check_grad(lambda w:likelihood(w,*args)[0],lambda w:likelihood(w,*args)[1],rng.normal(size=6))
        self.assertLess(err,1.e-5)

    def test_mask_and_exact_copy(self):
        valid,u,x,_,_=encode([self.case])
        p,g,mu=forward(valid,u,x,self.model)
        self.assertTrue((p[:,0]==0.).all() and (p[~valid]==0.).all())
        self.assertTrue((p.sum(axis=1)<=1.+1.e-12).all() and (p>=0.).all())
        self.assertEqual(mu[0],0.)
        self.assertTrue(np.allclose(mu,.01*p.sum(axis=1)))
        self.assertTrue(np.allclose(g[valid],.01))
        self.assertEqual(self.model['switches'],32)

    def test_zero_and_tie(self):
        m=fit(fixture(self.case,True),reps=3)
        output=route(self.case,m)
        self.assertEqual(output['policies']['two_stage'],'000')
        self.assertEqual(output['policies']['uncertain'],'111')
        self.assertEqual(choose([0.,1.,1.,0.,1.,1.,1.,1.]),'100')
        self.assertEqual(output['scores']['111']['paired_sd'],0.)
        self.assertEqual(ridge(np.zeros((0,3)),np.zeros(0))['coef'],[0.,0.,0.])

    def test_statistical_rule(self):
        case=copy.deepcopy(self.case)
        self.assertEqual(threshold(case,1),'011')
        self.assertEqual(threshold(case,1,True),'010')
        case['records'][2].update(raw_r2=.353553,r2=35)
        case['records'][3].update(raw_r2=-.8,r2=-80)
        self.assertEqual(threshold(case,'all'),'011')
        self.assertEqual(threshold(case,1),'000')
        case['records'][2]['raw_r2']=.353554
        self.assertEqual(threshold(case,1),'010')

    def test_no_extra_inputs(self):
        for key in ('task','cluster','corpus','answer','mask','selected','deploy','gain'):
            with self.assertRaises(ValueError):
                route(dict(self.case,**{key:1}),self.model)
        for name,value in [('probe',1),('wins',9),('raw_r1',math.nan)]:
            case=copy.deepcopy(self.case)
            case['records'][2][name]=value
            with self.assertRaises(ValueError):
                validate(case)

    def test_choice_utility(self):
        case=copy.deepcopy(self.case)
        q=predict([case,self.case],self.model)
        self.assertEqual(q[0],q[1])
        for mask in SEND:
            s=q[0]['scores'][mask]
            self.assertAlmostEqual(s['expected'],sum(s['p_'+j]*s['g_'+j] for j in 'BCD'))
            self.assertAlmostEqual(s['switch'],sum(s['p_'+j] for j in 'BCD'))

    def test_bootstrap(self):
        rows=fixture(self.case)
        draws=cluster_draws(rows,32,1234)
        self.assertEqual(draws.shape,(32,8))
        self.assertTrue((draws[:,::2]+1==draws[:,1::2]).all())
        self.assertTrue((draws[:,:4]<4).all() and (draws[:,4:]>=4).all())


class Inference(unittest.TestCase):
    def test_gate(self):
        estimates={'always':dict(gain=.01,one_sided_p=.12),'frozen':dict(gain=.02,one_sided_p=.003)}
        sequence(estimates)
        self.assertEqual(estimates['frozen']['sequence_p'],.12)
        self.assertFalse(estimates['frozen']['superior'])
        self.assertEqual(paired(np.zeros((2,6)))['one_sided_p'],1.)

    def test_student_and_sign(self):
        x=np.array([[1.,-2.,0.,0.,1.,2.],[2.,1.,0.,-2.,0.,1.]])
        out=paired(x)
        self.assertAlmostEqual(out['one_sided_p'],ttest_ind(x[0],-x[1],equal_var=False,
                               alternative='greater').pvalue)
        self.assertAlmostEqual(out['one_sided_p'],1-paired(-x)['one_sided_p'])
        self.assertEqual(out['pairs'],12)
        self.assertLess(out['loo_min'],out['gain'])

    def test_reference(self):
        y=[0,1]*10
        key=dict(y=y,prob=[[y],[[1-i for i in y]],[[.5]*20],[[.5]*20]])
        score=lambda letter:truth_score(key,[0]*4,letter)
        self.assertEqual(score('A'),{'brier':0.,'accuracy':1.})
        self.assertEqual(score('B'),{'brier':1.,'accuracy':0.})
        self.assertEqual(score('C'),{'brier':.25,'accuracy':.5})
