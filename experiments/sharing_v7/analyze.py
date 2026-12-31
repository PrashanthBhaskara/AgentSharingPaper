"""Reconstruct prespecified policy values and class-pair inference from public outcomes."""
from collections import Counter
import math
import statistics
import sys

import numpy as np
from scipy.stats import t as student

from .bank import REG, OUT, SPLITS, SETTINGS, SEED, BRANCHES, TEST_BRANCHES, SEND, read, put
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
    observed=load(OUT/split/'receivers.csv')+load(OUT/split/'local.csv')
    jobs={(j['task'],j['mask']):j for j in observed}
    arms=('000',)+(TEST_BRANCHES if split=='test' else BRANCHES)
    assert len(jobs)==len(observed)==len(arms)*len(registry)
    assert len(decisions)==len(registry) and {r['task'] for r in decisions}==set(registry)
    rows=[]
    for d in decisions:
        r=registry[d['task']]
        row={k:r[k] for k in ('task','cluster','corpus','model','effort','shifts','budget')}
        row['shift_count']=r['shifts'].count('1')
        for mask in arms:
            job=jobs[r['task'],mask]
            if mask!='000':
                assert r['model']==job['model'] and r['effort']==job['effort']
            row['loss_'+mask]=float(job['brier'])
            row['accuracy_'+mask]=float(job['accuracy'])
            row['bytes_'+mask]=int(job['peer_bytes'])
            row['deploy_'+mask]=job['deploy']
        row['valid']=int(all(jobs[r['task'],m]['status']=='ok' for m in arms[1:]))
        for key in POLICIES:
            m=d[key]
            assert m in ACTIONS
            row[key]=m
            row[key+'_loss']=row['loss_'+m]
            row[key+'_accuracy']=row['accuracy_'+m]
            row[key+'_sends']=m.count('1')
            row[key+'_bytes']=row['bytes_'+m]
            row[key+'_deploy']=row['deploy_'+m]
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
                    sent=sum(r[k+'_sends'] for r in rows),actions={m:masks[m] for m in ACTIONS},
                    sends_any=sum(r[k]!='000' for r in rows),peer_bytes=sum(r[k+'_bytes'] for r in rows),
                    switches=sum(r[k+'_deploy']!='A' for r in rows))
    return out


def versus(rows,reference='two_stage',bootstrap=True):
    out={}
    for k in POLICIES:
        if k==reference:
            continue
        d=lambda r:r[k+'_loss']-r[reference+'_loss']
        item=paired(matrix(rows,d),bootstrap)
        item.update(disagree=sum(r[k]!=r[reference] for r in rows),
                    changed=sum(r[k+'_deploy']!=r[reference+'_deploy'] for r in rows),
                    accuracy_gain=avg(r[reference+'_accuracy']-r[k+'_accuracy'] for r in rows),
                    task_wins=sum(d(r)>1.e-12 for r in rows),task_losses=sum(d(r)< -1.e-12 for r in rows),
                    relative_pct=100*item['gain']/avg(r[k+'_loss'] for r in rows))
        out[k]=item
    return out


def diagnostics(rows,decisions):
    by={d['task']:d for d in decisions}
    gains=[]
    for r in rows:
        d=by[r['task']]
        for m in SEND:
            y=r['loss_000']-r['loss_'+m]
            letter=r['deploy_'+m]
            switch=int(letter!='A')
            picked=float(d['g_'+letter+'_'+m]) if switch else None
            mu=float(d['expected_'+m])
            phat=float(d['switch_'+m])
            item=dict(task=r['task'],mask=m,deploy=letter,switch=switch,probability=phat,
                      chosen=bool(r['two_stage']==m),gain=y,expected=mu,conditional=picked,
                      direct=float(d['direct_'+m]),paired_sd=float(d['paired_sd_'+m]))
            gains.append(item)
    def summarize(items):
        if not items:
            return dict(n=0)
        changed=[x for x in items if x['switch']]
        def rmse(data,key):
            return math.sqrt(avg((x[key]-x['gain'])**2 for x in data)) if data else None
        return dict(n=len(items),switches=len(changed),switch_rate=len(changed)/len(items),
             mean_probability=avg(x['probability'] for x in items),
             switch_brier=avg((x['probability']-x['switch'])**2 for x in items),
             predicted=avg(x['expected'] for x in items),realized=avg(x['gain'] for x in items),
             rmse=rmse(items,'expected'),direct_rmse=rmse(items,'direct'),
             zero_rmse=math.sqrt(avg(x['gain']**2 for x in items)),conditional_rmse=rmse(changed,'conditional'),
             conditional_predicted=avg(x['conditional'] for x in changed) if changed else None,
             conditional_realized=avg(x['gain'] for x in changed) if changed else None)
    bins=[summarize([x for x in gains if min(4,int(x['probability']*5))==b]) for b in range(5)]
    return dict(all=summarize(gains),selected_nonempty=summarize([x for x in gains if x['chosen']]),
                probability_quintile_width=bins,by_count={str(i):summarize([x for x in gains if
                x['mask'].count('1')==i]) for i in (1,2,3)}),csv_text(gains)


def sensitivity(rows,split):
    out={}
    arms=['wide']+(['repeat'] if split=='test' else [])
    for arm in arms:
        def gain(r):
            return r['always_loss']-r['loss_'+arm]
        out[arm]=dict(avg_brier=avg(r['loss_'+arm] for r in rows),
               changed=sum(r['deploy_'+arm]!=r['always_deploy'] for r in rows),
               accuracy=avg(r['accuracy_'+arm] for r in rows),
               peer_bytes=sum(r['bytes_'+arm] for r in rows),
               absolute_change=avg(abs(gain(r)) for r in rows),
               versus_all=paired(matrix(rows,gain)))
    if split=='test':
        # Swap the all-sharing outcome for BOTH policies wherever they choose 111.
        out['swap_all']=paired(matrix(rows,lambda r:0. if r['two_stage']=='111' else
                               r['loss_repeat']-r['two_stage_loss']))
        out['average_all']=paired(matrix(rows,lambda r:0. if r['two_stage']=='111' else
                       .5*(r['loss_repeat']+r['loss_111'])-r['two_stage_loss']))
    return out


def resources(items):
    return dict(n=len(items),status=dict(Counter(i['status'] for i in items)),
                **{k:sum(int(i[k]) for i in items) for k in ('turns','reconnects','rate_limits',
                    'input_tokens','cached_tokens','output_tokens','reasoning_tokens')},
                median_seconds=statistics.median(float(i['seconds']) for i in items),
                worker_seconds=sum(float(i['seconds']) for i in items))


def summarize(split):
    rows,forecasts=assemble(split)
    assert set(Counter(r['cluster'] for r in rows).values())=={2}
    assert len(rows)==(96 if split=='calibration' else 168)
    diff=versus(rows)
    if split=='test':
        sequence(diff)
    diag,gains=diagnostics(rows,forecasts)
    groups={}
    for key in ('corpus','shift_count','setting','model','effort','budget'):
        def group(r):
            return r['model']+'/'+r['effort'] if key=='setting' else r[key]
        for label in sorted({group(r) for r in rows}):
            subset=[r for r in rows if group(r)==label]
            groups[key+'='+str(label)]=dict(n=len(subset),policies=policies(subset),
                   full_detail=avg(r['loss_wide'] for r in subset),
                   delta={k:avg(r[k+'_loss']-r['two_stage_loss'] for r in subset) for k in PRIMARY})
    jobs=load(OUT/split/'receivers.csv')
    record=dict(tasks=len(rows),pairs=len(rows)//2,policies=policies(rows),compared_with=diff,
                diagnostics=diag,subgroups=groups,valid_groups=sum(r['valid'] for r in rows),
                sensitivity=sensitivity(rows,split),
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
