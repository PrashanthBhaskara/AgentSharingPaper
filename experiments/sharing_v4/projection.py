"""Exploratory measurement of movement along a communicated feature.

This diagnostic was defined during collection. It does not affect assignment,
model fitting, validation, exclusion or the three planned tests.
"""
import csv
import itertools
import json
from pathlib import Path
import statistics
import sys

import numpy as np

from .design import HOME, REG, read, put
from .score import REPORT, csv_text
from .analyze import paired, get, SETTINGS


def project(z,p):
    """Mean prediction change per one population-like SD of the specified feature."""
    col=z[:,int(p['feature'][1:])-1]
    if p['form']=='square':
        col=col*col-1
    elif p['form']=='tanh__':
        col=np.tanh(1.5*col)
    else:
        assert p['form']=='linear'
    direction=np.sign(float(p['find']))
    return (col-col.mean())*(direction/col.std())


def collect():
    obs={(r['task'],r['model']+'/'+r['effort'],int(r['side']),r['arm']):r
         for r in get('continuations.csv')}
    proposals={(r['task'],int(r['side'])):r for r in get('packets.csv')}
    rows=[]
    for entry in sorted(read(REG),key=lambda r:(r['stratum'],r['task'])):
        task=entry['task']
        with np.load(HOME/'inputs'/task/'kit.npz',allow_pickle=False) as kit:
            x=kit['X_test']
            y=kit['y_train']
            fit=kit['X_train']
        fixed=read(HOME/'messages.json')[str(entry['index'])]['base']
        # The two ridge columns use only fitting-row moments.
        def basis(a):
            def term(p):
                v=a[:,int(p['feature'][1:])-1]
                return {'linear':v,'square':v*v-1,'tanh__':np.tanh(1.5*v)}[p['form']]
            return np.column_stack([term(p) for p in fixed])
        raw=basis(fit)
        u,s=raw.mean(axis=0),raw.std(axis=0)
        d=(raw-u)/s
        weights=np.linalg.solve(d.T@d+3*np.eye(2),d.T@(y-y.mean()))
        start=(basis(x)-u)/s@weights+y.mean()
        signed=[project(x,proposals[task,k]) for k in [0,1]]
        for setting,k,arm in itertools.product(SETTINGS,(0,1),['silent','repeat','new']):
            r=obs[task,setting,k,arm]
            pred=start
            if r['retained_start']=='0':
                with np.load(HOME/'calls'/r['id']/'isolated/predictions.npz',allow_pickle=False) as z:
                    pred=z['test']
            rows.append(dict(task=task,stratum=entry['stratum'],setting=setting,side=k,
                 arm=arm,id=r['id'],prior=float(signed[k]@pred/len(pred)),
                 unseen=float(signed[1-k]@pred/len(pred))))
    return csv_text(rows)


def summary(raw):
    lookup={(r['task'],r['setting'],int(r['side']),r['arm']):r for r in raw}
    assert len(raw)==len(lookup)==1536
    ordered=sorted({(int(r['stratum']),r['task']) for r in raw})
    est={}
    for label,field,arm in [('new_on_unseen','unseen','new'),('repeat_on_known','prior','repeat'),
                              ('new_on_known','prior','new'),('repeat_on_unseen','unseen','repeat')]:
        gains=[]
        for _,task in ordered:
            a=[]
            for m,side in itertools.product(SETTINGS,[0,1]):
                v=lambda condition:float(lookup[task,m,side,condition][field])
                a.append(v(arm)-v('silent'))
            gains.append(statistics.mean(a))
        est[label]=paired(np.array(gains).reshape(8,8))
    return json.dumps(est,allow_nan=False,indent=2,sort_keys=True)+'\n'


if __name__=='__main__':
    assert __debug__
    file=REPORT/'response_to_features.csv'
    result=REPORT/'response_to_features.json'
    if sys.argv[1:]==['export']:
        assert not file.exists() and not result.exists()
        put(file,collect())
        put(result,summary(get(file.name)))
    else:
        if sys.argv[1:]==['audit']:
            assert file.read_text()==collect()
        assert result.read_text()==summary(get(file.name))
    print('Checked exploratory feature responses under all three policies.')
