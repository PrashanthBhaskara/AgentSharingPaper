"""Independent validation using SVD least squares, paired block means and statsmodels.

Reconstruct numeric outcomes from compact task seeds and the choice ledger.
Requires no private prompts, local run tree, network, credentials or model calls.
"""
import csv
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import TTestPower
from .design import TEMPLATES, SEED, BLOCKS, MODELS, EFFORTS, LETTERS, MODES


def feature_matrix(x,options):
    columns=[]
    for t in options:
        kind,*ids=t.split(":")
        cols=[x[:,int(i)-1] for i in ids]
        a=cols[0]
        if kind=="linear":
            v=a
        elif kind=="tanh":
            v=np.tanh(a)
        elif kind=="sin":
            v=np.sin(a)
        elif kind=="step":
            v=np.sign(a)
        elif kind=="square":
            v=a*a
        elif kind=="product":
            v=a*cols[1]
        elif kind=="sine_product":
            v=np.sin(a*cols[1])
        else:
            assert kind.startswith("gate_")
            on=cols[1]>0 if kind.endswith("_up") else cols[1]<=0
            v=np.where(on,a*a-1 if "square" in kind else a,0)
        columns.append(v)
    return np.stack(columns,axis=1)


def recompute(seed):
    b=seed[1]
    rng=np.random.default_rng(seed+[0])
    terms=[TEMPLATES[seed[2]][i] for i in rng.permutation(5)]
    idx=rng.choice(5,2,replace=False)
    s=rng.uniform(.48,.92)
    signs=rng.choice([-1,1],2)
    c=feature_matrix(np.random.default_rng(seed+[1]).standard_normal((4096,7)),terms)
    weight=np.zeros(5)
    weight[idx]=signs*np.sqrt([s,1-s])/np.std(c[:,idx],axis=0)
    weight=weight/np.std(c@weight)
    offset=-np.mean(c@weight)
    sigma=rng.uniform(.80,1.45)

    def sample(k,n):
        rr=np.random.default_rng(seed+[k])
        x=rr.standard_normal((n,7))
        z=feature_matrix(x,terms)
        mean=.7*x[:,0]+z@weight+offset
        y=mean+sigma*rr.standard_normal(n)
        return z,y,mean,.7*x[:,0]

    z,y,_,base=sample(4,192)
    zv,yv,_,bv=sample(5,128)
    zt,yt,truth,bt=sample(6,4096)
    losses=[]
    for j in range(6):
        if j==5:
            pv,pt=bv,bt
        else:
            matrix=np.column_stack([np.ones(len(y)),z[:,j]])
            a,w=np.linalg.lstsq(matrix,y-base,rcond=None)[0]
            pv=bv+a+w*zv[:,j]
            pt=bt+a+w*zt[:,j]
        keep=np.linalg.norm(pv-yv)>=np.linalg.norm(bv-yv)
        final=bt if keep else pt
        losses.append((np.mean((truth-final)**2),np.mean((yt-final)**2),
                       np.mean((truth-pt)**2),int(keep)))
    return np.asarray(losses)


def verify(folder):
    table=json.loads((folder/"metrics.json").read_bytes())
    reg=json.loads((folder/"case_registry.json").read_bytes())
    with (folder/"decisions.csv").open() as f:
        calls=list(csv.DictReader(f))
    with (folder/"receiver_scores.csv").open() as f:
        outcomes=list(csv.DictReader(f))
    cols={(int(r["block"]),r["case"],r["model"],r["effort"],r["delivery"],int(r["rep"])):r for r in outcomes}
    assert len(reg)==288 and len(calls)==496 and len(cols)==len(outcomes)==2688
    X=np.zeros((BLOCKS,2,2,2))
    G={k:np.zeros(BLOCKS) for k in MODES}
    groups={}
    for b in range(BLOCKS):
        rng=random.Random(SEED+37001*b)
        mode=list(MODES)*2
        rng.shuffle(mode)
        order=list(range(6))
        rng.shuffle(order)
        for q,family in enumerate(order):
            card=reg[6*b+q]
            assert card["mode"]==mode[family] and card["seed"]==[SEED,b,family]
            groups[b,q]=(card,recompute(card["seed"]))
    for row in calls:
        if row["stage"]=="sender":
            continue
        b=int(row["b"])
        m=MODELS.index(row["model"])
        e=EFFORTS.index(row["effort"])
        a=int(row["arm"]=="share")
        repeats=2 if b%6==5 else 1
        for q in range(6):
            card,losses=groups[b,q]
            k=LETTERS.index(row["result"][q]) if row["status"]=="ok" else 5
            saved=cols[b,card["case"],row["model"],row["effort"],row["arm"],int(row["rep"])]
            assert saved["chosen"]==(LETTERS[k] if k<5 else "")
            expected=[float(saved[y]) for y in ("risk","noisy","raw","retained")]
            np.testing.assert_allclose(losses[k],expected,rtol=2e-11,atol=2e-12)
            X[b,m,e,a]+=losses[k,0]/(6*repeats)
            G[card["mode"]][b]+=(1-2*a)*losses[k,0]/(8*repeats)
    net=X[...,0]-X[...,1]
    primary=net.mean((1,2))
    t=stats.ttest_1samp(primary,0)
    saved=table["primary"]
    np.testing.assert_allclose([saved[k] for k in ("mean","se","lo","hi","p")],
        [np.mean(primary),stats.sem(primary),*t.confidence_interval(),t.pvalue],rtol=1e-9,atol=1e-12)
    cost=X.mean(axis=3)
    effects={
        "risk_astra_advantage":(cost[:,0,0]+cost[:,0,1]-cost[:,1,0]-cost[:,1,1])/2,
        "risk_high_advantage":(cost[:,0,0]+cost[:,1,0]-cost[:,0,1]-cost[:,1,1])/2,
        "risk_high_by_astra":cost[:,1,0]-cost[:,1,1]-cost[:,0,0]+cost[:,0,1],
        "gain_astra_minus_luna":(net[:,1,0]+net[:,1,1]-net[:,0,0]-net[:,0,1])/2,
        "gain_high_minus_low":(net[:,0,1]+net[:,1,1]-net[:,0,0]-net[:,1,0])/2,
        "gain_high_by_astra":net[:,1,1]-net[:,1,0]-net[:,0,1]+net[:,0,0],
        "gain_fresh_minus_repeated":G["fresh"]-G["repeated"],
        "gain_fresh_minus_subgroup":G["fresh"]-G["subgroup"]}
    tests=[stats.ttest_1samp(v,0).pvalue if np.std(v)>1e-14 else 1.0 for v in effects.values()]
    adj=multipletests(tests,method="holm")[1]
    for key,adjusted in zip(effects,adj):
        s=table["secondary"][key]
        np.testing.assert_allclose([s["mean"],s["p_holm"]],[np.mean(effects[key]),adjusted],atol=1e-10)
    for mode,values in G.items():
        np.testing.assert_allclose(values.mean(),table['regimes'][mode]['mean'],atol=1e-11)
    solver=TTestPower()
    d=solver.solve_power(nobs=BLOCKS,alpha=.05,power=.8)
    assert abs(d-table["power"]["standardized_mde"])<1e-5
    print("Independent check passed for 288 cases, 2,688 receiver decisions, all main and adjusted contrasts, and standardized power.")


if __name__=="__main__":
    assert __debug__
    verify(Path(sys.argv[1]))
