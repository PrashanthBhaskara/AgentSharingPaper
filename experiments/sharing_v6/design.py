"""Frozen four-scout and one-receiver experiment. No service calls."""
import json
import random
import sys

import numpy as np

from experiments.sharing_v2.design import read, put, sha, digest
from .bank import (REG, BANK, CODE, ROOT, HOME, OUT, NAME, PLAN, N, CUT, SPLITS, SEED,
                   MASKS, SETTINGS)

SCOUTS=4*N
SCHEMAS={}
for stage,fields in [('scout',{'choice':{'type':'string','enum':list('ABC')}}),
    ('receive',{key:{'type':'integer','enum':list(range(11))} for key in 'ABCDU'})]:
    SCHEMAS[stage]=dict(type='object',properties=fields,required=list(fields),additionalProperties=False)


def job(stage,r,**params):
    model,effort=SETTINGS[0] if stage=='scout' else (r['model'],r['effort'])
    record=dict(stage=stage,task=r['task'],split=r['split'],model=model,effort=effort,**params)
    return dict(id=digest([NAME,record])[:24],**record)


def schedule(stage):
    assert stage in SCHEMAS
    rows=read(REG)
    if stage=='scout':
        jobs=[job(stage,r,slot=k) for r in rows for k in range(4)]
        random.Random(SEED+11).shuffle(jobs)
    else:
        jobs=[]
        for i,split in enumerate(SPLITS):
            block=[job(stage,r,mask=m) for r in rows if r['split']==split for m in MASKS]
            random.Random(SEED+17+i).shuffle(block)
            jobs.extend(block)
    assert len(jobs)==len({j['id'] for j in jobs})==4*N
    return [dict(position=k,**j) for k,j in enumerate(jobs)]


def signature(p):
    return digest(p)[:12]


def summary(p):
    return (f"record={signature(p)} sample={p['sample']} "
            f"negatives={'different' if p['shifted'] else 'target'} "
            f"r1={p['r1']:+.6f} r2={p['r2']:+.6f} "
            f"Brier1={p['loss1']:.6f} Brier2={p['loss2']:.6f}")


def render(j,data):
    intro=("Use only this message. No tools or external information. We must detect one class "
        "against a particular negative class. Both are equally frequent. Minimize Brier score "
        "(mean squared error of probabilities, lower is better) on new target examples. "
        "Each record describes one feature threshold with Laplace-smoothed class probabilities. "
        "Sample numbers denote data sources within this task. Each used 8 balanced examples "
        "for fitting (1) and another 8 for replication (2). r is the Pearson correlation of "
        "predicted probability with class membership. A different negative class can change "
        "how well a reliable source rule transfers. Repeated record IDs use identical evidence.\n")
    if j['stage']=='scout':
        opts=data['panels'][j['slot']]
        return intro+("You are a specialist. Select the single most promising rule in your panel "
            "to report to the generalist. Respond only with one listed letter in choice.\n")+(
                '\n'.join(letter+' '+summary(p) for letter,p in zip('ABC',opts)))
    lines=[]
    for k,(name,q) in enumerate(zip('ABCD',data,strict=True)):
        if k>=2 and j['mask'][k-2]=='0':
            lines.append(name+' (not supplied)')
        else:
            lines.append(f"{name} {summary(q['record'])} positive={q['positive']}/16 "
                         f"agreeA={q['agree_a']}/16 agreeB={q['agree_b']}/16")
    return intro+("You are the generalist. A and B are your notebook. C and D are optional peer "
        "reports. The last three counts use only the 16 local feature vectors. They count "
        "positive votes and agreement with A and B at a 0.5 threshold, without scoring labels. "
        "U predicts 0.5 for every case. Give each of A, B, C, D and U an integer weight from "
        "0 to 10. Missing rules must get zero. Assign at least one positive weight. We will "
        "average probabilities in proportion to your weights. You may ignore any report. "
        "Use your judgment about replication, transfer and redundancy.\n")+'\n'.join(lines)


def response(j,material,text):
    r=json.loads(text)
    if j['stage']=='scout':
        assert set(r)=={'choice'} and r['choice'] in list('ABC')[:len(material['panels'][j['slot']])]
        return r['choice']
    assert set(r)==set('ABCDU')
    w=[r[k] for k in 'ABCDU']
    assert all(type(i) is int and 0<=i<=10 for i in w) and sum(w)>0
    assert all(w[2+i]==0 for i,c in enumerate(j['mask']) if c=='0')
    return w


def choose_proposals(item,picks):
    selected=[]
    for k,c in enumerate(picks):
        group=item['panels'][k]
        idx='ABC'.index(c) if c is not None else min(range(len(group)),key=lambda j:group[j]['loss2'])
        selected.append(idx)
    votes=[np.asarray(g[i])>=.5 for i,g in zip(selected,item['probe'],strict=True)]
    state=[]
    for k,(i,v) in enumerate(zip(selected,votes)):
        state.append(dict(record=item['panels'][k][i],positive=int(v.sum()),
             agree_a=int((v==votes[0]).sum()),agree_b=int((v==votes[1]).sum())))
    return selected,state


def assemble(bank,choices):
    out={}
    for d in bank:
        task=d['task']
        selected,state=choose_proposals(d,[choices[task,k] for k in range(4)])
        out[task]=dict(selected=selected,offers=state)
    return out


def local_states():
    choices={}
    for j in schedule('scout'):
        r=read(HOME/'calls'/j['id']/'result.json')
        assert r['job']==j and r['status'] in ('ok','timeout','malformed')
        choices[j['task'],j['slot']]=r['choice']
    return assemble(read(BANK),choices)


def hashes():
    files=[CODE/f for f in ('__init__.py','sources.py','bank.py','design.py','operator_cli.py')]
    files+=[REG,BANK,PLAN,ROOT/'experiments/sharing_v2/design.py',ROOT/'experiments/sharing_v2/dispatch.py']
    return {str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files}


def prepare():
    assert not (HOME/'freeze.json').exists()
    for name in ('gates','calls'):
        (HOME/name).mkdir()
    rows=read(REG)
    data=read(BANK)
    assert len(rows)==len(data)==N
    for r,v in zip(rows,data,strict=True):
        assert r['task']==v['task'] and r['evidence']==digest(v)
    for stage,schema in SCHEMAS.items():
        put(HOME/(stage+'.schema.json'),schema)
        put(HOME/(stage+'.jobs.json'),schedule(stage))
    put(HOME/'freeze.json',dict(source=hashes(),schedules={s:digest(schedule(s)) for s in SCHEMAS}))
    print('Locked 1,152 scout and 1,152 receiver assignments.')


def validate(stage):
    lock=read(HOME/'freeze.json')
    assert hashes()==lock['source']
    assert digest(schedule(stage))==lock['schedules'][stage]==digest(read(HOME/(stage+'.jobs.json')))
    assert read(HOME/(stage+'.schema.json'))==SCHEMAS[stage]
    return lock


def freeze():
    validate('scout')
    validate('receive')
    assert len(list((HOME/'calls').iterdir()))==SCOUTS
    state=local_states()
    prompts=[digest(render(j,state[j['task']]['offers'])) for j in schedule('receive')]
    assert len(set(prompts))==4*N
    OUT.mkdir(parents=True)
    put(OUT/'menus.json',state)
    put(HOME/'messages.json',state)
    put(HOME/'messages.lock.json',dict(states=digest(state),prompts=prompts))
    print('Locked all 288 menus before receiver assignment.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:]==['freeze']:
        freeze()
    else:
        raise SystemExit('prepare | freeze')
