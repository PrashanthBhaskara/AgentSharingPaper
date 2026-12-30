"""Replay the locked prompts and validate provenance before opening evaluation scores."""
import csv
from collections import Counter
from datetime import datetime
import io
import json
from pathlib import Path

from .design import (RUN, BLOCKS, MODELS, EFFORTS, HOME, LETTERS, SCHEMA, put, read,
                     digest, sha, generate, schedule, prompt)
from .dispatch import validate, directory, sender_records, get_cases, flags, choices, VERSION

RATES = {MODELS[0]:(2.5,.25,12.5), MODELS[1]:(200,10,1000)}


def credit_units(model, u):
    """Standard rate weights only. This is not a bill."""
    if u is None:
        return None
    i,c,o = RATES[model]
    assert 0<=u['cached_input_tokens']<=u['input_tokens'] and u['output_tokens']>=0
    return ((u["input_tokens"]-u["cached_input_tokens"])*i
            +u["cached_input_tokens"]*c+u["output_tokens"]*o)/1_000_000


def csv_text(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def replay_inputs():
    lock = validate()
    jobs = schedule()
    assert len(jobs)==len({j["id"] for j in jobs})
    assert {p.name for p in (HOME/"calls").iterdir()}=={j['id'] for j in jobs}
    packets = sender_records(jobs)
    assert packets==read(HOME/"packets.json")
    covered = []
    for p in HOME.glob("range-*.json"):
        r=read(p)
        assert r["balance_unchanged"] and r["ordinary"] and 0<=r["weekly"]<10
        covered.extend(range(r["start"],r["end"]))
    assert sorted(covered)==list(range(len(jobs)))
    registry = {x['case']:x for x in read(HOME/"registry.json")}
    assert len(registry)==6*BLOCKS
    cases = {}
    seen=set()
    for b in range(BLOCKS):
        group=get_cases(lock,b)
        assert digest(generate(b))==digest(group)
        for x in group:
            assert registry[x['key']]['fingerprint']==digest(x)
            assert not seen.intersection(x['sources'])
            seen.update(x['sources'])
        cases[b]=group
    output=[]
    sender_ends=[]
    receiver_starts=[]
    for j in jobs:
        d=directory(j)
        start=read(d/"start.json")
        r=read(d/"result.json")
        assert j==start["job"]==r["job"]
        assert start['start']==r['start'] and start['freeze']==digest(lock)
        assert start['flags']==flags(j) and start['cli']==VERSION
        assert r["status"] in ("ok","malformed","timeout")
        assert not any(v.startswith("unexpected:") for v in r["events"])
        if r["status"]=="ok":
            assert r["events"].count("turn.completed")==1 and r['exit']==0
            assert len(r["messages"])==1 and choices(r["messages"][0])==r["choice"]
            assert r["usage"] is not None
        else:
            assert r["choice"] is None
        src=packets[str(j['b'])]['choice'] if j['stage']=='receiver' else None
        expected=prompt(j,cases[j["b"]],src)
        assert (d/'input.txt').read_text()==expected
        assert start["prompt"]==r["prompt"]==sha(expected.encode())
        if j['stage']=='sender':
            sender_ends.append(r['finish'])
        else:
            receiver_starts.append(r['start'])
        u=r["usage"] or {}
        output.append(dict(**j, prompt_sha256=r["prompt"],response_sha256=digest(r),
             result="".join(r["choice"] or []),status=r["status"],start=r["start"],finish=r["finish"],
             seconds=r["seconds"],input_tokens=u.get("input_tokens"),
             cached_tokens=u.get("cached_input_tokens"),output_tokens=u.get("output_tokens"),
             reasoning_tokens=u.get("reasoning_output_tokens"),rate_units=credit_units(j["model"],r["usage"])))
    assert max(sender_ends)<min(receiver_starts)
    audit_table(output,cases)
    return output,cases


def audit_table(rows,cases):
    """Reconstruct every public prompt and its intended factors from the compact ledger."""
    assert len(rows)==len(schedule())
    assert len({x["response_sha256"] for x in rows})==len(rows)
    unique = {}
    donors = {}
    for row,j in zip(rows,schedule()):
        assert all(str(row[k])==str(v) for k,v in j.items())
        assert row["status"] in ("ok","malformed","timeout")
        if row['status']=='ok':
            assert len(row['result'])==6 and set(row['result'])<=set(LETTERS)
        else:
            assert not row["result"]
        if row["stage"]=="sender":
            donors[j['b']]=row['result'] or None
        q=prompt(j,cases[j['b']],donors[j['b']])
        assert sha(q.encode())==row['prompt_sha256']
        if row["input_tokens"] not in ("",None):
            u={k:int(row[k]) for k in ('input_tokens','output_tokens')}
            u['cached_input_tokens']=int(row['cached_tokens'])
            assert abs(credit_units(j["model"],u)-float(row["rate_units"]))<1e-12
        if row["status"]=="ok":
            assert row["input_tokens"] not in ("",None)
        if j["stage"]=="receiver":
            key=(j["b"],j['arm'])
            assert unique.setdefault(key,row['prompt_sha256'])==row['prompt_sha256']
    assert len(donors)==BLOCKS and len(unique)==2*BLOCKS
    for b in donors:
        assert (unique[b,"share"]==unique[b,"silent"])==(donors[b] is None)
        assert Counter(x["mode"] for x in cases[b])=={"fresh":2,"subgroup":2,"repeated":2}
    return donors


def public_replay(folder):
    with (folder/"decisions.csv").open() as f:
        rows=list(csv.DictReader(f))
    cases={b:generate(b) for b in range(BLOCKS)}
    assert [digest(x) for b in cases for x in cases[b]]==[i["fingerprint"] for i in read(folder/"case_registry.json")]
    audit_table(rows,cases)
    return rows,cases
