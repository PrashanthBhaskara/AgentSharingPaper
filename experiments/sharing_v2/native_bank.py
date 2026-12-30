"""Generate the next open-ended bank and balanced forks. No model calls.

The native grader and output schema come from sharing_v1. This adapter adds
independent tasks and crosses a fixed prefix with recipient model and effort.
"""
import argparse
from collections import Counter, defaultdict
import math
from pathlib import Path
import random

import numpy as np
from dataset.generate_regime import make_task, signal
from harness.evaluate import Task
from experiments.sharing_v1 import archive, native, tasks
from experiments.sharing_v1.protocol import DONORS, digest
from experiments.sharing_v1.researcher import LENSES
from pilot.evaluator import discovery_view
from .design import MODELS, EFFORTS, read, put, sha

BANK_SEED = 91230126
COUNT = 256
PREFIX_SETTING = ("gpt-6.3-astra","medium")
ROLES = tuple(LENSES)


def specification(i):
    if not 0<=i<COUNT:
        raise ValueError("Unknown native task")
    return dict(task=f"wide_{i:03}",seed=[BANK_SEED,i],n_train=(600,1500)[i%2],
                noise_variance=(3/7,1.)[(i//2)%2],conditional_share=(.25,.65)[(i//4)%2])


def build(i):
    spec=specification(i)
    seed=spec["seed"]
    terms=make_task(seed+[0])
    t=spec["conditional_share"]
    for row in terms:
        factor=(t if row["type"].startswith("gated_") else 1-t)*2
        row["share"]*=factor
        row["coef"]*=math.sqrt(factor)
    assert abs(sum(x["coef"]**2 for x in terms)-1)<1e-12
    splits=[]
    for k,n in enumerate([spec["n_train"],750,10000],1):
        rng=np.random.default_rng(seed+[k])
        x=rng.standard_normal((n,100))
        mean=signal(terms,x)
        y=mean+math.sqrt(spec["noise_variance"])*rng.standard_normal(n)
        splits.extend([x,y])
    task=Task(spec["task"],[f"x{k:03d}" for k in range(1,101)],*splits,spec["noise_variance"])
    return tasks.Problem(task,mean,dict(terms=terms,**spec),"regime_v1")


def registry(path):
    old={tasks.create(name).fingerprint() for name in tasks.TASK_IDS}
    rows=[]
    seen=set()
    for i in range(COUNT):
        p=build(i)
        fp=p.fingerprint()
        assert fp not in old
        old.add(fp)
        assert np.isfinite(p.mean).all() and p.score(p.mean)["risk"]==0
        assert p.score(np.full_like(p.mean,p.data.y_train.mean()))["risk"]>.1
        h=sha(p.data.X_train.tobytes()+p.data.y_train.tobytes())
        assert h not in seen
        seen.add(h)
        rows.append(dict(**specification(i),fingerprint=fp,train_sha256=h))
    assert len(set(x["fingerprint"] for x in rows))==COUNT
    put(path,rows)
    print("Validated",len(rows),"new open-ended tasks against",len(tasks.TASK_IDS),"v1 fingerprints")


def source():
    return dict(archive.source_hashes(),adapter=sha(Path(__file__).read_bytes()),
                design=sha((Path(__file__).parent/"design.py").read_bytes()))


def ckpt(task_id):
    if task_id in ("dev_01","dev_02","dev_03"):
        return tasks.create(task_id)
    if task_id.startswith("wide_") and task_id==f"wide_{int(task_id[5:]):03}":
        return build(int(task_id[5:]))
    raise ValueError("Use one registered wide task or a fresh native bridge task")


def config(problem,stage,origin=None):
    return dict(kind="native_balanced_"+stage,task=problem.name,fingerprint=problem.fingerprint(),
                adapter_sources=source(),origin=origin)


def assigned(role,model,effort,rep,state=None,arm="prefix",message=None,sender=None):
    return dict(native.new_job(role,state,arm,message),model=model,effort=effort,
                rep=rep,sender=sender)


def prepare(name,run):
    problem=ckpt(name)
    fp=problem.fingerprint()
    for f in archive.RUNS.rglob("manifest.json"):
        cfg=read(f).get("config",{})
        if str(cfg.get("kind","")).startswith("native") and cfg.get("fingerprint")==fp:
            raise ValueError(f"Already staged in {f.parent}. Reuse its jobs.")
    path=archive.start(run,config(problem,"prefix"))
    native.dispatch(path,problem.data,[assigned(role,*PREFIX_SETTING,0) for role in ROLES])
    archive.finish(path)


def packets(prefix,recipient):
    seen=set()
    out=[]
    for donor in DONORS:
        if donor==recipient:
            continue
        notes=prefix[donor]["state"]["notebook"]["findings"]
        finding=next((f for f in notes if f["status"]=="supported"),None)
        if finding is None:
            continue
        message=discovery_view(finding)
        if digest(message) in seen:
            continue
        seen.add(digest(message))
        out.append((donor,message))
    return out


def forks(prefix,full,seed):
    """For each (role, model, effort), take two draws per eligible arm including silence."""
    jobs=[]
    conditions=[(m,e) for m in MODELS for e in EFFORTS] if full else [PREFIX_SETTING]
    for role in ROLES:
        state=prefix[role]["state"]
        pool=packets(prefix,role)
        for model,effort in conditions:
            for r in range(2):
                jobs.append(assigned(role,model,effort,r,state,"silent"))
                for d,(sender,msg) in enumerate(pool,1):
                    jobs.append(assigned(role,model,effort,r,state,f"d{d}",msg,sender))
    random.Random(seed).shuffle(jobs)
    return jobs


def combine(prefix,jobs,results):
    grouped=defaultdict(dict)
    for j in jobs:
        who=j["role"]
        before=prefix[who]["outcome"]
        assert j["checkpoint"]==digest(prefix[who]["state"])
        after=results[j["id"]]["outcome"]
        retain=not before["fallback"] and (after["fallback"] or before["val_mse"]<=after["val_mse"])
        k=(who,j["model"],j["effort"],j["rep"])
        group=grouped[k]
        assert j["arm"] not in group
        group[j["arm"]]=dict(sender=j["sender"],packet=digest(j["message"]),retain=retain,
                            final=before if retain else after,attempt=after)
    contrasts=[]
    strata=defaultdict(list)
    for (who,model,effort,r),arms in grouped.items():
        base=arms["silent"]
        effects=[]
        for name,info in arms.items():
            if name=="silent":
                continue
            g=base["final"]["risk"]-info["final"]["risk"]
            contrasts.append(dict(recipient=who,model=model,effort=effort,rep=r,
                donor=info["sender"],packet=info["packet"],gain=g,
                next_gain=base["attempt"]["risk"]-info["attempt"]["risk"],
                silent_failed=base["attempt"]["fallback"],message_failed=info["attempt"]["fallback"]))
            effects.append(g)
        # The policy abstains if no supported finding exists.
        strata[model,effort].append(dict(role=who,rep=r,eligible=len(effects),
                   gain=float(np.mean(effects)) if effects else 0.,control_risk=base["final"]["risk"]))
    return dict(contrasts=contrasts,settings=[dict(model=m,effort=e,role_draws=v,
                mean_gain=float(np.mean([x["gain"] for x in v]))) for (m,e),v in strata.items()])


def collect(run,returns,next_run,full):
    original=archive.verified(run)
    meta=read(original/"manifest.json")["config"]
    first=meta["kind"]=="native_balanced_prefix"
    if not first and meta["kind"]!="native_balanced_forks":
        raise ValueError("Expected a prepared balanced job archive")
    problem=ckpt(meta["task"])
    assert meta["adapter_sources"]==source() and problem.fingerprint()==meta["fingerprint"]
    jobs=read(original/"assignments.json")
    for j in jobs:
        usage=read(returns/j["id"]/"usage.json")
        if (usage["model"],usage["effort"])!=(j["model"],j["effort"]):
            raise ValueError("Register the actual assigned model and effort for each job")
    dest=archive.start(next_run,config(problem,"forks" if first else "report",run))
    responses={}
    kit=sha((original/"grader/data.npz").read_bytes())
    for j in jobs:
        result,_=native.consume(problem,j,returns,dest/"raw",kit)
        responses[j["role"] if first else j["id"]]=result
    put(dest/"responses.json",responses)
    if first:
        native.dispatch(dest,problem.data,forks(responses,full,int(problem.fingerprint()[:12],16)))
    else:
        put(dest/"paired.json",combine(read(original/"responses.json"),jobs,responses))
    archive.finish(dest)


def main():
    assert __debug__
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("registry")
    a.add_argument("path",type=Path)
    a=sub.add_parser("prepare")
    a.add_argument("task")
    a.add_argument("--id",required=True)
    a=sub.add_parser("collect")
    a.add_argument("source")
    a.add_argument("returns",type=Path)
    a.add_argument("--id",required=True)
    a.add_argument("--factorial",action="store_true")
    args=p.parse_args()
    if args.command=="registry":
        registry(args.path)
    elif args.command=="prepare":
        prepare(args.task,args.id)
    else:
        collect(args.source,args.returns,args.id,args.factorial)


if __name__=="__main__":
    main()
