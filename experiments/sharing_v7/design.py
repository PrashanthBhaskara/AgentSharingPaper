"""Frozen four-scout and one-receiver experiment. No service calls."""
import json
import random
import sys

import numpy as np

from experiments.sharing_v2.design import read, put, sha, digest
from .bank import (REG, BANK, CODE, ROOT, HOME, OUT, NAME, PLAN, N, CUT, SPLITS, SEED,
                   BRANCHES, TEST_BRANCHES, RECEIVERS, SETTINGS)

SCOUTS=4*N
SCHEMAS={}
for stage,fields in [('scout',{'choice':{'type':'string','enum':list('ABC')}}),
    ('receive',{'choice':{'type':'string','enum':list('ABCD')}})]:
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
            block=[job(stage,r,mask=m) for r in rows if r['split']==split for m in (TEST_BRANCHES if i else BRANCHES)]
            random.Random(SEED+17+i).shuffle(block)
            jobs.extend(block)
    assert len(jobs)==len({j['id'] for j in jobs})==(SCOUTS if stage=='scout' else RECEIVERS)
    return [dict(position=k,**j) for k,j in enumerate(jobs)]


def signature(p):
    return digest(p)[:12]


def summary(p):
    return (f"record={signature(p)} sample={p['sample']} "
            f"negatives={'different' if p['shifted'] else 'target'} "
            f"r1={p['r1']:+.6f} r2={p['r2']:+.6f} "
            f"Brier1={p['loss1']:.6f} Brier2={p['loss2']:.6f}")


def bits(mask):
    return '111' if mask in ('wide','repeat') else mask


def width(cap,mask):
    return 48 if mask=='wide' else min(48,cap//max(1,bits(mask).count('1')))


def entry(name,p,size):
    """At any width the receiver sees population, target audit, replication and overlap."""
    fields=[name,p['kind'],f"{p['audit']:03}",f"{p['check']:03}",str(p['agree'])]
    if size>=24:
        fields.extend([f"{p['r1']:+04}",f"{p['r2']:+04}"])
    if size>=32:
        fields.extend([f"{p['fit']:03}",str(p['positive'])])
    if size>=48:
        fields.extend([str(p['wins']),str(p['losses']),str(p['margin'])])
    line=' '.join(fields)+'\n'
    assert len(line.encode('ascii'))<=size
    return line


def payload(state,mask):
    w=width(state['budget'],mask)
    text=''.join(entry(name,r,w) for name,r,bit in zip('BCD',state['records'][1:],bits(mask),strict=True)
                 if bit=='1')
    assert len(text.encode('ascii'))<=(144 if mask=='wide' else state['budget'])
    return text


def render(j,data):
    tag=digest([NAME,j['task']])[:10]
    intro=(f"Independent case {tag}. No tools or outside information. Detect a positive class "
        "against a competing class, equally likely. Minimize Brier loss (mean squared probability "
        "error, lower is better) on new target examples. Each classifier is a one-feature "
        "threshold fitted on 8 balanced rows, replicated on another 8. "
        "A shifted sample has the same positive class but a different negative class.\n")
    if j['stage']=='scout':
        opts=data['panels'][j['slot']]
        return intro+("Choose the best classifier to recommend. r1 and r2 are fit and replication "
                  "correlations between probability and membership. Return the choice letter only.\n")+(
                  '\n'.join(letter+' '+summary(p) for letter,p in zip('ABC',opts,strict=True)))
    return intro+("Your working classifier A will be deployed unless you replace it. "
        "You may deploy exactly ONE listed classifier. Ignore missing options. "
        "Each line gives letter, population (T target, X shifted, R identical to A), "
        "Brier on an independent 8-row target probe, replication Brier in its own population, "
        "then count of hard predictions agreeing with A on the probe. "
        "Where available, further fields in order are fit correlation, replication correlation, "
        "fit Brier, positive vote count on probe, counts of smaller and larger squared errors than A "
        "on the probe, and mean absolute probability difference from A on the probe. "
        "Brier and probability differences are multiplied by 1000. Correlations by 100. "
        "All probe statistics use the same 8 rows. Shorter rows omit trailing fields. "
        "Use judgment about small samples, reliability and transfer. Return the choice letter only.\n"
        "Committed\n"+entry('A',data['records'][0],48)+"Reports\n"+payload(data,j['mask']))


def response(j,material,text):
    r=json.loads(text)
    assert set(r)=={'choice'}
    valid=list('ABC') if j['stage']=='scout' else ['A']+[k for k,b in zip('BCD',bits(j['mask'])) if b=='1']
    assert r['choice'] in valid
    return r['choice']


def choose_proposals(item,picks):
    selected=[]
    for k,c in enumerate(picks):
        group=item['panels'][k]
        idx='ABC'.index(c) if c is not None else min(range(3),key=lambda j:group[j]['loss2'])
        selected.append(idx)
    probe=item['probe']
    y=np.asarray(probe['y'])
    probs=np.array([g[i] for g,i in zip(probe['prob'],selected,strict=True)])
    errors=(probs-y)**2
    rec=[]
    for k,i in enumerate(selected):
        p=item['panels'][k][i]
        duplicate=k>0 and p==item['panels'][0][selected[0]]
        rec.append(dict(kind='R' if duplicate else 'X' if p['shifted'] else 'T',
             audit=round(1000*float(errors[k].mean())),check=round(1000*p['loss2']),
             agree=int(((probs[k]>=.5)==(probs[0]>=.5)).sum()),
             r1=round(100*p['r1']),r2=round(100*p['r2']),fit=round(1000*p['loss1']),
             positive=int((probs[k]>=.5).sum()),wins=int((errors[k]<errors[0]).sum()),
             losses=int((errors[k]>errors[0]).sum()),margin=round(1000*float(abs(probs[k]-probs[0]).mean())),
             raw_r1=p['r1'],raw_r2=p['r2']))
    return selected,dict(records=rec,budget=item['budget'])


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
    files+=[REG,BANK,PLAN,ROOT/'experiments/sharing_v6/bank.py',ROOT/'experiments/sharing_v2/design.py',ROOT/'experiments/sharing_v2/dispatch.py']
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
    print('Locked 1,056 scout and 2,280 receiver assignments.')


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
    assert len(prompts)==RECEIVERS and len(set(prompts))==N*len(BRANCHES)
    sent={(j['task'],j['mask']):p for j,p in zip(schedule('receive'),prompts,strict=True)}
    assert all(p==sent[t,'111'] for (t,m),p in sent.items() if m=='repeat')
    OUT.mkdir(parents=True)
    put(OUT/'menus.json',state)
    put(HOME/'messages.json',state)
    put(HOME/'messages.lock.json',dict(states=digest(state),prompts=prompts))
    print('Locked all 264 menus before receiver assignment.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:]==['freeze']:
        freeze()
    else:
        raise SystemExit('prepare | freeze')
