"""Fit on the two calibration corpora and seal masks before held-out collection."""
import datetime
import math
import sys

import numpy as np

from .design import (OUT, HOME, REG, BANK, CODE, ROOT, MASKS, SEED, SCOUTS, CUT, signature,
                     schedule, read, put, digest, sha)
from .router import FIT, ACTIONS, NUMS, features, validate, route, threshold
from .score import csv_text, load

GRID=('all',0.,.5,1.,1.5,2.,2.5,'none')
REPS=512


def case_from(r,offers):
    """Strip all task, dataset and evaluation keys before forecasting."""
    records=[]
    for p in offers:
        t=p['record']
        fields=dict(id=signature(t),shifted=t['shifted'])
        fields.update({k:(p[k] if k in p else t[k]) for k in NUMS})
        records.append(fields)
    case=dict(model=r['model'],effort=r['effort'],records=records)
    validate(case)
    return case


def observations(split):
    states=read(OUT/'menus.json')
    items=[]
    for r in read(REG):
        if r['split']==split:
            items.append(dict(task=r['task'],cluster=r['cluster'],corpus=r['corpus'],
                     case=case_from(r,states[r['task']]['offers'])))
    return items


def calibration():
    rows=observations('calibration')
    results=load(OUT/'calibration/receivers.csv')
    risk={(r['task'],r['mask']):float(r['brier']) for r in results}
    assert len(risk)==len(results)==CUT and set(risk)=={(r['task'],m) for r in rows for m in MASKS}
    for r in rows:
        r['gain']={m:risk[r['task'],'11']-risk[r['task'],m] for m in MASKS}
    return rows


def ridge(x,y):
    mean=x.mean(axis=0)
    scale=x.std(axis=0)
    scale[scale<1.e-12]=1.
    z=(x-mean)/scale
    coef=np.linalg.solve(z.T@z+10.*np.eye(x.shape[1]),z.T@(y-y.mean()))
    return float(y.mean()),mean,scale,coef


def cluster_draws(rows,reps,seed):
    """Refit on equal numbers of whole pairs sampled independently within each corpus."""
    corpora=sorted({r['corpus'] for r in rows})
    rng=np.random.default_rng(seed)
    blocks=[]
    for name in corpora:
        clusters=sorted({r['cluster'] for r in rows if r['corpus']==name})
        ids=np.array([[i for i,r in enumerate(rows) if r['cluster']==c] for c in clusters])
        assert ids.shape==(len(clusters),4)
        blocks.append(ids[rng.integers(0,len(clusters),size=(reps,len(clusters)))].reshape(reps,-1))
    return np.concatenate(blocks,axis=1)


def fit(rows,seed=SEED,reps=REPS):
    x,y=[],[]
    for r in rows:
        for mask in ACTIONS:
            f=features(r['case'],mask)
            x.append(list(f.values()))
            y.append(r['gain'][mask])
    x,y=np.asarray(x),np.asarray(y)
    assert np.isfinite(x).all() and np.isfinite(y).all()
    intercept,mean,scale,coef=ridge(x,y)
    draws=cluster_draws(rows,reps,seed)
    params=[]
    for ids in draws:
        idx=(ids[:,None]*3+np.arange(3)).ravel()
        b,mu,sd,w=ridge(x[idx],y[idx])
        params.append(np.r_[b-mu@(w/sd),w/sd])
    # This is exactly the covariance of bootstrap effects in the original feature units.
    cov=np.cov(np.asarray(params).T,ddof=1)
    sweep=[]
    for cut in GRID:
        masks=[threshold(r['case'],cut) for r in rows]
        gain=math.fsum(r['gain'][m] for r,m in zip(rows,masks,strict=True))/len(rows)
        sweep.append(dict(cutoff=cut,mean_gain=gain,sends=sum(m.count('1') for m in masks)))
    k=max(range(len(GRID)),key=lambda j:(sweep[j]['mean_gain'],j))
    return dict(version='transfer_v6',tasks=len(rows),pairs=len({r['cluster'] for r in rows}),
                penalty=10.,multiplier=1.,bootstrap_reps=reps,bootstrap_seed=seed,
                features=list(f),intercept=intercept,mean=mean.tolist(),scale=scale.tolist(),
                coef=coef.tolist(),bootstrap_cov=cov.tolist(),cutoff=GRID[k],grid=sweep)


def forecasts(rows,model):
    out=[]
    for r in rows:
        decision=route(r['case'],model)
        flat={f'{k}_{m}':v for m in ACTIONS for k,v in decision['scores'][m].items()}
        out.append(dict(task=r['task'],cutoff=model['cutoff'],**decision['policies'],**flat))
    return out


def compute():
    rows=calibration()
    held=observations('test')
    assert (len(rows),len(held))==(120,168)
    for k in ('task','cluster','corpus'):
        assert not {r[k] for r in rows}&{r[k] for r in held}
    folds={name:i%3 for corpus in sorted({r['corpus'] for r in rows})
           for i,name in enumerate(sorted({r['cluster'] for r in rows if r['corpus']==corpus}))}
    valid=[]
    for k in range(3):
        train=[r for r in rows if folds[r['cluster']]!=k]
        subset=[r for r in rows if folds[r['cluster']]==k]
        assert len(train)==80 and len(subset)==40
        m=fit(train,SEED+100+k)
        valid.extend(dict(fold=k,**p) for p in forecasts(subset,m))
    model=fit(rows)
    return model,valid,forecasts(held,model)


def hashes():
    files=[CODE/name for name in ('fit.py','router.py','design.py','operator_cli.py','score.py','analyze.py')]
    files.extend([REG,BANK,OUT/'menus.json',OUT/'calibration/receivers.csv',OUT/'calibration/lock.json'])
    files.extend(FIT/f for f in ('model.json','example.json','oof.csv','decisions.csv'))
    return {str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files}


def seal():
    assert not (HOME/'seal.json').exists() and not (OUT/'test').exists()
    ids={j['id'] for j in schedule('scout')+schedule('receive')[:CUT]}
    assert ids=={p.name for p in (HOME/'calls').iterdir()} and len(ids)==SCOUTS+CUT
    assert all((HOME/'calls'/i/'result.json').is_file() for i in ids)
    model,valid,test=compute()
    FIT.mkdir()
    put(FIT/'model.json',model)
    put(FIT/'example.json',observations('calibration')[1]['case'])
    put(FIT/'oof.csv',csv_text(valid))
    put(FIT/'decisions.csv',csv_text(test))
    stamp=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),test_receivers_started=0,
               sha256=hashes(),messages=digest(read(OUT/'menus.json')))
    put(FIT/'seal.json',stamp)
    put(HOME/'seal.json',stamp)
    print('Sealed',len(test),'test decisions,',len(valid),'out-of-fold predictions, cutoff',model['cutoff'])


def verify():
    assert read(FIT/'seal.json')['sha256']==hashes()
    model,valid,test=compute()
    ref=read(FIT/'model.json')
    for k in model:
        if k in ('intercept','coef','mean','scale','bootstrap_cov'):
            np.testing.assert_allclose(ref[k],model[k],atol=1.e-10,rtol=1.e-8)
        else:
            assert ref[k]==model[k],k
    for name,items in [('oof.csv',valid),('decisions.csv',test)]:
        for a,b in zip(load(FIT/name),items,strict=True):
            assert set(a)==set(b)
            for k in a:
                if isinstance(b[k],float):
                    assert math.isclose(float(a[k]),b[k],abs_tol=1.e-10,rel_tol=1.e-8)
                else:
                    assert a[k]==str(b[k]),k
    print('Reproduced grouped diagnostics and all decisions from calibration outcomes and pre-delivery menus.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['seal']:
        seal()
    elif sys.argv[1:]==['verify']:
        verify()
    else:
        raise SystemExit('seal | verify')
