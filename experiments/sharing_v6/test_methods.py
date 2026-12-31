"""Synthetic labels and pre-delivery evidence only. No access to experimental answers."""
from collections import Counter
import csv
import io
import json
from unittest import TestCase,main
from unittest.mock import patch

import numpy as np
from scipy.stats import t
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from . import analyze,fit,router
from .design import read, REG, BANK, MASKS, SEED, choose_proposals
from .score import truth_score,csv_text


def fixtures():
    rows=[]
    for j,(meta,bank) in enumerate(zip(read(REG),read(BANK),strict=True)):
        _,state=choose_proposals(bank,list('ABAB'))
        case=fit.case_from(meta,state)
        # Invented performance numbers, independent of any evaluation label.
        gain={'11':0.,'10':.01*(j%6-2),'01':.02*(j%5-2),'00':-.01}
        rows.append(dict(case=case,gain=gain,**{k:meta[k] for k in ('task','cluster','corpus','split')}))
    return rows[:120],rows[120:]


class Routing(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train,cls.test=fixtures()
        cls.model=fit.fit(cls.train,reps=20)

    def case(self):
        return json.loads(json.dumps(self.test[0]['case']))

    def test_guard(self):
        for k in ('brier','y','task','mask','test','corpus','cluster','selected'):
            with self.assertRaises(ValueError):
                router.route(dict(self.case(),**{k:1}),self.model)
        for k,v in [('accuracy',1),('r2',np.nan),('positive',17),('shifted',1)]:
            data=self.case()
            data['records'][0][k]=v
            with self.assertRaises(ValueError):
                router.route(data,self.model)

    def test_v5_rule(self):
        case=self.case()
        a,b,c,d=case['records']
        c.update(r1=.7,r2=.36,id='new1')
        d.update(r1=.7,r2=.35,id='new2')
        self.assertEqual(router.threshold(case,1.),'10')
        d.update(r2=-.99)
        self.assertEqual(router.threshold(case,1.),'10')
        case['records'][2]=dict(a)
        self.assertEqual(router.threshold(case,'all'),'01')
        self.assertEqual(router.threshold(case,1.),'00')
        case['records'][3]=dict(b)
        self.assertEqual(router.threshold(case,'all'),'00')

    def test_conservative_tie(self):
        m=self.model
        n=len(m['coef'])
        z=dict(m,bootstrap_cov=np.zeros((n+1,n+1)).tolist(),coef=[0.]*n,intercept=0.)
        self.assertEqual(router.route(self.case(),z)['send'],'11')
        z['intercept']=.01
        self.assertEqual(router.route(self.case(),z)['send'],'10')
        z['bootstrap_cov'][0][0]=.0004
        d=router.route(self.case(),z)
        self.assertEqual(d['policies']['mean_only'],'10')
        self.assertEqual(d['send'],'11')

    def test_full_cluster_bootstrap(self):
        draws=fit.cluster_draws(self.train,20,SEED)
        for indices in draws:
            data=[self.train[i] for i in indices]
            self.assertEqual(Counter(r['corpus'] for r in data),{'beans':60,'sat':60})
            self.assertTrue(all(n%4==0 for n in Counter(r['cluster'] for r in data).values()))
        test=np.array([list(router.features(self.case(),m).values()) for m in router.ACTIONS])
        def predict(indices):
            x,y=[],[]
            for i in indices:
                for m in router.ACTIONS:
                    x.append(list(router.features(self.train[i]['case'],m).values()))
                    y.append(self.train[i]['gain'][m])
            scale=StandardScaler()
            est=Ridge(alpha=10.,solver='svd').fit(scale.fit_transform(x),y)
            return est.predict(scale.transform(test))
        scores=router.route(self.case(),self.model)['scores']
        np.testing.assert_allclose(predict(range(120)),[scores[k]['gain'] for k in router.ACTIONS],atol=1.e-10)
        sd=np.std([predict(idx) for idx in draws],axis=0,ddof=1)
        np.testing.assert_allclose(sd,[scores[k]['sd'] for k in router.ACTIONS],atol=1.e-10)

    def test_unseen_outcomes(self):
        train,test=fixtures()
        run=fit.fit
        with patch.object(fit,'calibration',return_value=train),patch.object(fit,'observations',return_value=test), \
             patch.object(fit,'fit',side_effect=lambda rows,s=SEED:run(rows,s,reps=8)):
            old=fit.compute()
            for r in test:
                r['gain']={k:99. for k in MASKS}
            self.assertEqual(old,fit.compute())
            excluded={r['task'] for r in old[1] if r['fold']==0}
            for r in train:
                if r['task'] in excluded:
                    r['gain']['00']=88.
            new=fit.compute()
            self.assertEqual(new[1][:40],old[1][:40])
            self.assertNotEqual(new[2],old[2])

    def test_brier_score(self):
        key=dict(y=[0,1]*10,prob=[[[0,1]*10],[[1,0]*10],[[.5,.5]*10],[[.5,.5]*10]])
        risk=lambda w:truth_score(key,[0]*4,w)
        self.assertEqual(risk([1,0,0,0,0]),dict(brier=0.,accuracy=1.))
        self.assertEqual(risk([0,1,0,0,0]),dict(brier=1.,accuracy=0.))
        self.assertEqual(risk([3,3,0,0,0]),risk([0,0,0,0,1]))
        self.assertEqual(risk([0,0,0,0,1])['brier'],.25)
        with self.assertRaises(AssertionError):
            risk([0]*5)


class Inference(TestCase):
    def test_one_sided(self):
        x=np.tile(np.arange(21.),(2,1))
        better=analyze.paired(x)
        self.assertAlmostEqual(better['se'],x[0].std(ddof=1)/np.sqrt(42))
        self.assertAlmostEqual(better['df'],40)
        self.assertAlmostEqual(better['lower95'],10-t.ppf(.95,40)*better['se'])
        self.assertAlmostEqual(better['one_sided_p'],better['two_sided_p']/2)
        worse=analyze.paired(-x)
        self.assertGreater(worse['one_sided_p'],.99)
        self.assertEqual(analyze.paired(x*0)['one_sided_p'],1.)
        pairs=dict(always=worse,frozen=better)
        analyze.sequence(pairs)
        self.assertFalse(pairs['always']['superior'])
        self.assertFalse(pairs['frozen']['superior'])

    def test_end_to_end(self):
        train,held=fixtures()
        model=fit.fit(train,reps=12)
        decisions=list(csv.DictReader(io.StringIO(csv_text(fit.forecasts(held,model)))))
        index={r['task']:r for r in read(REG)}
        jobs=[]
        for r in held:
            for m in MASKS:
                jobs.append(dict(task=r['task'],mask=m,model=index[r['task']]['model'],
                    effort=index[r['task']]['effort'],status='ok',brier=.25-r['gain'][m],accuracy=.75,
                    input_tokens=5,output_tokens=4,turns=1,seconds=4,cached_tokens=0,
                    reconnects=0,rate_limits=0,reasoning_tokens=0))
        with patch.object(analyze,'load',side_effect=lambda p:decisions if p.name=='decisions.csv' else jobs):
            record,per_task,per_gain=analyze.summarize('test')
        self.assertEqual(record['pairs'],42)
        self.assertEqual(len(per_task.splitlines()),169)
        self.assertEqual(len(per_gain.splitlines()),505)
        self.assertEqual(record['policies']['always']['sent'],336)
        self.assertEqual(record['policies']['always']['brier'],.25)
        self.assertEqual(record['policies']['never']['brier'],.26)
        json.dumps(record,allow_nan=False)


if __name__=='__main__':
    main()
