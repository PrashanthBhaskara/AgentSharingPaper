"""No-inference contract, paired analysis and deliberate failure tests.

Run python -B -m unittest experiments.sharing_v2.test_study -v
"""
from datetime import datetime, timezone
import io
import csv
import itertools
import math
import unittest

import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import TTestPower

from .design import (BLOCKS, SEED, LETTERS, TEMPLATES, NAMES, MODES, MODELS, EFFORTS, case,
                     generate, schedule, prompt, digest, sha)
from .dispatch import choices, parse
from .inference import contrasts, holm, estimate
from .sizing import power, required
from .policy import train, visible
from .records import csv_text, credit_units, audit_table
from .analyze import reduce_scores, analyze


def fixture():
    """48 artificial blocks with a known benefit in the fresh stratum only."""
    group=[dict(key="toy"+str(i),mode=MODES[i%3],options=list(LETTERS),
                local=[[.1,.1],[.2,.2],[.04,.04],[.03,.01],[.05,.10]],
                peer=[[.3,.3],[.1,.2],[.1,.1],[.26,.09],[.1,.1]],
                selected=[0,1,2,3,4,5],risk=[.1,.3,.5,.8,.9,1.],
                noisy=[.6,.8,1.,1.3,1.4,1.5],raw=[.1,.3,.5,.8,.9,1.]) for i in range(6)]
    groups={b:[dict(x,key=x["key"]+"-"+str(b)) for x in group] for b in range(BLOCKS)}
    for b in groups:
        for q,c in enumerate(groups[b]):
            c["local"]=[v[:] for v in c["local"]]
            c["local"][0]=[.1,b/100]
            c["risk"]=[.1+b/1000,.3,.5,.8,.9,1.]
    jobs=schedule()
    rows=[]
    for j in jobs:
        response="AAAAAA" if j['stage']=='sender' else "ABBABB" if j['arm']=="share" else "BBBBBB"
        text=prompt(j,groups[j["b"]],"AAAAAA")
        rows.append(dict(**j,result=response,prompt_sha256=sha(text.encode()),response_sha256=digest(j),
            input_tokens=100,cached_tokens=10,output_tokens=50,reasoning_tokens=9,status='ok',
            start="2026-12-01T00:00:00+00:00",finish="2026-12-01T00:00:01+00:00",seconds=1,
            rate_units=credit_units(j['model'],dict(input_tokens=100,cached_input_tokens=10,output_tokens=50))))
    return rows,groups


class DesignTests(unittest.TestCase):
    def test_design(self):
        assignments=schedule()
        self.assertEqual(len(assignments),496)
        self.assertEqual(len({j["id"] for j in assignments}),496)
        for b in range(48):
            subset=[j for j in assignments if j["stage"]=="receiver" and j["b"]==b]
            combos=list(itertools.product(MODELS,EFFORTS,("silent","share")))
            self.assertCountEqual([(x["model"],x["effort"],x["arm"]) for x in subset],
                                  combos*(2 if b%6==5 else 1))

    def test_new_fixture_and_blinding(self):
        tasks=generate(8388)
        self.assertEqual(digest(tasks),digest(generate(8388)))
        self.assertCountEqual([x["mode"] for x in tasks],list(MODES)*2)
        j={"arm":"silent","stage":"receiver"}
        no=prompt(j,tasks,"ABCDEF")
        alt=[dict(x,risk="DO_NOT_SEND",beta="secret",noisy="private",peer="unseen") for x in tasks]
        self.assertEqual(prompt(j,alt,None),no)
        yes=prompt(dict(j,arm="share"),tasks,"ABCDEA")
        self.assertEqual(sum(a!=b for a,b in zip(no.splitlines(),yes.splitlines())),6)
        self.assertEqual(prompt(dict(j,arm="share"),tasks,None),no)

    def test_dataset_and_validation(self):
        for i,c in enumerate(generate(8389)):
            self.assertEqual(c['local']==c['peer'],c['mode']=='repeated')
            self.assertEqual(len(set(c['sources'])),5-int(c['mode']=='repeated'))
            for k in range(5):
                self.assertEqual(c["selected"][k],k if c["val"][k]<c["val"][5] else 5)
                self.assertEqual(c['risk'][k],c["raw"][c["selected"][k]])
            self.assertTrue(np.isfinite(c["raw"]).all())

    def test_invalid_and_tool_use(self):
        with self.assertRaises(AssertionError):
            choices('{"q1":"F"}')
        r=b'{"type":"item.completed","item":{"type":"agent_message","text":"{}"}}\n{"type":"turn.completed","usage":{"input_tokens":1}}\n'
        self.assertEqual(parse(r,0)["status"],"malformed")
        self.assertEqual(parse(r+b'{"type":"item.completed","item":{"type":"tool"}}\n',0)["status"],"hold")
        self.assertEqual(parse(b"",1)["status"],"hold")

    def test_credit_formula(self):
        u=dict(input_tokens=1000000,cached_input_tokens=400000,output_tokens=100000)
        self.assertAlmostEqual(credit_units(MODELS[0],u),2.85)
        self.assertAlmostEqual(credit_units(MODELS[1],u),224.)
        self.assertIsNone(credit_units(MODELS[1],None))


class StatisticalTests(unittest.TestCase):
    def test_t_and_holm(self):
        x=np.random.default_rng(778).normal(size=48)
        self.assertAlmostEqual(estimate(x)["p"],stats.ttest_1samp(x,0).pvalue)
        p=[.047,.001,.26,.07,.003,.1,.1,.87]
        np.testing.assert_allclose(holm(p),multipletests(p,method="holm")[1])
        self.assertIsNone(estimate([1.0]*48)["p"])

    def test_noncentral_power(self):
        self.assertEqual(power(48,0),.05)
        for d in (.10,.2,.4,.6,.8):
            n=TTestPower().solve_power(effect_size=d,power=.8,alpha=.05)
            self.assertEqual(required(1.,d),math.ceil(n))
            self.assertAlmostEqual(power(48,d),TTestPower().power(d,48,.05),places=8)
        self.assertGreater(power(48,1.5789473684210527),.9999)
        self.assertEqual(required(.1,.02),199)

    def test_sign_and_factorial_interactions(self):
        modes=np.array([list(MODES)*2]*48)
        r=np.zeros((48,6,2,2,2))
        for m,e,a in itertools.product(range(2),repeat=3):
            r[:,:,m,e,a]=20-2*m-e-a*(1+2*m+3*e+4*m*e)
        stats_,blocks=contrasts(r,modes)
        self.assertEqual(len(blocks),48)
        self.assertAlmostEqual(stats_["primary"]["mean"],4.5)
        for k,w in zip(stats_["secondary"],[4,3.5,2,4,5,4,0,0]):
            self.assertAlmostEqual(stats_["secondary"][k]["mean"],w)

    def test_holdout(self):
        rng=np.random.default_rng(13)
        x=rng.normal(size=(48,6,2,2,18))
        y=rng.normal(size=(48,6,2,2))
        pr,fit=train(x,y)
        y[32:]+=100
        again,fit2=train(x,y)
        self.assertEqual(fit,fit2)
        np.testing.assert_array_equal(pr,again)

    def test_complete_evaluation_with_known_truth(self):
        rows,cases=fixture()
        summary,tables=analyze(rows,cases)
        self.assertAlmostEqual(summary["primary"]["mean"],(.2-.0235)/3)
        self.assertEqual(summary["primary"]["n"],48)
        self.assertEqual(summary["policy"]["test_blocks"],16)
        self.assertEqual(len(tables["paired.csv"]),1152)
        self.assertEqual(len(tables["receiver_scores.csv"]),2688)
        self.assertEqual(summary["replay"]["share"]["changed"],0)
        self.assertEqual(summary["regimes"]["repeated"]["mean"],0)
        parsed=list(csv.DictReader(io.StringIO(csv_text(rows))))
        second,_=analyze(parsed,cases)
        self.assertEqual(digest(summary),digest(second))
        with self.assertRaises(AssertionError):
            audit_table(rows[:-1],cases)
        rows[-1]["prompt_sha256"]="forged"
        with self.assertRaises(AssertionError):
            audit_table(rows,cases)

    def test_intention_to_treat(self):
        rows,cases=fixture()
        j=next(r for r in rows if r["stage"]=="receiver" and r["b"]==0 and r["arm"]=="share")
        j["result"]=""
        j["status"]="malformed"
        means,_,scores=reduce_scores(rows,cases)
        self.assertEqual(sum(s['valid']==0 for s in scores),6)
        self.assertEqual(len(scores),2688)
        self.assertEqual(sum(x["risk"]==1. for x in scores),6)


if __name__=="__main__":
    unittest.main()
