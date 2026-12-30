"""Native task generation and exact packet assignment checks without model calls."""
from collections import Counter,defaultdict
import copy
import unittest
import numpy as np

from .native_bank import (build, specification, COUNT, ROLES, packets, forks, combine,
                          source, PREFIX_SETTING, digest, ckpt)
from .design import ROOT, MODELS, EFFORTS, read


def prefixes():
    template={}
    for name in ROLES:
        found=dict(id="A",form="linear",features=["x001"],claim=name,evidence="toy",
                   conditions="toy",limitations="toy",status="supported")
        state=dict(model="toy",notebook=dict(findings=[found]))
        template[name]=dict(state=state,outcome=dict(risk=.5,val_mse=.7,fallback=False))
    return template


class NativeTests(unittest.TestCase):
    def test_registry(self):
        rows=read(ROOT/"research/plans/2026-12-30/NATIVE_BANK_v2.json")
        self.assertEqual(len({r["fingerprint"] for r in rows}),COUNT)
        self.assertEqual(len({r["train_sha256"] for r in rows}),COUNT)
        strata=Counter((r["n_train"],r["noise_variance"],r["conditional_share"]) for r in rows)
        self.assertEqual(len(strata),8)
        self.assertEqual(set(strata.values()),{32})
        for i in [0,1,2,3,4,5,6,7,255]:
            p=build(i)
            self.assertEqual(rows[i]["fingerprint"],p.fingerprint())
            self.assertEqual(p.score(p.mean)["risk"],0)
            self.assertGreater(p.score(np.zeros_like(p.mean))["risk"],.2)
            self.assertAlmostEqual(sum(t["coef"]**2 for t in p.key["terms"]),1)
        with self.assertRaises(ValueError):
            build(COUNT)
        with self.assertRaises(ValueError):
            ckpt("dev_00")

    def test_balanced(self):
        pref=prefixes()
        for full,count in [(True,104),(False,26)]:
            jobs=forks(pref,full,101)
            self.assertEqual(len(jobs),count)
            self.assertEqual(len({j["id"] for j in jobs}),count)
            controls=defaultdict(list)
            for j in jobs:
                self.assertNotEqual(j["sender"],j["role"])
                self.assertEqual(j["checkpoint"],digest(pref[j["role"]]["state"]))
                self.assertEqual(j["message"] is None,j["arm"]=="silent")
                controls[j["role"],j["model"],j["effort"],j["arm"]].append(j["rep"])
            self.assertTrue(all(sorted(x)==[0,1] for x in controls.values()))

    def test_no_sender_and_duplicates(self):
        p=prefixes()
        p["transform"]=copy.deepcopy(p["interaction"])
        self.assertEqual(len(packets(p,"generalist")),1)
        for row in p.values():
            row["state"]["notebook"]["findings"][0]["status"]="tentative"
        jobs=forks(p,False,104)
        self.assertEqual(len(jobs),10)
        results={j["id"]:dict(outcome=dict(val_mse=.6,risk=.4,fallback=False)) for j in jobs}
        report=combine(p,jobs,results)
        self.assertEqual(report["contrasts"],[])
        self.assertEqual(report["settings"][0]["mean_gain"],0)

    def test_invalid_and_validation_tie(self):
        pref=prefixes()
        jobs=forks(pref,False,102)
        outcomes={j["id"]:dict(outcome=dict(risk=.4,val_mse=.5,fallback=False) if j['arm']=="silent"
                else dict(risk=.1,val_mse=.7,fallback=bool(j["rep"]))) for j in jobs}
        output=combine(pref,jobs,outcomes)
        self.assertEqual(len(output["contrasts"]),16)
        self.assertAlmostEqual(output["settings"][0]["mean_gain"],-.1)


if __name__=="__main__":
    unittest.main()
