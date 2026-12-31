"""Fresh class-pair clusters, distinct training, routing probe and test observations."""
from collections import Counter
from itertools import product, combinations
from pathlib import Path
import random
import sys

import numpy as np
from experiments.sharing_v2.design import MODELS, EFFORTS, digest, put, read
from experiments.sharing_v6.bank import candidate, predict
from .sources import data, FILES

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
NAME='competition-20261231-v7'
HOME=ROOT/'runs/dhruv_v7'/NAME
PLANS=ROOT/'research/plans/2026-12-31/competition_v7'
OUT=ROOT/'research/reports/2026-12-31/competition_v7'
REG=PLANS/'RESERVED_v7.json'
BANK=PLANS/'BANK_v7.json'
PLAN=PLANS/'PROTOCOL_v7.md'
SEED=751129
SPLITS=('calibration','test')
CORPORA={'optical':24,'spoken':24,'letters':42,'fashion':42}
SETTINGS=tuple(product(MODELS,EFFORTS))
BUDGETS=(48,96)
SEND=('100','010','001','110','101','011','111')
ACTIONS=('000',)+SEND
BRANCHES=SEND+('wide',)
TEST_BRANCHES=BRANCHES+('repeat',)
RECEIVERS=2280
N=264
CUT=768


def allocate(name,y,rng):
    counts=Counter(y)
    all_pairs=list(combinations(sorted(counts),2))
    # Each pair supplies two disjoint episodes with complementary shift patterns.
    for _ in range(3000):
        slots=counts.copy()
        pairs=[]
        for first,second in rng.sample(all_pairs,len(all_pairs)):
            a,b=(first,second) if rng.randrange(2) else (second,first)
            if slots[a]<92 or slots[b]<68:
                a,b=b,a
            if slots[a]<92 or slots[b]<68:
                continue
            slots[a]-=92
            slots[b]-=68
            pairs.append((a,b))
            if len(pairs)==CORPORA[name]:
                break
        if len(pairs)<CORPORA[name]:
            continue
        choices=[]
        order=list(range(len(pairs)))
        rng.shuffle(order)
        for i,(a,b) in enumerate(pairs):
            pattern=f'{order[i]%8:03b}'
            for k,cap in enumerate(BUDGETS):
                shifts=pattern if k==0 else ''.join('1' if c=='0' else '0' for c in pattern)
                slot=(i+2*k+2*(name=='fashion'))%4
                choices.append(dict(cluster=f'{name}-{i:02}',positive=a,negative=b,
                       shifts=shifts,peers=[b]*3,budget=cap,setting=slot))
        needed=[(t,j) for t in choices for j,c in enumerate(t['shifts']) if c=='1']
        rng.shuffle(needed)
        for t,j in needed:
            options=[u for u in sorted(slots) if slots[u]>=8 and u not in (t['positive'],t['negative'])]
            if not options:
                break
            c=rng.choice(options)
            slots[c]-=8
            t['peers'][j]=c
        else:
            return choices
    raise ValueError('Feasibility exhausted')


def corpus(root,name):
    x,y,index=data(root,name)
    rng=random.Random(SEED+list(CORPORA).index(name))
    specs=allocate(name,y,rng)
    pools={a:np.flatnonzero(y==a).tolist() for a in sorted(set(y))}
    for v in pools.values():
        rng.shuffle(v)
    rows,bank,keys=[],[],{}
    for i,s in enumerate(specs):
        task=f'contest_{name}_{i:03}'
        split=SPLITS[int(name in ('letters','fashion'))]
        model,effort=SETTINGS[s.pop('setting')]
        def draw(b,n):
            order=[pools[label].pop() for _ in range(n//2) for label in (b,s['positive'])]
            return x[order],(y[order]==s['positive']).astype(int),index[order].tolist()
        samples=[draw(label,16) for label in [s['negative']]+s['peers']]
        px,py,probe=draw(s['negative'],8)
        tx,ty,test=draw(s['negative'],20)
        panels=[]
        used=set()
        archive=[0,1,2]
        rng.shuffle(archive)
        for j,(xx,yy,_) in enumerate(samples):
            shift=j!=0 and s['shifts'][j-1]=='1'
            count=2 if j and not shift else 3
            cols=[int(k) for k in np.flatnonzero(np.ptp(xx[:8],axis=0)>0) if k not in used]
            if len(cols)<count:
                cols.extend(k for k in range(x.shape[1]) if k not in used and k not in cols)
            selected=rng.sample(cols,count)
            used.update(selected)
            group=[candidate(c,xx,yy,j,shift) for c in selected]
            if count==2:
                group.append(panels[0][archive[j-1]])
            rng.shuffle(group)
            panels.append(group)
        # The routing probe is independent of every scout's choice and of evaluation.
        preds=[[predict(p,px).tolist() for p in group] for group in panels]
        screen=dict(task=task,budget=s['budget'],panels=panels,probe=dict(y=py.tolist(),prob=preds))
        answer=dict(y=ty.tolist(),prob=[[predict(p,tx).tolist() for p in g] for g in panels])
        row=dict(task=task,corpus=name,split=split,model=model,effort=effort,
                 source_ids=[z[-1] for z in samples],probe_ids=probe,test_ids=test,**s)
        row.update(fingerprint=digest([FILES,row]),evidence=digest(screen),key=digest(answer))
        rows.append(row)
        bank.append(screen)
        keys[task]=answer
    return rows,bank,keys


def generate(root):
    rows,bank,keys=[],[],{}
    for name in CORPORA:
        r,b,k=corpus(root,name)
        rows.extend(r)
        bank.extend(b)
        keys.update(k)
    assert len({r['fingerprint'] for r in rows})==len(keys)==len(rows)==N
    used=[(r['corpus'],i) for r in rows for i in sum(r['source_ids'],r['probe_ids']+r['test_ids'])]
    assert len(set(used))==len(used)==92*N
    return rows,bank,keys


def reserve():
    rows,bank,keys=generate(HOME/'originals')
    for path in (ROOT/'research/plans').rglob('RESERVED*.json'):
        old=read(path)
        for field in ('task','fingerprint'):
            assert not {r[field] for r in rows}&{r[field] for r in old}
    for path in (ROOT/'runs').rglob('manifest.json'):
        assert read(path).get('config',{}).get('fingerprint') not in {r['fingerprint'] for r in rows}
    PLANS.mkdir(parents=True,exist_ok=True)
    put(REG,rows)
    put(BANK,bank)
    for split in SPLITS:
        put(HOME/(split+'.answers.json'),{r['task']:keys[r['task']] for r in rows if r['split']==split})
    print('Reserved',Counter(r['corpus'] for r in rows),'from',92*N,'distinct rows.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['reserve']:
        reserve()
    elif len(sys.argv)==3 and sys.argv[1]=='verify':
        rows,bank,answers=generate(Path(sys.argv[2]))
        assert read(REG)==rows and read(BANK)==bank
        for split in SPLITS:
            assert read(OUT/split/'answers.json')=={r['task']:answers[r['task']] for r in rows if r['split']==split}
        print('Regenerated bank, measurements, row assignments and all answer keys.')
    else:
        raise SystemExit('reserve | verify SOURCE_FOLDER')
