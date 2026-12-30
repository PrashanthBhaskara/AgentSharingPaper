"""Stable power calculator for the study. Squaring a noncentral t gives a noncentral F.

SciPy 1.15 can return NaN for the remote negative tail of a noncentral t. The
original two-tail check in inference.py is retained for comparison only.
"""
import math
import numpy as np
from scipy import stats, optimize
from .inference import BLOCKS, TARGET, centered_power


def power(n,d,alpha=.05):
    assert n>=2 and d>=0 and 0<alpha<1
    if d==0:
        return float(alpha)
    fcrit=stats.f.isf(alpha,1,n-1)
    prob=float(stats.ncf.sf(fcrit,1,n-1,n*d*d))
    if not math.isfinite(prob) or prob < -1e-10 or prob > 1+1e-10:
        raise ValueError((n,d,alpha,prob))
    return min(1., max(0.,prob))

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
