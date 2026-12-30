"""Conditional gain estimation on grouped development records. No evaluation-only features."""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from .design import LETTERS, MODELS, EFFORTS, BLOCKS
from .inference import estimate

N_TRAIN=32
FEATURES=["fresh","repeat","subgroup","proposal","local_top","margin","local_score_at_peer",
          "peer_strength","peer_instability","agrees","conflicting_sign","fresh_disagrees",
          "subgroup_disagrees","astra","high","model_effort","astra_fresh","high_fresh"]


def visible(local,mode,packet,m,e):
    # No validation or hidden task statistics. A peer contributes only the transmitted row.
    values=np.array(local)
    signed=values.mean(axis=1)
    ranking=np.argsort(-abs(signed),kind="stable")
    top,second=ranking[:2]
    winner=float(abs(signed[top]))
    gap=winner-float(abs(signed[second]))
    fresh=float(mode=="fresh")
    sub=float(mode=="subgroup")
    if packet is None:
        a=peer=noise=agree=opposed=disagree=0.
    else:
        k,obs=packet
        a=float(abs(signed[k]))
        peer=float(abs(np.mean(obs)))
        noise=abs(obs[0]-obs[1])
        agree=float(k==top)
        disagree=1-agree
        opposed=float(signed[k]*np.mean(obs)<0)
    return [fresh,float(mode=="repeated"),sub,float(packet is not None),winner,gap,a,
            peer,noise,agree,opposed,fresh*disagree,sub*disagree,m,e,m*e,m*fresh,e*fresh]


def policy_features(cases,donors):
    features=[]
    for b in range(BLOCKS):
        bundle=[]
        for q,c in enumerate(cases[b]):
            packet=None
            if donors[b]:
                k=LETTERS.index(donors[b][q])
                packet=k,c["peer"][k]
            bundle.append([[visible(c["local"],c["mode"],packet,m,e) for e in range(2)] for m in range(2)])
        features.append(bundle)
    return np.asarray(features,dtype=float)


def train(x,y,train_blocks=N_TRAIN):
    mx=x[:train_blocks].reshape(-1,x.shape[-1])
    my=y[:train_blocks].reshape(-1)
    scale=StandardScaler().fit(mx)
    reg=Ridge(alpha=10.,solver="svd").fit(scale.transform(mx),my)
    pred=reg.predict(scale.transform(x.reshape(-1,x.shape[-1]))).reshape(y.shape)
    return pred,dict(training_blocks=train_blocks,features=FEATURES,mean=scale.mean_.tolist(),
                     scale=scale.scale_.tolist(),coefficients=reg.coef_.tolist(),intercept=float(reg.intercept_),
                     alpha=10.,constant=float(my.mean()))


def evaluate(x,y):
    """One deployment decision per case is hypothetical. The bundle analogue is directly observed."""
    prediction,fit=train(x,y)
    y=y[N_TRAIN:]
    p=prediction[N_TRAIN:]
    t=x[N_TRAIN:]
    base=fit["constant"]
    def fit_stats(g,pred):
        mse=float(np.mean((g-pred)**2))
        var=float(np.var(g))
        return dict(rmse=mse**.5,mae=float(np.mean(abs(g-pred))),
                    r2=1-mse/var if var>1e-12 else None,bias=float(np.mean(pred-g)))

    def value(flag):
        sent=flag>0
        gain=y*sent
        blocks=gain.mean(axis=(1,2,3))
        return dict(coverage=float(sent.mean()),effect=estimate(blocks),
                    versus_always=estimate((gain-y).mean(axis=(1,2,3))),
                    send_count=int(sent.sum()),cases=int(sent.size),
                    harmful=int((sent & (y< -1e-12)).sum()),
                    beneficial=int((sent & (y>1e-12)).sum()),
                    ties=int((sent & (np.abs(y)<=1e-12)).sum()))
    bundles=p.mean(axis=1,keepdims=True)
    flags={"never":np.zeros_like(p),"always":np.ones_like(p),
           "constant":np.full_like(p,base),"fresh":t[...,0],"ridge":p,
           "bundle_ridge":np.broadcast_to(bundles,p.shape)}
    return dict(fit=fit,test_blocks=len(y),predictive=fit_stats(y,p),
                mean_baseline=fit_stats(y,base),policies={k:value(v) for k,v in flags.items()}),prediction
