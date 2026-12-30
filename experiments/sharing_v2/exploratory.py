"""Exploratory checks added after the primary analysis. No new calls or fitted choices."""
from pathlib import Path
import sys
import numpy as np
from scipy import stats
from .design import BLOCKS, MODELS, EFFORTS, LETTERS, put
from .inference import estimate
from .records import public_replay, audit_table
from .analyze import reduce_scores


def inspect(folder):
    rows,cases=public_replay(folder)
    donors=audit_table(rows,cases)
    summary,_,_=reduce_scores(rows,cases)
    risk=summary["risk"]
    g=risk[...,0]-risk[...,1]
    block=g.mean(axis=(1,2,3))
    usable=np.abs(block)>1e-12
    result={"nonzero_block_sign_test":float(stats.binomtest(int((block>1e-12).sum()),int(usable.sum())).pvalue)}
    family=np.array([[c["family"] for c in cases[b]] for b in range(BLOCKS)])
    result["leave_template_out"]={f"omit_{j}":float(g[family!=j].mean()) for j in range(6)}
    reference=[]
    for b in range(BLOCKS):
        losses=[]
        for q,c in enumerate(cases[b]):
            top=int(np.argmax(abs(np.array(c["local"]).mean(axis=1))))
            if c["mode"]=="fresh" and donors[b]:
                top=LETTERS.index(donors[b][q])
            losses.append(c["risk"][top])
        reference.append(np.mean(losses))
    shared=risk[...,1]
    gap=shared.mean(axis=(1,2,3))-reference
    result["reference_advantage_over_average_shared"]=estimate(gap)
    result["reference_advantage_over_shared"]={model+"/"+effort:estimate(shared[:,:,m,e].mean(axis=1)-reference)
       for m,model in enumerate(MODELS) for e,effort in enumerate(EFFORTS)}
    result["gain_high_minus_low"]={model:estimate((g[:,:,m,1]-g[:,:,m,0]).mean(axis=1)) for m,model in enumerate(MODELS)}
    result["shared_risk_advantage_astra"]={effort:estimate((shared[:,:,0,e]-shared[:,:,1,e]).mean(axis=1)) for e,effort in enumerate(EFFORTS)}
    result["first_pass_without_reconnects"]="Excluding entire blocks with connection notices would condition on execution outcomes. Every assigned block stays in the sample."
    return result


if __name__=="__main__":
    folder=Path(sys.argv[1])
    data=inspect(folder)
    if len(sys.argv)>2 and sys.argv[2]=="publish":
        put(folder/"exploratory.json",data)
    else:
        from .design import read
        assert data==read(folder/"exploratory.json")
        print("Verified exploratory summary")
