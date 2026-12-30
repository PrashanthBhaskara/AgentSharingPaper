"""Score each retained trial once from immutable receipts. Never executes generated code."""
import collections
import csv
import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import sys

import numpy as np

from experiments.sharing_v2.dispatch import flags, VERSION
from .design import (HOME, ROOT, REG, NAME, ARMS, SETTINGS, SCHEMAS, 
                    read, put, sha, digest, build, schedule, render, panels, baseline, line, validate, states)

REPORT = ROOT/'research/reports/2026-12-30/novelty_v4'


def csv_text(rows):
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def sums(y,z):
    # Additive block summaries allow review without inference or per-row labels.
    assert np.isfinite(z).all() and y.shape==z.shape
    return [float(b@b) for b in np.array_split(y-z,10)]


def losses(val,test,t,mu):
    values = {'val':sums(t.y_val,val),'risk':sums(mu,test),'noisy':sums(t.y_test,test)}
    summary = {k:math.fsum(a)/(750 if k=='val' else 10000) for k,a in values.items()}
    return summary,values


def relevant(p,key):
    # Association correctness only, not exact recovery of a structural mechanism.
    for term in key['terms']:
        kinds = ('gated_square',) if p['form']=='square' else ('lin','tanh','gated_linear')
        if term['feature_names'][0]==p['feature'] and term['type'] in kinds:
            sign = all(float(p[k])*term['coef']>0 for k in ['find','check'])
            return term['type'],int(sign)
    return 'no_matching_marginal_effect',0


def receipt(job,material,lock):
    p = HOME/'calls'/job['id']
    result,start,raw = [read(p/name) for name in ('result.json','start.json','response.json')]
    assert start['job']==result['job']==job and start['cli']==VERSION
    assert start['flags']==flags(job) and start['freeze']==digest(lock)
    text = render(job,material)
    assert text==(p/'prompt.txt').read_text() and sha(text.encode())==start['prompt']
    assert all(raw[k]==result[k] for k in ['messages','events','usage','exit'])
    assert not any(e.startswith('unexpected:') for e in raw['events'])
    assert raw['events'].count('turn.completed')==int(bool(raw['usage']))
    assert result['status'] in ('ok','invalid','timeout','malformed')
    if result['status']=='ok':
        assert raw['exit']==0 and len(raw['messages'])==1 and raw['usage']
        response = json.loads(raw['messages'][0])
        if job['stage']=='scout':
            assert response=={'choice':result['choice']}
        else:
            assert response=={'model_py':(p/'model.py').read_text()}
            assert read(p/'grade.json')['exit']==0
            assert result['receipt']==dict(model=sha((p/'model.py').read_bytes()),
                    runner=sha((ROOT/'harness/runner.py').read_bytes()),
                    predictions=sha((p/'isolated/predictions.npz').read_bytes()))
    u = result['usage'] or {}
    assert 0<=u.get('cached_input_tokens',0)<=u.get('input_tokens',0)
    return dict(id=job['id'],task=f"wide_{job['i']:03}",position=job['position'],
          model=job['model'],effort=job['effort'],status=result['status'],started=start['start'],
          finish=result['finish'],seconds=result['seconds'],turns=raw['events'].count('turn.completed'),
          retries=sum('Reconnecting' in k for k in raw['events']),
          rate_limits=sum('429 Too Many Requests' in k for k in raw['events']),
          input_tokens=u.get('input_tokens',0),cached_tokens=u.get('cached_input_tokens',0),
          output_tokens=u.get('output_tokens',0),reasoning_tokens=u.get('reasoning_output_tokens',0),
          prompt_sha256=start['prompt'],prompt_bytes=len(text.encode()),
          response_sha256=sha((p/'response.json').read_bytes()),result_sha256=sha((p/'result.json').read_bytes()))


def gate_checks(jobs):
    gates=[]
    for stage,assignments in jobs.items():
        released = {}
        for p in (HOME/'gates').glob(stage+'-*.json'):
            g = read(p)
            t = datetime.datetime.fromisoformat(g['launch']).timestamp()
            assert 0<=g['weekly_percent']<20 and -8<=t-g['checked_at']<150
            assert 1<=len(g['ids'])==g['hi']-g['lo']<=48
            assert stage==g['stage']
            for k,id_ in enumerate(g['ids'],g['lo']):
                assert k not in released
                released[k]=id_
            gates.append({k:v for k,v in g.items() if k!='ids'})
        assert released=={j['position']:j['id'] for j in assignments}
    return sorted(gates,key=lambda x:x['checked_at'])


def audit():
    jobs={s:schedule(s) for s in SCHEMAS}
    lock = validate('scout')
    assert validate('receive')==lock
    msg = read(HOME/'messages.json')
    assert msg==states()
    frozen=read(HOME/'messages.lock.json')
    assert frozen['states']==digest(msg)
    assigned=collections.defaultdict(list)
    for js in jobs.values():
        for j in js:
            assigned[j['i']].append(j)
    expected = {j['id'] for js in jobs.values() for j in js}
    assert len(expected)==1792 and expected=={p.name for p in (HOME/'calls').iterdir()}
    assert not list((HOME/'calls').glob('*/hold.json'))
    gates = gate_checks(jobs)
    registry=read(REG)
    assert {r['index'] for r in registry}==set(assigned)
    sources,workers,deliveries,cases,blocks = [],[],[],[],{}
    for row in registry:
        i,task = row['index'],row['task']
        state=msg[str(i)]
        p=build(i)
        t=p.data
        assert p.fingerprint()==row['fingerprint'] and p.name==task
        src=HOME/'inputs'/task
        kit=src/'kit.npz'
        assert sha(kit.read_bytes())==lock['inputs'][str(i)]['kit']
        n=len(t.y_train)//2
        X,y=t.X_train[n:],t.y_train[n:]
        with np.load(kit,allow_pickle=False) as z:
            assert set(z.files)=={'X_train','y_train','X_val','X_test','columns'}
            for k,arr in [('X_train',X),('y_train',y),('X_val',t.X_val),('X_test',t.X_test),
                          ('columns',np.array(t.columns))]:
                assert np.array_equal(z[k],arr)
        views=panels(i,t.X_train,t.y_train)
        assert views==read(src/'panels.json') and digest(views)==lock['inputs'][str(i)]['panels']
        assert len({z['feature'] for z in state['base']+state['pair']})==4
        # Base model uses two columns only. The separate mechanical reference
        # fits one additional term and is never sent to a worker.
        def ridge(extra):
            a,b=baseline([t.X_val,t.X_test],X,y,state['base']+extra)
            return losses(a,b,t,p.mean)
        start,blocks[task]=ridge([])
        supported = []
        for side,pair in enumerate(state['pair']):
            kind,ok=relevant(pair,p.key)
            supported.append(ok)
            ref,blocks[task+'-'+str(side)]=ridge([pair])
            deliveries.append(dict(task=task,side=side,packet=line(pair),**pair,
                     matching_mechanism=kind,supported=ok,base_one=line(state['base'][0]),
                     base_two=line(state['base'][1]),term_val=ref['val'],term_risk=ref['risk'],
                     term_retained=int(ref['val']<start['val'])))
        cases.append(dict(task=task,stratum=row['stratum'],n_train=len(t.y_train),n_fit=n,
               noise_variance=t.noise_var,conditional_share=row['conditional_share'],
               correct_reports=sum(supported),fingerprint=p.fingerprint(),**start))
        for j in assigned[i]:
            if j['stage']=='scout':
                k=j['scout']
                c=state['by_scout'][k]
                sources.append(dict(**receipt(j,views,lock),group=k,choice=c or '',
                                    **{k:line(v) for k,v in zip('ABCD',views[k])}))
                continue
            rec=receipt(j,state,lock)
            assert frozen['prompts'][j['position']]==digest(render(j,state))
            directory=HOME/'calls'/j['id']
            ok=rec['status']=='ok'
            raw=read(directory/'result.json')
            if ok:
                with np.load(directory/'isolated/predictions.npz',allow_pickle=False) as z:
                    attempt,blocks[j['id']]=losses(z['val'],z['test'],t,p.mean)
            else:
                attempt=start
                blocks[j['id']]=blocks[task]
            keep=not ok or start['val']<=attempt['val']
            chosen=start if keep else attempt
            side,arm=j['side'],j['arm']
            packet='' if arm=='silent' else line(state['pair'][side if arm=='repeat' else 1-side])
            workers.append(dict(**rec,side=side,arm=arm,note=line(state['pair'][side]),
                 inbound=packet,retained_start=int(keep),model_sha256=raw.get('receipt',{}).get('model',''),
                 predictions_sha256=raw.get('receipt',{}).get('predictions',''),
                 **{'submitted_'+k:v for k,v in attempt.items()},**chosen))
    assert len(workers)==1536 and len(sources)==256 and len(deliveries)==128
    order=lambda rows:sorted(rows,key=lambda r:r['position'])
    return {'tasks.csv':csv_text(cases),'scouts.csv':csv_text(order(sources)),
            'packets.csv':csv_text(deliveries),'continuations.csv':csv_text(order(workers)),
            'squared_errors.json':json.dumps(blocks,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n',
            'lock.json':json.dumps(dict(freeze=lock,gates=gates,messages=frozen['states'],
                               prompt_manifest=digest(frozen['prompts'])),indent=2,sort_keys=True)+'\n'}


if __name__=='__main__':
    assert __debug__
    result=audit()
    if sys.argv[1:]==['export']:
        REPORT.mkdir(parents=True,exist_ok=False)
        for k,text in result.items():
            put(REPORT/k,text)
    elif sys.argv[1:]==['verify']:
        for k,text in result.items():
            assert (REPORT/k).read_bytes()==text.encode(),k
    else:
        raise SystemExit('export | verify')
    print('Checked all 1,792 assignments, frozen messages, prompt and CLI receipts, predictions and scores.')
