"""Score the fixed 48 blocks only after the full model ledger is present.

python -B -m experiments.sharing_v2.analyze collect <new_directory>
python -B -m experiments.sharing_v2.analyze verify <existing_directory>
"""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import json
import sys
import math

import numpy as np

from .design import BLOCKS, HOME, LETTERS, MODELS, EFFORTS, MODES, read, put, schedule, digest
from .records import replay_inputs, audit_table, public_replay, csv_text
from .inference import contrasts, estimate, diagnostics
from .sizing import size_plan
from .policy import evaluate, policy_features, N_TRAIN


def reduce_scores(rows,cases):
    donors=audit_table(rows,cases)
    shape=(BLOCKS,6,2,2,2)
    quantities=("risk","raw","noisy","correct","agree","valid","retained")
    totals={k:np.zeros(shape) for k in quantities}
    parts={}
    n=np.zeros(shape,dtype=int)
    scores=[]
    for j in rows:
        if j["stage"]=="sender":
            continue
        b,m,e,a,r=(int(j["b"]),MODELS.index(j["model"]),EFFORTS.index(j["effort"]),
                   int(j["arm"]=="share"),int(j["rep"]))
        for q,c in enumerate(cases[b]):
            idx=(b,q,m,e,a)
            k=LETTERS.index(j["result"][q]) if j["status"]=="ok" else 5
            winner=min(c["risk"])
            donor=donors[b][q] if donors[b] else ""
            values=dict(risk=c["risk"][k],raw=c["raw"][k],noisy=c["noisy"][k],
                        correct=int(k<5 and abs(c["risk"][k]-winner)<1e-12),
                        agree=int(k<5 and LETTERS[k]==donor),valid=int(k<5),
                        retained=int(c["selected"][k]==5))
            assert (idx,r) not in parts
            parts[idx,r]=(k,values["risk"])
            for key,value in values.items():
                totals[key][idx]+=value
            n[idx]+=1
            scores.append(dict(block=b,case=c["key"],regime=c["mode"],model=j["model"],effort=j["effort"],
                delivery=j["arm"],rep=r,proposal=donor,chosen=LETTERS[k] if k<5 else "",
                optimal_risk=winner,**values))
    for b in range(BLOCKS):
        assert np.all(n[b]==(1+int(b%6==5)))
    means={k:v/n for k,v in totals.items()}
    return means,parts,scores


def aggregate(z):
    """Average over blocks, candidate cases and both factor levels where appropriate."""
    return float(np.mean(z))


def sampling_baselines(cases,donors):
    out=defaultdict(list)
    for b in range(BLOCKS):
        for q,c in enumerate(cases[b]):
            rho=np.mean(c["local"],axis=1)
            top=int(np.argmax(abs(rho)))
            sender=LETTERS.index(donors[b][q]) if donors[b] else 5
            use=sender if c["mode"]=="fresh" and sender!=5 else top
            risk=c["risk"]
            data=dict(incumbent=risk[5],uniform_action=aggregate(risk[:5]),
                      local_max=risk[top],follow_sender=risk[sender],local_except_fresh=risk[use],
                      hindsight_best=min(risk))
            for k,v in data.items():
                out[k].append(v)
    return {k:aggregate(v) for k,v in out.items()}


def usage(rows):
    keys=("input_tokens","cached_tokens","output_tokens","reasoning_tokens","rate_units","seconds")
    buckets=defaultdict(list)
    for r in rows:
        name=("sender" if r['stage']=="sender" else r['model']+"/"+r["effort"])
        buckets[name].append(r)
        buckets["total"].append(r)
    out={}
    for k,group in buckets.items():
        res={key:math.fsum(float(j[key]) for j in group if j[key] not in ("",None)) for key in keys}
        res.update(calls=len(group),missing_usage=sum(r["input_tokens"] in ("",None) for r in group),
                   statuses=dict(Counter(r["status"] for r in group)),
                   median_seconds=float(np.median([float(r["seconds"]) for r in group])))
        for a in ("share","silent"):
            sample=[float(j["rate_units"]) for j in group if j["arm"]==a and j["rate_units"] not in ("",None)]
            if sample:
                res[a+"_units_per_case"]=aggregate(sample)/6
        out[k]=res
    out["elapsed_seconds"]=(max(datetime.fromisoformat(r['finish']) for r in rows)
                            - min(datetime.fromisoformat(r['start']) for r in rows)).total_seconds()
    return out


def analyze(rows,cases):
    averages,parts,scores=reduce_scores(rows,cases)
    R=averages["risk"]
    gain=R[...,0]-R[...,1]
    modes=np.array([[c["mode"] for c in cases[b]] for b in range(BLOCKS)])
    summary,blocks=contrasts(R,modes)
    donors=audit_table(rows,cases)
    summary["baselines"]=sampling_baselines(cases,donors)
    summary["usage"]=usage(rows)
    summary["cells"]={}
    summary["arms"]={}
    summary["sensitivity"]={}
    for z,x in averages.items():
        summary["arms"][z]=dict(silent=aggregate(x[...,0]),share=aggregate(x[...,1]))
    for z in ("raw","noisy","correct"):
        x=averages[z]
        effect=x[...,0]-x[...,1]
        if z=="correct":
            effect=-effect
        summary["sensitivity"][z]=estimate(effect.mean(axis=(1,2,3)))
    for m,model in enumerate(MODELS):
        for e,effort in enumerate(EFFORTS):
            k=model+"/"+effort
            ga=gain[:,:,m,e]
            cell=estimate(ga.mean(axis=1))
            cell.update({mode:aggregate(ga[modes==mode]) for mode in MODES})
            for a,key in enumerate(("silent","share")):
                cell[key]={z:aggregate(x[:,:,m,e,a]) for z,x in averages.items()}
            summary["cells"][k]=cell
    for mode in MODES:
        for a,key in enumerate(("silent","share")):
            summary["regimes"][mode][key]=aggregate(R[...,a][modes==mode])
    # Repeated blocks have the same weights as all other blocks.
    summary["replay"]={}
    for a,arm in enumerate(("silent","share")):
        pairs=[(v,parts[idx,1]) for (idx,rep),v in parts.items() if rep==0 and idx[-1]==a and (idx,1) in parts]
        summary["replay"][arm]=dict(pairs=len(pairs),changed=sum(u[0]!=v[0] for u,v in pairs),
            rms=math.sqrt(aggregate([(u[1]-v[1])**2 for u,v in pairs])))
    first=np.array([np.mean([parts[(b,q,m,e,0),0][1]-parts[(b,q,m,e,1),0][1]
                    for q in range(6) for m in range(2) for e in range(2)]) for b in range(BLOCKS)])
    summary["sensitivity"]["first_draw"]=estimate(first)
    summary["sensitivity"]["per_model"]={}
    for i,m in enumerate(MODELS):
        per=R[:,:,i]
        summary["sensitivity"]["per_model"][m]=dict(
            silent=aggregate(per[...,0]),share=aggregate(per[...,1]),
            high_advantage=estimate((per[:,:,0,:]-per[:,:,1,:]).mean((1,2))),
            risk=aggregate(per))
    x=policy_features(cases,donors)
    summary["policy"],pred=evaluate(x,gain)
    records=[]
    for b in range(BLOCKS):
        for q,c in enumerate(cases[b]):
            for m,model in enumerate(MODELS):
                for e,effort in enumerate(EFFORTS):
                    records.append(dict(block=b,case=c["key"],mode=c["mode"],model=model,effort=effort,
                        split="train" if b<N_TRAIN else "test",risk_silent=R[b,q,m,e,0],
                        risk_share=R[b,q,m,e,1],gain=gain[b,q,m,e],ridge=pred[b,q,m,e]))
    sizing,summary["power"]=size_plan(blocks)
    summary["sample"]=dict(blocks=BLOCKS,cases=BLOCKS*6,model_decisions=len(rows)*6,
                          receiver_decisions=len(scores),contrasts=len(records),sender_calls=BLOCKS)
    return summary,{"block_estimates.csv":blocks,"paired.csv":records,
                    "receiver_scores.csv":scores,"power.csv":sizing}


def main():
    assert __debug__
    op,folder=sys.argv[1:]
    folder=Path(folder)
    assert op in ("collect","verify")
    if op=="collect":
        rows,cases=replay_inputs()
    else:
        rows,cases=public_replay(folder)
    summary,tables=analyze(rows,cases)
    if op=="collect":
        folder.mkdir(exist_ok=False,parents=True)
        put(folder/"decisions.csv",csv_text(rows))
        put(folder/"case_registry.json",read(HOME/"registry.json"))
        put(folder/"freeze.json",read(HOME/"freeze.json"))
        put(folder/"metrics.json",summary)
        for name,data in tables.items():
            put(folder/name,csv_text(data))
        print("Collected",summary["sample"])
    else:
        meta=read(folder/"freeze.json")
        assert meta["jobs"]==digest(schedule()) and meta["cases"]==digest(read(folder/"case_registry.json"))
        assert digest(summary)==digest(read(folder/"metrics.json"))
        for name,data in tables.items():
            assert csv_text(data).encode()==(folder/name).read_bytes(),name
        print("Verified prompts, score calculations, contrasts, policy, power and tables for",summary["sample"])


if __name__=="__main__":
    main()
