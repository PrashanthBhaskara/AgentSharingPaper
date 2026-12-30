"""Paired inference. The only sampling unit used in tests is the six-case block."""
import math

import numpy as np
from scipy import optimize, stats

from .design import BLOCKS, SEED

TARGET = .02


def holm(pvalues):
    x = np.asarray(pvalues, dtype=float)
    assert x.ndim==1 and np.isfinite(x).all() and ((x>=0)&(x<=1)).all()
    rank = np.argsort(x)
    out = np.empty_like(x)
    out[rank] = np.minimum(1.,np.maximum.accumulate(x[rank]*np.arange(len(x),0,-1)))
    return out


def estimate(x):
    x = np.asarray(x,dtype=float)
    assert x.ndim==1 and len(x)>1 and np.isfinite(x).all()
    n = len(x)
    sd = float(x.std(ddof=1))
    mean = float(x.mean())
    se = sd / math.sqrt(n)
    width = float(stats.t.ppf(.975,n-1)*se)
    p = float(2*stats.t.sf(abs(mean)/se,n-1)) if sd>1e-14 else None
    return dict(n=n,mean=mean,sd=sd,se=se,lo=mean-width,hi=mean+width,p=p)


def diagnostics(x):
    x = np.asarray(x,dtype=float)
    rng = np.random.default_rng(SEED+247)
    draws = rng.choice(x,(10000,len(x))).mean(axis=1)
    loo = (x.sum()-x)/(len(x)-1)
    return dict(bootstrap=np.quantile(draws,[.025,.975]).tolist(),
                leave_one_out=[float(loo.min()),float(loo.max())],
                positive=int((x>1e-12).sum()),negative=int((x< -1e-12).sum()),
                ties=int((abs(x)<=1e-12).sum()),median=float(np.median(x)))


def contrasts(risk,modes):
    """Axes are blocks, problems, receiver (Luna/Astra), effort (low/high), silent/share."""
    assert risk.shape==(BLOCKS,6,2,2,2)
    g = risk[...,0]-risk[...,1]
    by = g.mean(axis=1)
    perf = risk.mean(axis=(1,4))
    practical = by.mean(axis=(1,2))
    effort = perf[:,:,0]-perf[:,:,1]
    slope = by[:,:,1]-by[:,:,0]
    strata = {mode:np.array([x[m==mode].mean() for x,m in zip(g,modes)]) for mode in
              ("fresh","repeated","subgroup")}
    other = dict(
        risk_astra_advantage=(perf[:,0,:]-perf[:,1,:]).mean(axis=1),
        risk_high_advantage=effort.mean(axis=1),
        risk_high_by_astra=effort[:,1]-effort[:,0],
        gain_astra_minus_luna=(by[:,1,:]-by[:,0,:]).mean(axis=1),
        gain_high_minus_low=slope.mean(axis=1),
        gain_high_by_astra=slope[:,1]-slope[:,0],
        gain_fresh_minus_repeated=strata["fresh"]-strata["repeated"],
        gain_fresh_minus_subgroup=strata["fresh"]-strata["subgroup"])
    summary = {k:estimate(v) for k,v in other.items()}
    adj = holm([s["p"] if s["p"] is not None else 1. for s in summary.values()])
    for rec,p in zip(summary.values(),adj):
        rec["p_holm"]=float(p)
    table = [dict(block=b,gain=float(practical[b]),
                  **{k:float(v[b]) for k,v in {**other,**strata}.items()}) for b in range(BLOCKS)]
    return dict(primary={**estimate(practical),**diagnostics(practical)},
                secondary=summary,regimes={k:estimate(v) for k,v in strata.items()}),table


def power(n,d,alpha=.05):
    assert n>=2 and d>=0 and 0<alpha<1
    critical=stats.t.ppf(1-alpha/2,n-1)
    shift=math.sqrt(n)*d
    return float(stats.nct.cdf(-critical,n-1,shift)+stats.nct.sf(critical,n-1,shift))


def required(sd,delta,alpha=.05,target=.8):
    if sd<=1e-12:
        return None
    assert delta>0 and 0<target<1
    lo,hi=1,2
    while power(hi,delta/sd,alpha)<target:
        hi*=2
        if hi>2**26:
            return None
    while hi-lo>1:
        mid=(hi+lo)//2
        if power(mid,delta/sd,alpha)<target:
            lo=mid
        else:
            hi=mid
    return hi


def centered_power(blocks,n,delta,alpha=.05):
    """Empirical-shape sensitivity, with replacement. Includes finite Monte Carlo error."""
    x=np.asarray(blocks)
    if n is None or np.std(x)<1e-12:
        return None
    x=(x-x.mean())*math.sqrt(len(x)/(len(x)-1))
    rng=np.random.default_rng(SEED+n)
    crit=stats.t.ppf(1-alpha/2,n-1)
    success=0
    for k in range(20):
        v=rng.choice(x,(250,n))
        success+=int(np.sum(abs(v.mean(axis=1)+delta)>crit*v.std(axis=1,ddof=1)/math.sqrt(n)))
    p=success/5000
    return dict(power=p,mc_se=math.sqrt(p*(1-p)/5000),simulations=5000)


def size_plan(table):
    x=np.array([r["gain"] for r in table])
    out=[]
    for kind in ("gain","gain_astra_minus_luna","gain_high_minus_low","gain_high_by_astra"):
        empirical=float(np.std([t[kind] for t in table],ddof=1))
        assumptions=[("observed",empirical),("inflated",1.5*empirical)]
        if kind=="gain":
            assumptions.extend([("scenario",s) for s in (.03,.05,.10,.20)])
        for label,sd in assumptions:
            for delta in (.01,TARGET,.04):
                alpha=.05 if kind=="gain" else .05/8
                out.append(dict(contrast=kind,scenario=label,sd=sd,delta=delta,alpha=alpha,
                           power48=power(BLOCKS,delta/sd,alpha) if sd>1e-12 else None,
                           n80=required(sd,delta,alpha),n90=required(sd,delta,alpha,.90)))
    n=required(float(np.std(x,ddof=1)),TARGET)
    diag=dict(standardized_mde=float(optimize.brentq(lambda d:power(BLOCKS,d)-.8,0,3)),
              null_at48=centered_power(x,BLOCKS,0),target_at48=centered_power(x,BLOCKS,TARGET),
              target_at_n80=centered_power(x,n,TARGET))
    return out,diag
