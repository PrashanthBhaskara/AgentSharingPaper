"""Reconstruct prespecified policy values and class-pair inference from public outcomes."""
from collections import Counter
import math
import statistics
import sys

import numpy as np
from scipy.stats import t as student

from .design import REG, OUT, SPLITS, SETTINGS, SEED, MASKS, read, put
from .router import FIT, POLICIES, ACTIONS
from .score import load, csv_text

RESULTS=OUT/'analysis'
PRIMARY=('always','frozen')
avg=statistics.fmean


def paired(x,bootstrap=True):
    """Rows are fixed corpora. Columns are unordered class-pair means within a corpus."""
    a=np.asarray(x,dtype=float)
    nsource,n=a.shape
    assert nsource in (1,2) and n>1 and np.isfinite(a).all()
    est=float(a.mean())
    parts=a.var(axis=1,ddof=1)/(n*nsource**2)
    se=math.sqrt(parts.sum())
    if se>0:
        df=float(parts.sum()**2/(parts@parts/(n-1)))
        low=est-float(student.ppf(.95,df))*se
        half=float(student.ppf(.975,df))*se
        one=float(student.sf(est/se,df))
        two=float(2*student.sf(abs(est/se),df))
    else:
        # No estimated variance. Avoid claiming superiority without a testable denominator.
        df,low,half,one,two=None,est,0.,1.,1.
    loo=est+(a.mean(axis=1,keepdims=True)-a)/(nsource*(n-1))
    out=dict(gain=est,se=se,df=df,lower95=low,lo=est-half,hi=est+half,
             one_sided_p=one,two_sided_p=two,loo_min=float(loo.min()),loo_max=float(loo.max()),
             pairs=a.size,wins=int((a>1.e-12).sum()),losses=int((a< -1.e-12).sum()),
             ties=int((abs(a)<=1.e-12).sum()))
    if bootstrap:
        rng=np.random.default_rng(SEED+29)
        draws=rng.integers(0,n,size=(10000,nsource,n))
        means=a[np.arange(nsource)[None,:,None],draws].mean(axis=(1,2))
        out['bootstrap']=np.quantile(means,[.025,.975]).tolist()
    return out


def sequence(estimates):
    running=0.
    for key in PRIMARY:
        item=estimates[key]
        running=max(running,item['one_sided_p'])
        item.update(sequence_p=running,superior=bool(running<.05 and item['gain']>0))


def assemble(split):
    registry={r['task']:r for r in read(REG) if r['split']==split}
    decisions=load(FIT/('decisions.csv' if split=='test' else 'oof.csv'))
    observed=load(OUT/split/'receivers.csv')
    jobs={(j['task'],j['mask']):j for j in observed}
    assert len(jobs)==len(observed)==4*len(registry)
    assert len(decisions)==len(registry) and {r['task'] for r in decisions}==set(registry)
    rows=[]
    for d in decisions:
        r=registry[d['task']]
        row={k:r[k] for k in ('task','cluster','corpus','model','effort','shifts')}
        for mask in MASKS:
            job=jobs[r['task'],mask]
            assert r['model']==job['model'] and r['effort']==job['effort']
            row['loss_'+mask]=float(job['brier'])
            row['accuracy_'+mask]=float(job['accuracy'])
        row['valid']=int(all(jobs[r['task'],m]['status']=='ok' for m in MASKS))
        for key in POLICIES:
            m=d[key]
            assert m in MASKS
            row[key]=m
            row[key+'_loss']=row['loss_'+m]
            row[key+'_accuracy']=row['accuracy_'+m]
            row[key+'_sends']=m.count('1')
        rows.append(row)
    return sorted(rows,key=lambda r:(r['corpus'],r['cluster'],r['task'])),decisions


def matrix(rows,fn):
    out=[]
    for name in sorted({r['corpus'] for r in rows}):
        clusters=sorted({r['cluster'] for r in rows if r['corpus']==name})
        out.append([avg(fn(r) for r in rows if r['cluster']==c) for c in clusters])
    return np.array(out)


def policies(rows):
    out={}
    for k in POLICIES:
        masks=Counter(r[k] for r in rows)
        out[k]=dict(brier=avg(r[k+'_loss'] for r in rows),accuracy=avg(r[k+'_accuracy'] for r in rows),
                    sent=sum(r[k+'_sends'] for r in rows),actions={m:masks[m] for m in MASKS})
    return out


def versus(rows,reference='uncertain',bootstrap=True):
    out={}
    for k in POLICIES:
        if k==reference:
            continue
        d=lambda r:r[k+'_loss']-r[reference+'_loss']
        item=paired(matrix(rows,d),bootstrap)
        item.update(disagree=sum(r[k]!=r[reference] for r in rows),
                    accuracy_gain=avg(r[reference+'_accuracy']-r[k+'_accuracy'] for r in rows),
                    task_wins=sum(d(r)>1.e-12 for r in rows),task_losses=sum(d(r)< -1.e-12 for r in rows),
                    relative_pct=100*item['gain']/avg(r[k+'_loss'] for r in rows))
        out[k]=item
    return out


def diagnostics(rows,decisions):
    by={d['task']:d for d in decisions}
    gains=[]
    taken=[]
    for r in rows:
        d=by[r['task']]
        for mask in ACTIONS:
            y=r['always_loss']-r['loss_'+mask]
            item=dict(task=r['task'],mask=mask,gain=y,mu=float(d['gain_'+mask]),
                      sigma=float(d['sd_'+mask]),score=float(d['adjusted_'+mask]))
            gains.append(item)
            if r['uncertain']==mask:
                taken.append(item)
    def summarize(items):
        if not items:
            return dict(n=0)
        return dict(n=len(items),predicted=avg(x['mu'] for x in items),realized=avg(x['gain'] for x in items),
                mean_sigma=avg(x['sigma'] for x in items),
                rmse=math.sqrt(avg((x['mu']-x['gain'])**2 for x in items)),
                zero_rmse=math.sqrt(avg(x['gain']**2 for x in items)))
    return dict(all=summarize(gains),selected=summarize(taken),
                below_margin=summarize([x for x in gains if x['mu']>0 and x['score']<=0]),
                changed_by_penalty=sum(r['uncertain']!=r['mean_only'] for r in rows)),csv_text(gains)


def resources(items):
    return dict(n=len(items),status=dict(Counter(i['status'] for i in items)),
                **{k:sum(int(i[k]) for i in items) for k in ('turns','reconnects','rate_limits',
                    'input_tokens','cached_tokens','output_tokens','reasoning_tokens')},
                median_seconds=statistics.median(float(i['seconds']) for i in items),
                worker_seconds=sum(float(i['seconds']) for i in items))


def summarize(split):
    rows,forecasts=assemble(split)
    assert set(Counter(r['cluster'] for r in rows).values())=={4}
    assert len(rows)==(120 if split=='calibration' else 168)
    diff=versus(rows)
    if split=='test':
        sequence(diff)
    diag,gains=diagnostics(rows,forecasts)
    groups={}
    for key in ('corpus','shifts','setting'):
        def group(r):
            return r['model']+'/'+r['effort'] if key=='setting' else r[key]
        for label in sorted({group(r) for r in rows}):
            subset=[r for r in rows if group(r)==label]
            one=versus(subset,bootstrap=False)
            groups[label]=dict(n=len(subset),policies=policies(subset),
                               comparisons={k:one[k] for k in (*PRIMARY,'mean_only')})
    jobs=load(OUT/split/'receivers.csv')
    record=dict(tasks=len(rows),pairs=len(rows)//4,policies=policies(rows),compared_with=diff,
                diagnostics=diag,subgroups=groups,valid_groups=sum(r['valid'] for r in rows),
                receiver=resources(jobs),scout=resources(load(OUT/split/'scouts.csv')),
                settings={m+'/'+e:resources([j for j in jobs if (j['model'],j['effort'])==(m,e)])
                          for m,e in SETTINGS})
    return record,csv_text(rows),gains


def close(ref,x):
    if isinstance(ref,dict):
        assert set(ref)==set(x)
        for k in ref:
            close(ref[k],x[k])
    elif isinstance(ref,list):
        for a,b in zip(ref,x,strict=True):
            close(a,b)
    elif isinstance(ref,float):
        assert math.isclose(ref,x,rel_tol=1.e-8,abs_tol=1.e-11),(ref,x)
    else:
        assert ref==x,(ref,x)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    write=sys.argv[1]=='export'
    if write:
        RESULTS.mkdir()
    for split in SPLITS:
        results=summarize(split)
        for name,data in zip(('summary.json','tasks.csv','gains.csv'),results,strict=True):
            dest=RESULTS/(split+'_'+name)
            if write:
                put(dest,data)
            elif isinstance(data,str):
                assert dest.read_text()==data
            else:
                close(read(dest),data)
        print(split,{k:round(v['brier'],6) for k,v in results[0]['policies'].items()})
