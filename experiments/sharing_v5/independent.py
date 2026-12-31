"""Independent checks using published evidence, additive losses and off-the-shelf estimators."""
import datetime as dt
import math
import statistics

import numpy as np
from scipy.stats import t
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.multitest import multipletests

from .design import (OUT, ARMS, REG, SPLITS, choose, read, schedule, render,
                     make_state, line, packet, digest, sha)
from .fit import load, FIT
from .router import features, POLICIES, FIELDS


def same(a,b):
    assert math.isclose(float(a),float(b),abs_tol=2.e-12,rel_tol=1.e-9),(a,b)


def evidence(text):
    column,form,first,second,n,each=text.split()
    p=dict(feature=column,form=form,find=first[3:],check=second[3:],n=int(n[2:]))
    assert line(p)==text
    return p


def when(stamp):
    return dt.datetime.fromisoformat(stamp)


def protocol():
    """Build all 1,728 assigned prompts and all menus from the public scout records."""
    rows=read(REG)
    assert choose()==rows
    sched={s:schedule(s) for s in ('scout','receive')}
    chosen={r['task']:r for r in rows}
    registry=digest(rows)
    seal=read(FIT/'seal.json')
    frozen=when(seal['utc'])
    results,states,panels={}, {}, {}
    spans=[]
    for split in SPLITS:
        lock=read(OUT/split/'lock.json')
        freeze=lock['freeze']
        assert freeze['schedule']=={s:digest(v) for s,v in sched.items()}
        assert freeze['registry']==registry and seal['messages']==lock['messages']
        assert lock['freeze']==read(OUT/'calibration/lock.json')['freeze']
        jobs=load(OUT/split/'scouts.csv')+load(OUT/split/'continuations.csv')
        assert len(jobs)==864
        menu={(r['task'],r['arm']):r for r in load(OUT/(split+'_menu.csv'))}
        scouts={}
        for r in jobs:
            assert r['id'] not in results and chosen[r['task']]['split']==split
            results[r['id']]=r
            if 'group' in r:
                scouts[r['task'],int(r['group'])]=r
                assert when(r['finish'])<frozen
            else:
                if split=='calibration':
                    assert when(r['finish'])<frozen
                else:
                    assert frozen<when(r['started'])
        for r in rows:
            if r['split']!=split:
                continue
            task,i=r['task'],r['index']
            src=[scouts[task,k] for k in range(4)]
            raw=[[evidence(rec[c]) for c in 'ABCD'] for rec in src]
            assert digest(raw)==freeze['inputs'][str(i)]['panels']
            picks=[rec['choice'] or None for rec in src]
            state=make_state(r,raw,picks)
            states[str(i)],panels[i]=state,raw
            for arm in ARMS[1:]:
                q=menu[task,arm]
                assert q['inbound']==packet(state,arm) and q['note']==line(state['note'])
                assert [q['base_one'],q['base_two']]==list(map(line,state['base']))
        spans.extend(k for k in lock['gates'] if split=='calibration' or k['stage']=='receive')
    assert len(results)==1728 and digest(states)==seal['messages']
    assert len(spans)==36
    assert all(-8<=when(k['launch']).timestamp()-k['checked_at']<150 and
               0<=k['weekly_percent']<40 and k['hi']-k['lo']==48 for k in spans)
    prompts=[]
    for stage,assignments in sched.items():
        gates=[k for k in spans if k['stage']==stage]
        assert sorted(j for k in gates for j in range(k['lo'],k['hi']))==list(range(len(assignments)))
        for j in assignments:
            r=results[j['id']]
            assert r['task']==f"wide_{j['i']:03}" and j['position']==int(r['position'])
            assert (j['model'],j['effort'])==(r['model'],r['effort'])
            if stage=='receive':
                material=states[str(j['i'])]
                assert r['arm']==j['arm'] and r['note']==line(material['note'])
                assert r['inbound']==('' if r['arm']=='silent' else packet(material,r['arm']))
            else:
                material=panels[j['i']]
                assert j['scout']==int(r['group'])
            text=render(j,material)
            assert sha(text.encode())==r['prompt_sha256'] and len(text.encode())==int(r['prompt_bytes'])
            if stage=='receive':
                prompts.append(digest(text))
    assert len(set(prompts))==960
    for split in SPLITS:
        assert digest(prompts)==read(OUT/split/'lock.json')['prompt_manifest']
    print('Checked the split, menus, 1,728 prompt hashes, gates and temporal order.')


def scores(split):
    """Recompute validation selection independently, including the fallback convention."""
    base=OUT/split
    parts=read(base/'squared_errors.json')
    assert len(parts)==864
    def means(key):
        b=parts[key]
        assert set(b)=={'risk','val','noisy'} and all(len(v)==10 for v in b.values())
        assert all(x>=0 and math.isfinite(x) for v in b.values() for x in v)
        return {k:statistics.fmean(v)/(75 if k=='val' else 1000) for k,v in b.items()}
    results={}
    for record in load(base/'tasks.csv'):
        for k,v in means(record['task']).items():
            same(v,record[k])
    for r in load(base/'continuations.csv'):
        a,b=means(r['task']),means(r['id'])
        if r['status']!='ok':
            assert parts[r['id']]==parts[r['task']]
        keep=r['status']!='ok' or a['val']<=b['val']
        assert keep==bool(int(r['retained_start']))
        for k in a:
            same(b[k],r['submitted_'+k])
            same((a if keep else b)[k],r[k])
        results[r['task'],r['arm']]=(a if keep else b)['risk']
    for r in load(base/'reader.csv'):
        a=means(r['task']+'-known')
        b=means(r['task']+'-'+r['selection'])
        same(a['risk'],r['control'])
        same(b['risk'],r['proposed'])
        same((a if a['val']<=b['val'] else b)['risk'],r['risk'])
    assert len(results)==480
    return results


def independent_model(cal):
    train_menu=load(OUT/'calibration_menu.csv')
    test_menu=load(OUT/'test_menu.csv')
    def x(menu):
        return np.array([list(features({k:r[k] for k in FIELDS})[0].values()) for r in menu])
    y=[cal[r['task'],'silent']-cal[r['task'],r['arm']] for r in train_menu]
    scaler=StandardScaler()
    estimator=Ridge(alpha=10.,solver='svd').fit(scaler.fit_transform(x(train_menu)),y)
    predicted=estimator.predict(scaler.transform(x(test_menu)))
    ref=read(FIT/'model.json')
    np.testing.assert_allclose(ref['coef'],estimator.coef_,atol=1.e-11)
    same(ref['intercept'],estimator.intercept_)
    dec=load(FIT/'decisions.csv')
    for r,q,v in zip(test_menu,dec,predicted,strict=True):
        assert (r['task'],r['arm'])==(q['task'],q['arm'])
        same(v,q['prediction'])
        assert int(q['ridge'])==(v>0)
    print('Reproduced fitted coefficients and held-out forecasts using scikit-learn SVD.')


def independent_test(test):
    decisions=load(FIT/'decisions.csv')
    summary=read(OUT/'analysis/test_summary.json')
    assign={r['task']:r['stratum'] for r in read(REG) if r['split']=='test'}
    delivered={}
    for key in POLICIES:
        chosen={name:[] for name in assign}
        for r in decisions:
            arm=r['arm'] if int(r[key]) else 'silent'
            chosen[r['task']].append(test[r['task'],arm])
        assert all(len(v)==4 for v in chosen.values())
        delivered[key]={n:statistics.fmean(v) for n,v in chosen.items()}
        same(statistics.fmean(delivered[key].values()),summary['policies'][key]['risk'])
    p=[]
    for key in POLICIES[:-1]:
        ref=summary['versus'][key]
        d=[[] for _ in range(8)]
        for name,s in assign.items():
            d[s].append(delivered[key][name]-delivered['ridge'][name])
        effect=statistics.fmean(map(statistics.fmean,d))
        var=[statistics.variance(values)/12 for values in d]
        se=math.sqrt(sum(var))/8
        same(effect,ref['gain'])
        same(se,ref['se'])
        if se==0:
            p.append(1. if abs(effect)<1.e-12 else 0.)
        else:
            df=11*sum(var)**2/sum(v*v for v in var)
            same(df,ref['df'])
            p.append(float(2*t.cdf(-abs(effect)/se,df)))
            same(t.interval(.95,df,loc=effect,scale=se)[0],ref['lo'])
        same(p[-1],ref['p'])
    for k,v in zip(POLICIES[:-1],multipletests(p,method='holm')[1],strict=True):
        same(v,summary['versus'][k]['holm'])
    print('Confirmed all losses, seven test policies, six paired intervals and Holm correction.')


if __name__=='__main__':
    assert __debug__
    protocol()
    calibration,heldout=map(scores,SPLITS)
    independent_model(calibration)
    independent_test(heldout)
