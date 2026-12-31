"""Descriptive per-offer accounting for the six predeclared comparisons."""
import collections
import math
import sys

from .design import read, put, SPLITS
from .fit import FIT, load
from .analyze import ANALYSIS, POLICIES, csv_text, paired, matrix, signs, avg


def breakdown(split):
    offers=load(ANALYSIS/(split+'_offers.csv'))
    assert len(offers)==384
    measured=[]
    for base in POLICIES[:-1]:
        totals=collections.defaultdict(list)
        for r in offers:
            a,b=int(r['ridge']),int(r[base])
            who={(-1):'baseline_only',0:'both' if a else 'neither',1:'router_only'}[a-b]
            totals[r['arm'],who].append(r)
        for (arm,who),group in sorted(totals.items()):
            gain=[float(r['gain']) for r in group]
            signed=math.fsum(float(r['gain'])*(int(r['ridge'])-int(r[base])) for r in group)
            measured.append(dict(baseline=base,arm=arm,decision=who,offers=len(group),
                    tasks=len({r['task'] for r in group}),predicted=avg(float(r['prediction']) for r in group),
                    delivered_gain=avg(gain),contribution=signed/384,**signs(gain)))
        contrast=read(ANALYSIS/(split+'_summary.json'))['versus'][base]['gain']
        assert math.isclose(math.fsum(v['contribution'] for v in measured if v['baseline']==base),
                            contrast,abs_tol=1.e-12)
    return csv_text(measured)


def forecast_error(split):
    offers=load(ANALYSIS/(split+'_offers.csv'))
    stats={}
    for ref in ('constant','zero'):
        def delta(r):
            y=float(r['gain'])
            b=0. if ref=='zero' else float(r['constant'])
            return (b-y)**2-(float(r['prediction'])-y)**2
        diff=matrix(delta(r) for r in offers).reshape(8,12,4).mean(2)
        stats[ref]=paired(diff)
    return stats


def threshold():
    offers=load(ANALYSIS/'test_offers.csv')
    cut=read(FIT/'model.json')['cutoff']
    result=[]
    for label in ('known','new_withheld','new_sent'):
        group=[r for r in offers if ('known' if not int(r['content']) else
                     'new_sent' if int(r['filtered']) else 'new_withheld')==label]
        if not group:
            continue
        gains=[float(r['gain']) for r in group]
        result.append(dict(group=label,cutoff=cut,offers=len(group),tasks=len({r['task'] for r in group}),
            mean_if_delivered=avg(gains),contribution_if_delivered=math.fsum(gains)/384,
            mean_prediction=avg(float(r['prediction']) for r in group),
            router_sends=sum(int(r['ridge']) for r in group),**signs(gains)))
    return csv_text(result)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    outputs={'test_threshold.csv':threshold()}
    for split in SPLITS:
        outputs[split+'_disagreements.csv']=breakdown(split)
        outputs[split+'_prediction_error.json']=forecast_error(split)
    for name,x in outputs.items():
        path=ANALYSIS/name
        if sys.argv[1:] == ['export']:
            put(path,x)
        elif isinstance(x,str):
            assert path.read_text()==x
        else:
            from .analyze import close
            close(read(path),x)
    print('Reconstructed each contrast from message-level disagreements.')
