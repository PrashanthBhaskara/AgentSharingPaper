"""Separate public audit with no model execution. Regenerate each task and verify coverage.
Run python -B -m experiments.sharing_v4.independent from the repository root.
"""
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import statistics

import numpy as np
from scipy.stats import t as student
from statsmodels.stats.multitest import multipletests

from experiments.sharing_v2.native_bank import build
from experiments.sharing_v4.design import (REG, read, panels, schedule, render, digest,
                              line, checkpoint)

F = Path('research/reports/2026-12-30/novelty_v4')
ARMS=('silent','repeat','new')
MODELS=('gpt-6-luna','gpt-6.3-astra')
CONTRASTS=[('repeat','new'),('silent','new'),('silent','repeat')]


def rows(name):
    with (F/(name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def check(a,b):
    assert math.isclose(float(a),float(b),abs_tol=1.e-10,rel_tol=1.e-9),(a,b)


def rebuilt(x,p):
    v=x[:,int(p['feature'][1:])-1]
    if p['form']=='linear':
        return v
    if p['form']=='square':
        return v**2-1
    assert p['form']=='tanh__'
    return np.tanh(1.5*v)


def supported(p,t):
    # Nonzero direction of the marginal association in the population.
    names = [z for z in t.key['terms'] if z['feature_names'][0]==p['feature']]
    if not names or names[0]['type']=='sin_product':
        return False
    z=names[0]
    if (z['type']=='gated_square') != (p['form']=='square'):
        return False
    return all(np.sign(float(p[k]))==np.sign(z['coef']) for k in ('find','check'))


def run():
    assert __debug__
    metric=read(F/'metrics.json')
    matrix=read(F/'squared_errors.json')
    ledger=rows('continuations')
    base={r['task']:r for r in rows('tasks')}
    packets={(p['task'],int(p['side'])):p for p in rows('packets')}
    scouts={(r['task'],int(r['group'])):r for r in rows('scouts')}
    registry=read(REG)
    assert len(base)==len(registry)==64 and set(base)=={t['task'] for t in registry}
    assert len(ledger)==1536 and len(packets)==128 and len(scouts)==256
    assert len({r['id'] for r in ledger+list(scouts.values())})==1792
    views={}
    for task in registry:
        name=task['task']
        problem=build(task['index'])
        t=problem.data
        assert problem.fingerprint()==task['fingerprint']==base[name]['fingerprint']
        X,y=t.X_train,t.y_train
        n=len(y)//4
        candidates=panels(task['index'],X,y)
        choices=[]
        for k,g in enumerate(candidates):
            rec=scouts[name,k]
            choices.append(rec['choice'] or None)
            for letter,d in zip('ABCD',g):
                assert line(d)==rec[letter]
                col=rebuilt(X,d)
                for j,label in enumerate(['find','check']):
                    s=slice(n*j,n*(j+1))
                    corr=np.corrcoef(col[s],y[s])[0,1]
                    assert abs(corr-float(d[label]))<=.0000500001
        state=checkpoint(candidates,choices)
        views[name]=candidates,state
        assert len(set(p['feature'] for p in state['base']+state['pair']))==4
        for side,report in enumerate(state['pair']):
            pkt=packets[name,side]
            assert line(report)==pkt['packet']
            assert supported(report,problem)==bool(int(pkt['supported']))
        # Solve the checkpoint by augmented least squares rather than normal equations.
        d=np.column_stack([rebuilt(X[2*n:],p) for p in state['base']])
        mu=d.mean(0)
        scale=d.std(0)
        train=np.vstack(((d-mu)/scale,math.sqrt(3)*np.eye(2)))
        target=y[2*n:]
        weight=np.linalg.lstsq(train,np.r_[target-target.mean(),0.,0.],rcond=None)[0]
        for x,z,key in [(t.X_val,t.y_val,'val'),(t.X_test,problem.mean,'risk'),(t.X_test,t.y_test,'noisy')]:
            new=np.column_stack([rebuilt(x,p) for p in state['base']])
            pred=target.mean()+(new-mu)/scale@weight
            check(np.mean((pred-z)**2),base[name][key])
    # Check that every public job hash commits to the expected textual treatment.
    prompts=[]
    for stage,items in [('scout',scouts.values()),('receive',ledger)]:
        by_id={q['id']:q for q in items}
        for job in schedule(stage):
            r=by_id[job['id']]
            name=f"wide_{job['i']:03}"
            assert name==r['task'] and int(r['position'])==job['position']
            assert (r['model'],r['effort'])==(job['model'],job['effort'])
            text=render(job,views[name][stage=='receive'])
            assert hashlib.sha256(text.encode()).hexdigest()==r['prompt_sha256']
            if stage=='receive':
                prompts.append(digest(text))
                assert r['arm']==job['arm'] and int(r['side'])==job['side']
                incoming=r['inbound']
                assert text.endswith('Incoming peer report  '+(incoming or '(none)')+'\n')
                assert r['note']==packets[name,int(r['side'])]['packet']
                f=packets[name,1-int(r['side'])]['feature']
                assert '\n'.join(text.splitlines()[-4:]).count(f)==int(r['arm']=='new')
                assert text.count(r['note'])==(2 if r['arm']=='repeat' else 1)
    assert digest(prompts)==read(F/'lock.json')['prompt_manifest']
    assert Counter(Counter(prompts).values())=={4:384}
    decisions={}
    for r in ledger:
        name=r['task']
        sig=(name,r['model'],r['effort'],int(r['side']),r['arm'])
        assert sig not in decisions
        losses=matrix[r['id']]
        use = r['status']=='ok' and math.fsum(losses['val'])/750<math.fsum(matrix[name]['val'])/750
        assert use!=bool(int(r['retained_start']))
        values=losses if use else matrix[name]
        decisions[sig]=math.fsum(values['risk'])/10000
        check(decisions[sig],r['risk'])
    table=defaultdict(dict)
    for name in base:
        for arm in ARMS:
            table[name][arm]=statistics.mean(decisions[name,m,e,b,arm]
               for m,e,b in product(MODELS,['low','high'],[0,1]))
    for r in rows('task_effects'):
        for arm in ARMS:
            check(table[r['task']][arm],r[arm])
    pv=[]
    names=[]
    for u,v in CONTRASTS:
        key=v+'_vs_'+u
        names.append(key)
        grouped=defaultdict(list)
        for t,a in table.items():
            grouped[base[t]['stratum']].append(a[u]-a[v])
        q=metric['primary']['comparisons'][key]
        assert len(grouped)==8 and {len(g) for g in grouped.values()}=={8}
        means=[statistics.mean(g) for g in grouped.values()]
        pieces=[statistics.variance(g)/(8*8*8) for g in grouped.values()]
        m=statistics.mean(means)
        var=math.fsum(pieces)
        df=var**2/math.fsum(x*x/7 for x in pieces)
        p=2*student.cdf(-abs(m)/math.sqrt(var),df)
        pv.append(p)
        check(m,q['gain'])
        check(df,q['df'])
        check(p,q['p'])
        for k,value in zip(['lo','hi'],student.interval(.95,df,loc=m,scale=math.sqrt(var))):
            check(value,q[k])
    for key,p in zip(names,multipletests(pv,method='holm')[1]):
        check(p,metric['primary']['comparisons'][key]['p_holm'])
    print('Independent audit passed for task data, evidence, visibility, validation, all contrasts and Holm tests.')


if __name__=='__main__':
    run()
