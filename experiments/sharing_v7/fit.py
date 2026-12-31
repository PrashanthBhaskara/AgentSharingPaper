"""Grouped calibration, uncertainty refits and held-out decision lock."""
import datetime
import math
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from threadpoolctl import threadpool_limits

from .bank import OUT, HOME, REG, BANK, CODE, ROOT, SEED, CUT, SEND, ACTIONS
from .design import SCOUTS, schedule, read, put, digest, sha
from .router import FIT, VERSION, encode, predict, validate, threshold
from .score import csv_text, load

GRID=('all',0.,.5,1.,1.5,2.,2.5,'none')
REPS=128
ALPHA=10.


def case_from(r,offers):
    case=dict(model=r['model'],effort=r['effort'],budget=offers['budget'],records=offers['records'])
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
    results=load(OUT/'calibration/receivers.csv')+load(OUT/'calibration/local.csv')
    jobs={(r['task'],r['mask']):r for r in results if r['mask'] in ACTIONS}
    assert len(jobs)==len(ACTIONS)*len(rows)
    for r in rows:
        episode={m:jobs[r['task'],m] for m in ACTIONS}
        loss=float(episode['000']['brier'])
        r['gain']={m:loss-float(j['brier']) for m,j in episode.items()}
        r['decision']={m:'ABCD'.index(j['deploy']) for m,j in episode.items()}
        assert all(r['gain'][m]==0. for m in ACTIONS if not r['decision'][m])
    return rows


def standardize(x):
    center=x.mean(axis=0)
    scale=x.std(axis=0)
    scale[scale<1.e-12]=1.
    return center,scale


def pack(center,scale,b,w):
    return dict(intercept=float(b),mean=center.tolist(),scale=scale.tolist(),coef=w.tolist())


def ridge(x,y):
    if not len(y):
        d=x.shape[1]
        return pack(np.zeros(d),np.ones(d),0.,np.zeros(d))
    mean,scale=standardize(x)
    z=(x-mean)/scale
    coef=np.linalg.solve(z.T@z+ALPHA*np.eye(x.shape[1]),z.T@(y-y.mean()))
    return pack(mean,scale,y.mean(),coef)


def likelihood(w,z,valid,labels):
    logits=np.where(valid,z@w,-np.inf)
    full=np.column_stack((np.zeros(len(z)),logits))
    log_p=full-logsumexp(full,axis=1,keepdims=True)
    nll=-log_p[np.arange(len(z)),labels].sum()+.5*ALPHA*(w@w)
    residual=np.exp(log_p[:,1:])-(labels[:,None]==np.arange(1,4))
    return nll,np.einsum('ijk,ij->k',z,residual)+ALPHA*w


def choice_model(x,valid,labels):
    assert np.column_stack((np.ones(len(x),bool),valid))[np.arange(len(x)),labels].all()
    if not valid.any():
        d=x.shape[-1]
        return pack(np.zeros(d),np.ones(d),0.,np.zeros(d))
    mean,scale=standardize(x[valid])
    z=np.concatenate((np.ones((*valid.shape,1)),(x-mean)/scale),axis=-1)
    result=minimize(likelihood,np.zeros(z.shape[2]),args=(z,valid,labels),method='L-BFGS-B',
                    jac=True,options=dict(ftol=1.e-14,gtol=1.e-8,maxiter=500))
    if not result.success or np.linalg.norm(result.jac,np.inf)>1.e-4:
        raise RuntimeError(str(result.message))
    return pack(mean,scale,result.x[0],result.x[1:])


def cluster_draws(rows,reps,seed):
    """Refit on equal numbers of whole pairs sampled independently within each corpus."""
    corpora=sorted({r['corpus'] for r in rows})
    rng=np.random.default_rng(seed)
    blocks=[]
    for name in corpora:
        clusters=sorted({r['cluster'] for r in rows if r['corpus']==name})
        ids=np.array([[i for i,r in enumerate(rows) if r['cluster']==c] for c in clusters])
        assert ids.shape==(len(clusters),2)
        blocks.append(ids[rng.integers(0,len(clusters),size=(reps,len(clusters)))].reshape(reps,-1))
    return np.concatenate(blocks,axis=1)


def fit(rows,seed=SEED,reps=REPS):
    valid,u,x,group,names=encode([r['case'] for r in rows])
    y=np.array([r['gain'][m] for r in rows for m in SEND])
    labels=np.array([r['decision'][m] for r in rows for m in SEND],int)
    assert np.isfinite(y).all() and (y[labels==0]==0.).all()

    def refit(task_ids):
        idx=(task_ids[:,None]*len(SEND)+np.arange(len(SEND))).ravel()
        adopters=idx[labels[idx]>0]
        return dict(choice=choice_model(u[idx],valid[idx],labels[idx]),
                    value=ridge(x[adopters,labels[adopters]-1],y[adopters]))

    full=refit(np.arange(len(rows)))
    boot=[refit(ids) for ids in cluster_draws(rows,reps,seed)]
    sweep=[]
    for cut in GRID:
        masks=[threshold(r['case'],cut) for r in rows]
        gain=math.fsum(r['gain'][m] for r,m in zip(rows,masks,strict=True))/len(rows)
        sweep.append(dict(cutoff=cut,mean_gain=gain,sends=sum(m.count('1') for m in masks)))
    k=max(range(len(GRID)),key=lambda j:(sweep[j]['mean_gain'],j))
    return dict(version=VERSION,tasks=len(rows),pairs=len({r['cluster'] for r in rows}),
                penalty=ALPHA,bootstrap_reps=reps,bootstrap_seed=seed,choices=len(y),
                switches=int((labels>0).sum()),features=names,**full,direct=ridge(group,y),
                boot=boot,cutoff=GRID[k],grid=sweep)


def forecasts(rows,model):
    out=[]
    decisions=predict([r['case'] for r in rows],model)
    for r,decision in zip(rows,decisions,strict=True):
        flat={f'{k}_{m}':v for m in ACTIONS for k,v in decision['scores'][m].items()}
        out.append(dict(task=r['task'],cutoff=model['cutoff'],**decision['policies'],**flat))
    return out


def compute():
    rows=calibration()
    held=observations('test')
    assert (len(rows),len(held))==(96,168)
    for k in ('task','cluster','corpus'):
        assert not {r[k] for r in rows}&{r[k] for r in held}
    folds={name:i%4 for corpus in sorted({r['corpus'] for r in rows})
           for i,name in enumerate(sorted({r['cluster'] for r in rows if r['corpus']==corpus}))}
    valid=[]
    for k in range(4):
        train=[r for r in rows if folds[r['cluster']]!=k]
        subset=[r for r in rows if folds[r['cluster']]==k]
        assert len(train)==72 and len(subset)==24
        m=fit(train,SEED+100+k)
        valid.extend(dict(fold=k,**p) for p in forecasts(subset,m))
    model=fit(rows)
    return model,valid,forecasts(held,model)


def hashes():
    files=[CODE/name for name in ('fit.py','router.py','design.py','operator_cli.py','score.py','analyze.py')]
    files.extend([REG,BANK,OUT/'calibration/local.csv',OUT/'calibration/answers.json',OUT/'menus.json',OUT/'calibration/receivers.csv',OUT/'calibration/lock.json'])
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
    from .analyze import close
    close(ref,model)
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
    with threadpool_limits(limits=1):
        if sys.argv[1:]==['seal']:
            seal()
        elif sys.argv[1:]==['verify']:
            verify()
        else:
            raise SystemExit('seal | verify')
