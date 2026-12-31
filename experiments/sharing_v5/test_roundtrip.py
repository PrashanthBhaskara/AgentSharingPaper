"""In-memory end-to-end test with invented outcomes. No provider or archived results."""
from unittest import TestCase, main
from unittest.mock import patch
import csv
import io
import json

from . import analyze, fit
from .design import ARMS, REG, read
from .test_router import fixture


class Workspace(TestCase):
    def test_roundtrip(self):
        mem={}
        for split in ('calibration','test'):
            menu,submissions,reader=[],[],[]
            for r in read(REG):
                if r['split']!=split:
                    continue
                name=r['task']
                i=r['index']
                base=dict(task=name,model=r['model'],effort=r['effort'])
                for j,a in enumerate(ARMS):
                    if j:
                        packet=fixture(i,a)
                        packet.update(base)
                        menu.append(dict(arm=a,**packet))
                    risk=.7-(0.,-.007,.01,.1,(-1)**(i//8)*.04)[j]
                    submissions.append(dict(**base,arm=a,status='ok',risk=str(risk),noisy=str(risk+.4),
                        seconds=5.,retained_start=0,turns=1,input_tokens=0,cached_tokens=0,
                        output_tokens=0,reasoning_tokens=0,retries=0,rate_limits=0))
                for k in ('rank','peer'):
                    reader.append(dict(task=name,selection=k,term='a',risk=.55,control=.60))
            mem[fit.OUT/(split+'_menu.csv')]=menu
            mem[fit.OUT/split/'continuations.csv']=submissions
            mem[fit.OUT/split/'reader.csv']=reader
            mem[fit.OUT/split/'scouts.csv']=submissions[:384]
        held=mem.pop(fit.OUT/'test/continuations.csv')
        with patch.object(fit,'load',side_effect=mem.__getitem__):
            _,oof,pred=fit.compute()
        mem[fit.OUT/'test/continuations.csv']=held
        for name,v in [('decisions.csv',pred),('oof.csv',oof)]:
            mem[fit.FIT/name]=list(csv.DictReader(io.StringIO(fit.csv_text(v))))
        with patch.object(analyze,'load',side_effect=mem.__getitem__):
            for split in ('calibration','test'):
                metrics,offers,tasks=analyze.summarize(split)
                self.assertEqual(len(offers.splitlines()),385)
                self.assertEqual(len(tasks.splitlines()),97)
                self.assertEqual(metrics['policies']['content']['sends'],192)
                self.assertAlmostEqual(metrics['arms']['peer']['offer']['gain'],.1)
                self.assertAlmostEqual(metrics['policies']['never']['risk'],.7)
                self.assertEqual(metrics['complete']['n'],96)
                json.dumps(metrics,allow_nan=False)


if __name__=='__main__':
    main()
