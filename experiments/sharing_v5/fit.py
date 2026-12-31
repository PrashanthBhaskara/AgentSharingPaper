"""Fit from calibration only. Seal all proposed test decisions before test receivers run."""
import csv
import datetime
import math
import sys

import numpy as np

from .design import (REG, OUT, ROOT, CODE, HOME, ARMS, CUT, read, put, digest, sha,
                     schedule, SPLITS)
from .router import FIELDS, FIT, features, route, passes, POLICIES
from .score import csv_text

GRID = ('all',0.,1.,1.5,2.,2.5,3.,4.,5.,'none')
PENALTY = 10.


def load(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def observations(split):
    # Arm and task identify a join. Only the six listed fields reach the router.
    index={r['task']:r for r in read(REG) if r['split']==split}
    rows=load(OUT/(split+'_menu.csv'))
    assert len(index)==96 and len(rows)==384
    assert {(r['task'],r['arm']) for r in rows}=={(t,a) for t in index for a in ARMS[1:]}
    out=[]
    for r in rows:
        reg=index[r['task']]
        assert (r['model'],r['effort'])==(reg['model'],reg['effort'])
        out.append(dict(task=r['task'],arm=r['arm'],fold=reg['fold'],case={k:r[k] for k in FIELDS}))
    return out


def labels():
    rows=load(OUT/'calibration/continuations.csv')
    by={(r['task'],r['arm']):r for r in rows}
    obs=observations('calibration')
    keys={r['task'] for r in obs}
    assert len(rows)==len(by)==CUT and set(by)=={(t,a) for t in keys for a in ARMS}
    for r in obs:
        a,b=by[r['task'],'silent'],by[r['task'],r['arm']]
        assert all(b[k]==v for k,v in r['case'].items() if k in b)
        r['gain']=float(a['risk'])-float(b['risk'])
    return obs


def train(rows):
    records=[features(r['case']) for r in rows]
    names=list(records[0][0])
    x=np.array([list(v.values()) for v,_ in records],dtype=float)
    y=np.array([r['gain'] for r in rows])
    assert np.isfinite(y).all() and np.isfinite(x).all()
    mean=x.mean(0)
    sd=x.std(0)
    sd[sd==0.]=1.
    z=(x-mean)/sd
    beta=np.linalg.solve(z.T@z+PENALTY*np.eye(z.shape[1]),z.T@(y-y.mean()))
    # The threshold comparator maximizes empirical value, including the option of silence.
    grid=[]
    for cut in GRID:
        selected=[k for k,(v,s) in enumerate(records) if v['new'] and passes(s,cut)]
        grid.append(dict(cutoff=cut,count=len(selected),value=math.fsum(y[selected])/len(rows)))
    best=max(range(len(grid)),key=lambda i:(grid[i]['value'],i))
    return dict(version='gain_v5',features=names,penalty=PENALTY,intercept=float(y.mean()),
                mean=mean.tolist(),scale=sd.tolist(),coef=beta.tolist(),cutoff=GRID[best],grid=grid,
                tasks=len({r['task'] for r in rows}),opportunities=len(rows))


def forecasts(rows,model):
    out=[]
    for r in rows:
        ans=route(r['case'],model)
        out.append(dict(task=r['task'],arm=r['arm'],prediction=ans['expected_gain'],
              constant=model['intercept'],support_z=ans['support_z'],
              **{k:int(v) for k,v in ans['policies'].items()}))
    return out


def compute():
    rows=labels()
    oof=[]
    for fold in range(3):
        training=[r for r in rows if r['fold']!=fold]
        valid=[r for r in rows if r['fold']==fold]
        assert len(training)==256 and len(valid)==128
        assert not {r['task'] for r in valid}&{r['task'] for r in training}
        fold_model=train(training)
        oof.extend(dict(fold=fold,cutoff=fold_model['cutoff'],**p)
                   for p in forecasts(valid,fold_model))
    model=train(rows)
    held=observations('test')
    assert not {r['task'] for r in held}&{r['task'] for r in rows}
    return model,oof,forecasts(held,model)


def hashes():
    files=[CODE/f for f in ('design.py','operator_cli.py','router.py','fit.py','score.py')]
    files.extend([REG,OUT/'calibration/continuations.csv',OUT/'calibration/lock.json'])
    files.extend(OUT/(k+'_menu.csv') for k in SPLITS)
    files.extend(FIT/f for f in ('model.json','oof.csv','decisions.csv','example.json'))
    return {str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files}


def seal():
    assert not (OUT/'test').exists()
    ids={j['id'] for j in schedule('scout')+schedule('receive')[:CUT]}
    assert ids=={d.name for d in (HOME/'calls').iterdir()} and len(ids)==1248
    assert all((HOME/'calls'/i/'result.json').exists() for i in ids)
    assert not (HOME/'seal.json').exists()
    model,oof,test=compute()
    FIT.mkdir()
    put(FIT/'model.json',model)
    put(FIT/'oof.csv',csv_text(oof))
    put(FIT/'decisions.csv',csv_text(test))
    put(FIT/'example.json',observations('calibration')[2]['case'])
    stamp=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               messages=digest(read(HOME/'messages.json')),sha256=hashes(),
               calibration_jobs=CUT,test_jobs_started=0)
    put(FIT/'seal.json',stamp)
    put(HOME/'seal.json',stamp)
    print('Frozen',model['tasks'],'tasks,',len(test),'prospective test decisions, cutoff',model['cutoff'])


def verify():
    stamp=read(FIT/'seal.json')
    assert hashes()==stamp['sha256']
    model,oof,test=compute()
    ref=read(FIT/'model.json')
    for k,v in model.items():
        if k in ('intercept','mean','scale','coef'):
            np.testing.assert_allclose(ref[k],v,rtol=1e-9,atol=1e-12)
        else:
            assert ref[k]==v,k
    for name,expected in [('oof.csv',oof),('decisions.csv',test)]:
        rows=load(FIT/name)
        for a,b in zip(rows,expected,strict=True):
            assert set(a)==set(b)
            for k in a:
                if k in ('prediction','support_z','constant'):
                    assert math.isclose(float(a[k]),b[k],abs_tol=1e-12,rel_tol=1e-9)
                else:
                    assert a[k]==str(b[k]),k
    print('Reproduced all 384 cross-fitted and 384 sealed forecasts from calibration labels only.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['seal']:
        seal()
    elif sys.argv[1:]==['verify']:
        verify()
    else:
        raise SystemExit('seal | verify')
