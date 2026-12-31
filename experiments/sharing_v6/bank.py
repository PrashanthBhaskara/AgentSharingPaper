"""Disjoint balanced binary tasks from four pinned UCI data sources. No service calls."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import random
import sys

import numpy as np

from experiments.sharing_v2.design import MODELS, EFFORTS, digest, put, read
from .sources import read_source, HASHES

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
NAME='transfer-20261231-v6'
HOME=ROOT/'runs/dhruv_v6'/NAME
PLANS=ROOT/'research/plans/2026-12-31/transfer_v6'
OUT=ROOT/'research/reports/2026-12-31/transfer_v6'
REG=PLANS/'RESERVED_v6.json'
BANK=PLANS/'BANK_v6.json'
PLAN=PLANS/'PROTOCOL_v6.md'
SEED=636301
SPLITS=('calibration','test')
CORPORA={'beans':15,'sat':15,'pen':21,'forest':21}
SETTINGS=tuple(product(MODELS,EFFORTS))
MASKS=('00','10','01','11')
N=288
CUT=480


def allocate(name,y,rng):
    counts=Counter(y)
    labels=sorted(counts)
    if name=='beans':
        labels.remove('BOMBAY')  # Too few observations for five repeated contrasts.
    all_pairs=list(combinations(labels,2))
    for _ in range(20000):
        pairs=rng.sample(all_pairs,CORPORA[name])
        # A cluster has four tasks, four shifted peer slots and four matched slots.
        # Count demand before drawing any observations. No model scores are used.
        demand=Counter()
        oriented=[]
        for a,b in pairs:
            if rng.randrange(2):
                a,b=b,a
            demand[a]+=4*34
            demand[b]+=4*26
            oriented.append((a,b))
        if any(demand[l]>counts[l] for l in labels):
            continue
        tasks=[]
        for g,(a,b) in enumerate(oriented):
            for k,scenario in enumerate(MASKS):
                tasks.append(dict(cluster=f'{name}-{g:02d}',positive=a,negative=b,
                                  shifts=scenario,model_slot=(k+g)%4))
        slots=[(i,key) for i,t in enumerate(tasks) for key,c in enumerate(t['shifts']) if c=='1']
        rng.shuffle(slots)
        for t in tasks:
            t['peers']=[t['negative']]*2
        for i,key in slots:
            t=tasks[i]
            available=[l for l in labels if l not in (t['positive'],t['negative'])
                       and counts[l]-demand[l]>=8]
            if not available:
                break
            c=rng.choice(available)
            t['peers'][key]=c
            demand[c]+=8
        else:
            return tasks
    raise ValueError('Infeasible allocation')


def correlation(prob,y):
    xx=prob-prob.mean()
    yy=y-y.mean()
    denom=np.linalg.norm(xx)*np.linalg.norm(yy)
    return round(float((xx@yy)/denom),6) if denom else 0.


def predict(p,x):
    return np.where(x[:,p['col']]>=p['cut'],p['right'],p['left'])


def candidate(col,x,y,sample,shift):
    # Only the first eight rows set threshold and probabilities.
    z=x[:8,col]
    train=y[:8]
    cut=float((z[train==0].mean()+z[train==1].mean())/2)
    right=z>=cut
    def smooth(mask):
        return round(float((1+train[mask].sum())/(2+mask.sum())),8)
    p=dict(col=col,cut=cut,left=smooth(~right),right=smooth(right),sample=sample,
           shifted=int(shift),n=8)
    prob=predict(p,x)
    for k,sl in enumerate((slice(0,8),slice(8,16)),1):
        p['r'+str(k)]=correlation(prob[sl],y[sl])
        p['loss'+str(k)]=round(float(np.mean((prob[sl]-y[sl])**2)),6)
    return p


def make_corpus(src,name):
    x,y,ids=read_source(src,name)
    rng=random.Random(SEED+list(CORPORA).index(name))
    tasks=allocate(name,y,rng)
    pools={key:np.flatnonzero(y==key).tolist() for key in sorted(set(y))}
    for pool in pools.values():
        rng.shuffle(pool)
    dataset,registry,truth=[],[],{}
    used=set()
    for i,t in enumerate(tasks):
        case=f'{name}_{i:03d}'
        split=SPLITS[int(name in ('pen','forest'))]
        model,effort=SETTINGS[t.pop('model_slot')]
        def draw(neg,n):
            assert neg!=t['positive']
            order=[pools[key].pop() for _ in range(n//2) for key in (neg,t['positive'])]
            assert len(set(order))==n and not set(order)&used
            used.update(order)
            return x[order],(y[order]==t['positive']).astype(float),ids[order].tolist()
        batches=[draw(negative,16) for negative in [t['negative']]+t['peers']]
        tx,ty,test_ids=draw(t['negative'],20)
        cols=rng.sample(range(10 if name=='forest' else x.shape[1]),10)
        panels=[]
        for k in range(4):
            sample=max(0,k-1)
            shifted=sample>0 and t['peers'][sample-1]!=t['negative']
            bx,by,_=batches[sample]
            group=[candidate(col,bx,by,sample,shifted) for col in cols[k*2:k*2+2]]
            if k>=2:
                # Shared archives sometimes expose the same record to both scouts.
                if shifted:
                    group.append(candidate(cols[6+k],bx,by,sample,shifted))
                else:
                    group.append(rng.choice(panels[k-2]))
            rng.shuffle(group)
            panels.append(group)
        evidence=dict(task=case,panels=panels,probe=[[predict(p,batches[0][0]).tolist()
                     for p in group] for group in panels])
        answer=dict(y=ty.astype(int).tolist(),prob=[[predict(p,tx).tolist()
                    for p in group] for group in panels])
        row=dict(task=case,corpus=name,split=split,model=model,effort=effort,
                 training_ids=[b[-1] for b in batches],test_ids=test_ids,**t)
        row.update(fingerprint=digest([HASHES[name],row]),evidence=digest(evidence),key=digest(answer))
        registry.append(row)
        dataset.append(evidence)
        truth[case]=answer
    assert len(used)==68*len(tasks)
    return dataset,registry,truth


def generate(src):
    data,metadata,answers=[],[],{}
    for name in CORPORA:
        d,r,a=make_corpus(src,name)
        data.extend(d)
        metadata.extend(r)
        answers.update(a)
    assert len({r['fingerprint'] for r in metadata})==len(data)==len(answers)==N
    return metadata,data,answers


def reserve():
    rows,data,answers=generate(HOME/'originals')
    for f in (ROOT/'research/plans').rglob('RESERVED*.json'):
        if f!=REG:
            previous=read(f)
            for key in ('task','fingerprint'):
                assert not {r[key] for r in rows}&{r[key] for r in previous}
    for f in (ROOT/'runs').rglob('manifest.json'):
        assert read(f).get('config',{}).get('fingerprint') not in {r['fingerprint'] for r in rows}
    PLANS.mkdir(parents=True,exist_ok=True)
    put(REG,rows)
    put(BANK,data)
    for split in SPLITS:
        put(HOME/(split+'.answers.json'),{r['task']:answers[r['task']] for r in rows if r['split']==split})
    print('Reserved',Counter(r['corpus'] for r in rows),'on',len(rows)*68,'distinct records.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['reserve']:
        reserve()
    elif len(sys.argv)==3 and sys.argv[1]=='verify':
        rows,data,answers=generate(Path(sys.argv[2]))
        assert read(REG)==rows and read(BANK)==data
        for split in SPLITS:
            assert read(OUT/split/'answers.json')=={r['task']:answers[r['task']] for r in rows if r['split']==split}
        print('Rebuilt all observed features, evidence, target labels and candidate predictions.')
    else:
        raise SystemExit('reserve | verify SOURCE_FOLDER')
