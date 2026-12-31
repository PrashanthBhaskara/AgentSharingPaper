"""Score each retained trial once from immutable receipts. Never executes generated code."""
import collections
import csv
import datetime
import io
import json
import math
import sys

import numpy as np

from experiments.sharing_v2.dispatch import flags, VERSION
from .design import (HOME, ROOT, REG, OUT, ARMS, SPLITS, CUT, SCHEMAS, packet, strength,
                    read, put, sha, digest, build, schedule, render, panels, baseline, line, validate, states)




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


def gate_checks(jobs,split):
    gates=[]
    for stage,assignments in jobs.items():
        released = {}
        for p in (HOME/'gates').glob(stage+'-*.json'):
            g = read(p)
            if stage=='receive':
                assert g['hi']<=CUT or g['lo']>=CUT
                if (g['lo']>=CUT)!=(split=='test'):
                    continue
            t = datetime.datetime.fromisoformat(g['launch']).timestamp()
            assert 0<=g['weekly_percent']<40 and -8<=t-g['checked_at']<150
            assert 1<=len(g['ids'])==g['hi']-g['lo']<=48
            assert stage==g['stage']
            for k,id_ in enumerate(g['ids'],g['lo']):
                assert k not in released
                released[k]=id_
            gates.append({k:v for k,v in g.items() if k!='ids'})
        assert released=={j['position']:j['id'] for j in assignments}
    return sorted(gates,key=lambda x:x['checked_at'])


def menu(registry,msg):
    rows=[]
    for r in registry:
        state=msg[str(r['index'])]
        for a in ARMS[1:]:
            rows.append(dict(task=r['task'],arm=a,model=r['model'],effort=r['effort'],
                base_one=line(state['base'][0]),base_two=line(state['base'][1]),
                note=line(state['note']),inbound=packet(state,a)))
    return rows


def audit(split):
    assert split in SPLITS
    jobs={'scout':schedule('scout'),
          'receive':[j for j in schedule('receive') if j['split']==split]}
    lock=validate('scout')
    assert validate('receive')==lock
    msg=read(HOME/'messages.json')
    assert msg==states()
    frozen=read(HOME/'messages.lock.json')
    assert frozen['states']==digest(msg)
    assigned=collections.defaultdict(list)
    for js in jobs.values():
        for j in js:
            assigned[j['i']].append(j)
    expected={j['id'] for js in jobs.values() for j in js}
    all_ids={j['id'] for stage in SCHEMAS for j in schedule(stage)}
    present={p.name for p in (HOME/'calls').iterdir()}
    assert len(expected)==1248 and expected<=present<=all_ids
    if split=='test':
        assert present==all_ids and len(present)==1728
        assert read(OUT/'fit/seal.json')==read(HOME/'seal.json')
    assert not list((HOME/'calls').glob('*/hold.json'))
    gates=gate_checks(jobs,split)
    registry=[r for r in read(REG) if r['split']==split]
    assert len(registry)==96
    assert csv_text(menu(registry,msg))==(OUT/(split+'_menu.csv')).read_text()
    sources,workers,readers,cases,blocks = [],[],[],[],{}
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
        assert len(assigned[i])==9
        def ridge(extra):
            a,b=baseline([t.X_val,t.X_test],X,y,state['base']+extra)
            return losses(a,b,t,p.mean)
        start,blocks[task]=ridge([])
        # Separate deterministic reader. Both delivery rules start with the same notebook.
        known=[state['note']]
        exclude={q['feature'] for q in state['base']+known}
        best=min((q for panel in views for q in panel if q['feature'] not in exclude),
                 key=lambda q:(-strength(q),q['feature']))
        control,blocks[task+'-known']=ridge(known)
        for label,term in [('peer',state['peer']),('rank',best)]:
            alt,blocks[task+'-'+label]=ridge(known+[term])
            keep=alt['val']>=control['val']
            readers.append(dict(task=task,selection=label,term=line(term),
                     control=control['risk'],proposed=alt['risk'],retain_known=int(keep),
                     risk=control['risk'] if keep else alt['risk']))
        cases.append(dict(task=task,stratum=row['stratum'],n_train=len(t.y_train),n_fit=n,
               noise_variance=t.noise_var,conditional_share=row['conditional_share'],
               fingerprint=p.fingerprint(),**start))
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
            arm=j['arm']
            inbound='' if arm=='silent' else packet(state,arm)
            workers.append(dict(**rec,arm=arm,note=line(state['note']),
                 inbound=inbound,retained_start=int(keep),model_sha256=raw.get('receipt',{}).get('model',''),
                 predictions_sha256=raw.get('receipt',{}).get('predictions',''),
                 **{'submitted_'+k:v for k,v in attempt.items()},**chosen))
    assert len(workers)==480 and len(sources)==384 and len(readers)==192
    order=lambda rows:sorted(rows,key=lambda r:r['position'])
    return {'tasks.csv':csv_text(cases),'scouts.csv':csv_text(order(sources)),
            'reader.csv':csv_text(readers),'continuations.csv':csv_text(order(workers)),
            'squared_errors.json':json.dumps(blocks,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n',
            'lock.json':json.dumps(dict(freeze=lock,gates=gates,messages=frozen['states'],
                               prompt_manifest=digest(frozen['prompts'])),indent=2,sort_keys=True)+'\n'}


def main():
    assert __debug__
    if sys.argv[1:]==['menus']:
        msg=states()
        assert msg==read(HOME/'messages.json')
        assert len(list((HOME/'calls').iterdir()))==768
        OUT.mkdir(parents=True)
        for split in SPLITS:
            rows=[r for r in read(REG) if r['split']==split]
            put(OUT/(split+'_menu.csv'),csv_text(menu(rows,msg)))
        print('Recorded pre-delivery evidence only for 768 opportunities.')
        return
    if len(sys.argv)!=3 or sys.argv[1] not in ('export','verify') or sys.argv[2] not in SPLITS:
        raise SystemExit('menus | {export,verify} {calibration,test}')
    mode,split=sys.argv[1:]
    if split=='calibration' and mode=='export':
        assert len(list((HOME/'calls').iterdir()))==1248
    result=audit(split)
    target=OUT/split
    if mode=='export':
        target.mkdir()
        for name,text in result.items():
            put(target/name,text)
    else:
        for name,text in result.items():
            assert (target/name).read_bytes()==text.encode(),name
    print('Verified',split,'inputs, 384 scouts, 480 receiver receipts and prediction losses.')


if __name__=='__main__':
    main()
