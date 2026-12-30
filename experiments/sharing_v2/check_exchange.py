"""Isolated schema exercise using deliberately ungraded, invalid returns. No model calls."""
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import numpy as np
from .native_bank import archive, prepare, collect, read, put, tasks, Task
from .design import BASE


def mock_task(name):
    rng=np.random.default_rng(5564021)
    x=rng.normal(size=(150,3))
    y=2*x[:,0]-x[:,1]+rng.normal(size=150)
    data=Task(name,["x001","x002","x003"],x[:75],y[:75],x[75:100],y[75:100],
              x[100:],y[100:],1.)
    return tasks.Problem(data,2*x[100:,0]-x[100:,1],{},"schema_check")


def invalid(stage,directory):
    for j in read(stage/"assignments.json"):
        root=directory/j["id"]
        root.mkdir(parents=True)
        put(root/"trace.json",dict(fixture=True,actual_inference=False))
        put(root/"usage.json",dict(status="invalid",job_id=j["id"],model=j["model"],effort=j["effort"],
            input_tokens=0,output_tokens=0,cached_tokens=0,explorations=0,usd=0,seconds=0,fixture=True))


def main():
    dst=BASE/("invalid-schema-check-"+uuid4().hex[:12])
    dst.mkdir(parents=True,exist_ok=False)
    put(dst/"FIXTURE.md","All jobs are invalid fixture returns for a synthetic schema check. Exclude from all study counts.\n")
    with patch.object(archive,"RUNS",dst),patch("experiments.sharing_v2.native_bank.ckpt",mock_task):
        prepare("toy_sentinel","prefix")
        p=archive.verified("prefix")
        invalid(p,dst/"fake-prefix")
        collect("prefix",dst/"fake-prefix","forks",True)
        f=archive.verified("forks")
        assert len(read(f/"assignments.json"))==40
        invalid(f,dst/"fake-forks")
        collect("forks",dst/"fake-forks","report",False)
        r=archive.verified("report")
        paired=read(r/"paired.json")
        assert not paired["contrasts"] and len(paired["settings"])==4
        assert all(s["mean_gain"]==0 for s in paired["settings"])
        print("Exclusive fixture stored in",dst)


if __name__=="__main__":
    main()
