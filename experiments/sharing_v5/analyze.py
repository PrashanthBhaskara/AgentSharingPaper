"""Evaluate frozen policies on paired branches. No fitting or live model calls."""
import collections
import math
import sys

import numpy as np
from scipy.stats import t as student

from experiments.sharing_v4.analyze import holm, resources, signs, avg
from .design import ARMS, OUT, SETTINGS, SPLITS, REG, SEED, read, put
from .fit import FIT, load
from .router import POLICIES
from .score import csv_text

ANALYSIS=OUT/'analysis'
COSTS=(0.,.005,.01,.02)


def paired(x,bootstrap=False):
    """An entry is one within-task contrast. Preserve stratum weights on omission."""
    v=np.asarray(x,dtype=float)
    assert v.ndim==2 and v.shape[0]==8 and v.shape[1]>1 and np.isfinite(v).all()
    n=v.shape[1]
    g=float(v.mean())
    parts=v.var(axis=1,ddof=1)/(n*64)
    se=math.sqrt(parts.sum())
    if se>0:
        df=float(parts.sum()**2/(parts@parts/(n-1)))
        radius=float(student.ppf(.975,df)*se)
        p=float(2*student.sf(abs(g/se),df))
    else:
        df,radius,p=None,0.,1. if abs(g)<1e-12 else 0.
    loo=g+(v.mean(axis=1,keepdims=True)-v)/(8*(n-1))
    result=dict(gain=g,se=se,df=df,lo=g-radius,hi=g+radius,p=p,
                loo_min=float(loo.min()),loo_max=float(loo.max()),
                median=float(np.median(v)),**signs(v.ravel()))
    if bootstrap:
        rng=np.random.default_rng(SEED)
        picks=rng.integers(0,n,size=(10000,8,n))
        draws=v[np.arange(8)[None,:,None],picks].mean(axis=(1,2))
        result['bootstrap']=np.quantile(draws,[.025,.975]).tolist()
    return result


def paired_rows(split):
    assignments={r['task']:r for r in read(REG) if r['split']==split}
    keys=sorted(assignments,key=lambda t:(assignments[t]['stratum'],t))
    assert [assignments[t]['stratum'] for t in keys]==[i//12 for i in range(96)]
    raw=load(OUT/split/'continuations.csv')
    receive={(d['task'],d['arm']):d for d in raw}
    sealed=load(FIT/('decisions.csv' if split=='test' else 'oof.csv'))
    decisions={(d['task'],d['arm']):d for d in sealed}
    assert len(receive)==len(raw)==480 and len(sealed)==len(decisions)==384
    records=[]
    for task in keys:
        r=assignments[task]
        s=receive[task,'silent']
        valid=all(receive[task,a]['status']=='ok' for a in ARMS)
        for a in ARMS[1:]:
            t=receive[task,a]
            v=decisions[task,a]
            assert s['model']==t['model']==r['model'] and s['effort']==t['effort']==r['effort']
            assert all(v[k] in ('0','1') for k in POLICIES)
            actions={k:int(v[k]) for k in POLICIES}
            assert actions['ridge']==(float(v['prediction'])>0)
            records.append(dict(task=task,stratum=r['stratum'],model=r['model'],effort=r['effort'],
                arm=a,valid_task=int(valid),silent=float(s['risk']),offered=float(t['risk']),
                gain=float(s['risk'])-float(t['risk']),noisy_gain=float(s['noisy'])-float(t['noisy']),
                prediction=float(v['prediction']),constant=float(v['constant']),
                support_z=float(v['support_z']),**actions))
    return records


def policy_summary(rows,cost=0.):
    out={}
    for k in POLICIES:
        send=[r for r in rows if (r['prediction']>cost if k=='ridge' else r[k])]
        gain=math.fsum(r['gain'] for r in send)/len(rows)
        base=avg(r['silent'] for r in rows)
        fraction=len(send)/len(rows)
        out[k]=dict(sends=len(send),rate=fraction,risk=base-gain,gain=gain,
              net=gain-cost*fraction,**signs([r['gain'] for r in send]))
    return out


def prediction_summary(rows):
    def compare(k):
        errors=np.array([(r[k] if k else 0.)-r['gain'] for r in rows])
        return dict(rmse=float(np.sqrt(np.mean(errors**2))),bias=float(errors.mean()),
                    mae=float(np.abs(errors).mean()))
    bins=[]
    for lo,hi in [(None,0.),(0.,.02),(.02,.05),(.05,.1),(.1,None)]:
        members=[r for r in rows if (lo is None or r['prediction']>lo)
                                  and (hi is None or r['prediction']<=hi)]
        if not members:
            continue
        bins.append(dict(lower_exclusive=lo,upper_inclusive=hi,n=len(members),
                         tasks=len({r['task'] for r in members}),
                         predicted=avg(r['prediction'] for r in members),
                         observed=avg(r['gain'] for r in members)))
    return dict(ridge=compare('prediction'),constant=compare('constant'),zero=compare(None),bins=bins,
                mean_prediction=avg(r['prediction'] for r in rows),observed=avg(r['gain'] for r in rows))


def task_scores(rows):
    out=[]
    for start in range(0,len(rows),4):
        group=rows[start:start+4]
        first=group[0]
        assert len({r['task'] for r in group})==1 and tuple(r['arm'] for r in group)==ARMS[1:]
        def pick(key,choices):
            # Fixed ties follow the predeclared menu order.
            winner=max(choices,key=lambda r:r[key])
            return winner if winner[key]>0 else {'arm':'silent','gain':0.}
        top=pick('prediction',group)
        rank=pick('support_z',[r for r in group if r['content']])
        value={k:avg(r['gain']*r[k] for r in group) for k in POLICIES}
        out.append(dict(**{k:first[k] for k in ['task','stratum','model','effort','valid_task','silent']},
                        **value,chosen=top['arm'],chosen_gain=top['gain'],
                        rank=rank['arm'],rank_gain=rank['gain']))
    return out


def matrix(values):
    return np.asarray(list(values)).reshape(8,-1)


def comparison(tasks,boot=False):
    values={k:paired(matrix(r['ridge']-r[k] for r in tasks),boot) for k in POLICIES[:-1]}
    adjusted=holm({k:v['p'] for k,v in values.items()})
    for k,v in values.items():
        v['holm']=adjusted[k]
        v['relative_pct']=100*v['gain']/avg(r['silent']-r[k] for r in tasks)
        v['different_tasks']=sum(abs(r['ridge']-r[k])>1.e-10 for r in tasks)
    return values


def complete_case(tasks):
    # Dropping invalid programs changes the population. Keep original equal stratum weights.
    groups=[[r for r in tasks if r['stratum']==s and r['valid_task']] for s in range(8)]
    assert all(groups)
    return dict(n=sum(map(len,groups)),vs={k:avg(avg(r['ridge']-r[k] for r in g) for g in groups)
                    for k in POLICIES[:-1]})


def diagnostic_reader(split,tasks):
    readers=load(OUT/split/'reader.csv')
    refs={(r['task'],r['selection']):r for r in readers}
    assert len(refs)==len(readers)==192
    def risk(t,label):
        return float(refs[t,label]['risk'])
    ids=[r['task'] for r in tasks]
    return dict(known=avg(float(refs[t,'peer']['control']) for t in ids),
                peer=avg(risk(t,'peer') for t in ids),rank=avg(risk(t,'rank') for t in ids),
                matching=sum(refs[t,'peer']['term']==refs[t,'rank']['term'] for t in ids),
                peer_over_rank=paired(matrix(risk(t,'rank')-risk(t,'peer') for t in ids)))


def summarize(split):
    rows=paired_rows(split)
    tasks=task_scores(rows)
    assert len(tasks)==96 and len(rows)==384
    all_r=load(OUT/split/'continuations.csv')
    out=dict(estimand='Equal task weight, then equal weight per single offered message',
        policies=policy_summary(rows),versus=comparison(tasks,True),prediction=prediction_summary(rows),
        complete=complete_case(tasks),reader=diagnostic_reader(split,tasks),
        noisy={k:paired(matrix(r['noisy_gain']*(r['ridge']-r[k]) for r in rows)
                        .reshape(8,12,4).mean(2)) for k in POLICIES[:-1]},
        ranking=dict(chosen=paired(matrix(t['chosen_gain'] for t in tasks)),
                     rank=paired(matrix(t['rank_gain'] for t in tasks)),
                     vs_rank=paired(matrix(t['chosen_gain']-t['rank_gain'] for t in tasks)),
                     selections=dict(collections.Counter(t['chosen'] for t in tasks)),
                     same_action=sum(t['chosen']==t['rank'] for t in tasks)),
        costs={str(c):policy_summary(rows,c) for c in COSTS},
        arms={},settings={},resources=dict(receivers=resources(all_r),
                                           scouts=resources(load(OUT/split/'scouts.csv'))))
    for k,v in out['versus'].items():
        v['discordant_sends']=sum(r['ridge']!=r[k] for r in rows)
        v['disagree_tasks']=len({r['task'] for r in rows if r['ridge']!=r[k]})
    for a in ARMS[1:]:
        sub=[r for r in rows if r['arm']==a]
        out['arms'][a]=dict(offer=paired(matrix(r['gain'] for r in sub)),
                            policies=policy_summary(sub),predicted=avg(r['prediction'] for r in sub))
    for m,e in SETTINGS:
        sub=[r for r in rows if (r['model'],r['effort'])==(m,e)]
        assert len(sub)==96
        out['settings'][m+'/'+e]=dict(policies=policy_summary(sub),versus=comparison(task_scores(sub)),
              resources=resources([r for r in all_r if (r['model'],r['effort'])==(m,e)]))
    return out,csv_text(rows),csv_text(tasks)


def close(a,b):
    if isinstance(a,dict):
        assert set(a)==set(b)
        for k in a:
            close(a[k],b[k])
    elif isinstance(a,list):
        for x,y in zip(a,b,strict=True):
            close(x,y)
    elif isinstance(a,float):
        assert math.isclose(a,b,abs_tol=1e-11,rel_tol=1e-9),(a,b)
    else:
        assert a==b,(a,b)


def main():
    assert __debug__
    if sys.argv[1:] not in (['export'],['verify']):
        raise SystemExit('export | verify')
    export=sys.argv[1]=='export'
    if export:
        ANALYSIS.mkdir()
    for split in SPLITS:
        metrics,rows,tasks=summarize(split)
        for filename,value in [('summary.json',metrics),('offers.csv',rows),('tasks.csv',tasks)]:
            path=ANALYSIS/(split+'_'+filename)
            if export:
                put(path,value)
            elif isinstance(value,str):
                assert path.read_text()==value
            else:
                close(read(path),value)
        print(split,'reconstructed',len(POLICIES),'policies on 96 tasks with 384 opportunities')
        print({k:round(v['risk'],6) for k,v in metrics['policies'].items()})


if __name__=='__main__':
    main()
