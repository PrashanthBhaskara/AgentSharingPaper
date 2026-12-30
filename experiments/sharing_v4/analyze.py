"""Public analysis. No private records, model invocations or generated program execution."""
import collections
import csv
import itertools
import io
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np
from scipy.stats import t as student

OUT = Path('research/reports/2026-12-30/novelty_v4')
ARMS = ('silent','repeat','new')
COMPARE = {'new_vs_repeat':('repeat','new'),'new_vs_silent':('silent','new'),
           'repeat_vs_silent':('silent','repeat')}
L,A = ('gpt-6-luna','gpt-6.3-astra')
SETTINGS = tuple(f'{m}/{e}' for m in [L,A] for e in ['low','high'])
EPS = 1.e-10


def avg(vals):
    return statistics.fmean(vals)


def get(name):
    with (OUT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def txt(data):
    buff=io.StringIO(newline='')
    w=csv.DictWriter(buff,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(data)
    return buff.getvalue()


def signs(v):
    return dict(improved=int(sum(x>EPS for x in v)),harmed=int(sum(x< -EPS for x in v)),
                tied=int(sum(abs(x)<=EPS for x in v)))


def holm(p):
    order=sorted(p,key=p.get)
    peak=0.
    ans={}
    for i,k in enumerate(order):
        peak=max(peak,(len(order)-i)*p[k])
        ans[k]=min(1.,peak)
    return ans


def paired(x,bootstrap=False):
    # Equal-sized rows are the design strata. Columns are independent task seeds.
    v=np.asarray(x,dtype=float)
    assert v.shape==(8,8) and np.isfinite(v).all()
    g=float(v.mean())
    parts=v.var(axis=1,ddof=1)/8/64
    se=math.sqrt(parts.sum())
    if se>0.:
        df=float(parts.sum()**2/(parts@parts/7))
        radius=float(student.ppf(.975,df)*se)
        p=float(2*student.sf(abs(g/se),df))
    else:
        df,radius,p=None,0.,1. if abs(g)<=EPS else 0.
    result=dict(gain=g,se=se,df=df,lo=g-radius,hi=g+radius,p=p,
           loo_min=float((v.sum()-v.max())/63),loo_max=float((v.sum()-v.min())/63),
           median=float(np.median(v)),**signs(v.ravel()))
    if bootstrap:
        rng=np.random.default_rng(439721)
        samples=rng.integers(0,8,size=(10000,8,8))
        draws=v[np.arange(8)[None,:,None],samples].mean(axis=(1,2))
        result['bootstrap']=np.quantile(draws,[.025,.975]).tolist()
    return result


def resources(rows):
    result={k:sum(int(r[k]) for r in rows) for k in ('input_tokens','cached_tokens','output_tokens',
            'reasoning_tokens','turns','retries','rate_limits')}
    return dict(n=len(rows),status=dict(collections.Counter(r['status'] for r in rows)),**result,
             total_seconds=sum(float(r['seconds']) for r in rows),
             median_seconds=statistics.median(float(r['seconds']) for r in rows),
             retained=sum(int(r.get('retained_start',0)) for r in rows))


def calculate():
    scouts=get('scouts.csv')
    receive=get('continuations.csv')
    tasks=sorted(get('tasks.csv'),key=lambda x:(x['stratum'],x['task']))
    packets=get('packets.csv')
    assert len(tasks)==64 and len(scouts)==256 and len(receive)==1536
    assert len({r['id'] for r in scouts+receive})==1792
    bytask={r['task']:r for r in tasks}
    assert [int(r['stratum']) for r in tasks]==[i//8 for i in range(64)]
    keys=[r['task'] for r in tasks]
    packets_by_id={(p['task'],int(p['side'])):p for p in packets}
    assert len(packets)==len(packets_by_id)==128
    index={(r['task'],r['model']+'/'+r['effort'],int(r['side']),r['arm']):r for r in receive}
    assert len(index)==1536
    # Rebuild every validation decision from the public additive squared losses.
    totals=json.loads((OUT/'squared_errors.json').read_text())
    for name in keys:
        for metric in ('risk','val','noisy'):
            count=750 if metric=='val' else 10000
            assert math.isclose(math.fsum(totals[name][metric])/count,float(bytask[name][metric]),abs_tol=1e-12)
    pairs=[]
    for name,setting,side in itertools.product(keys,SETTINGS,(0,1)):
        s,r,n = (index[name,setting,side,a] for a in ARMS)
        old=packets_by_id[name,side]['packet']
        added=packets_by_id[name,1-side]['packet']
        assert all(q['note']==old for q in (s,r,n))
        assert s['inbound']=='' and r['inbound']==old!=added and n['inbound']==added
        assert r['prompt_bytes']==n['prompt_bytes']
        item=dict(task=name,stratum=bytask[name]['stratum'],setting=setting,side=side,
               note_supported=packets_by_id[name,side]['supported'],new_supported=packets_by_id[name,1-side]['supported'])
        for row in (s,r,n):
            v=totals[row['id']]
            keep=row['status']!='ok' or float(row['submitted_val'])>=float(bytask[name]['val'])
            assert int(row['retained_start'])==int(keep)
            for metric in ('risk','val','noisy'):
                count=750 if metric=='val' else 10000
                assert len(v[metric])==10 and min(v[metric])>=0
                current=math.fsum(v[metric])/count
                assert math.isclose(current,float(row['submitted_'+metric]),abs_tol=1.e-12)
                final=float(bytask[name][metric]) if keep else current
                assert math.isclose(final,float(row[metric]),abs_tol=1.e-12)
            item[row['arm']+'_job']=row['id']
            item[row['arm']]=float(row['risk'])
        for c,(base,other) in COMPARE.items():
            item[c]=item[base]-item[other]
        pairs.append(item)

    def table(metric='risk',settings=SETTINGS,sides=(0,1)):
        return {arm:np.array([avg(float(index[t,m,b,arm][metric])
                for m in settings for b in sides) for t in keys]).reshape(8,8) for arm in ARMS}

    def summary(arrays,boot=False):
        arms={k:float(x.mean()) for k,x in arrays.items()}
        contrasts={}
        for c,(base,other) in COMPARE.items():
            result=paired(arrays[base]-arrays[other],boot)
            result['pct']=100*result['gain']/arms[base]
            contrasts[c]=result
        return dict(arms=arms,comparisons=contrasts)

    means=table()
    primary=summary(means,True)
    p=holm({c:v['p'] for c,v in primary['comparisons'].items()})
    for c in p:
        primary['comparisons'][c]['p_holm']=p[c]
    cells={m:summary(table(settings=[m])) for m in SETTINGS}
    for m,v in cells.items():
        v['usage']=resources([x for x in receive if x['model']+'/'+x['effort']==m])
    tasklist=[]
    for j,r in enumerate(tasks):
        risks={a:float(v.flat[j]) for a,v in means.items()}
        tasklist.append(dict(task=r['task'],stratum=r['stratum'],support=int(r['correct_reports']),**risks,
               **{k:risks[b]-risks[a] for k,(b,a) in COMPARE.items()}))

    def subset(items):
        if not items:
            return None
        return dict(tasks=len(items),**{c:avg(x[c] for x in items) for c in COMPARE})
    groups={k:subset([r for r in tasklist if int(r['stratum'])==k]) for k in range(8)}
    validity={k:subset([r for r in tasklist if int(r['support'])==k]) for k in (0,1,2)}
    effects={}
    for c,(b,a) in COMPARE.items():
        z={}
        for m in SETTINGS:
            v=table(settings=[m])
            z[m]=v[b]-v[a]
        dl=z[L+'/high']-z[L+'/low']
        da=z[A+'/high']-z[A+'/low']
        effects[c]=dict(luna_effort=paired(dl),astra_effort=paired(da),
                        interaction=paired(da-dl),astra_minus_luna=paired(
                        (z[A+'/high']+z[A+'/low']-z[L+'/high']-z[L+'/low'])/2))
    # Mechanical diagnostic ignores the prompt. A ridge model adds exactly
    # each proposed column, so the same two packets are used in either order.
    support=collections.Counter(p['matching_mechanism'] for p in packets)
    ridge=[]
    for p in packets:
        start=float(bytask[p['task']]['risk'])
        ridge.append(start-float(p['term_risk']) if int(p['term_retained']) else 0.)
    arm_usage={a:resources([r for r in receive if r['arm']==a]) for a in ARMS}
    timing=dict(start=min(r['started'] for r in scouts+receive),finish=max(r['finish'] for r in scouts+receive))
    totals=dict(primary=primary,settings=cells,interactions=effects,
          raw=summary(table('submitted_risk')),noisy=summary(table('noisy')),
          by_side=[summary(table(sides=[side])) for side in (0,1)],
          task_strata=groups,by_support=validity,feature_mechanisms=dict(support),
          supported=sum(int(p['supported']) for p in packets),
          start_risk=avg(float(t['risk']) for t in tasks),ridge_single_addition=avg(ridge),
          messages_help_mechanically=sum(x>EPS for x in ridge),
          usage=dict(all=resources(scouts+receive),scout=resources(scouts),
                     receive=resources(receive),arms=arm_usage,**timing))
    return {'metrics.json':json.dumps(totals,sort_keys=True,allow_nan=False,indent=2)+'\n',
            'matched.csv':txt(pairs),'task_effects.csv':txt(tasklist)}


if __name__=='__main__':
    assert __debug__
    out=calculate()
    if sys.argv[1:]==['export']:
        for k in out:
            assert not (OUT/k).exists()
        for k,v in out.items():
            with (OUT/k).open('x',newline='') as f:
                f.write(v)
    elif sys.argv[1:] in ([],['verify']):
        for k,v in out.items():
            assert (OUT/k).read_bytes()==v.encode(),k
    else:
        raise SystemExit('export | verify')
    print('Verified 512 matched three-way comparisons, 64 task means, intervals and multiplicity adjustment.')
