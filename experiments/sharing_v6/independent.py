"""Replay public receipts and independently check scoring, fitting and inference."""
from datetime import datetime
import math
import statistics

import numpy as np
from scipy.stats import t
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from .design import (OUT, REG, BANK, SPLITS, MASKS, SEED, digest, sha, schedule, read,
                     assemble, render)
from .score import load
from .router import FIT, ACTIONS, features, POLICIES
from .fit import case_from
from .analyze import RESULTS


def same(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1.e-8,abs_tol=2.e-11),(a,b)


def receipts():
    seal=read(FIT/'seal.json')
    when=datetime.fromisoformat
    cutoff=when(seal['utc'])
    records={}
    choices={}
    raw=read(BANK)
    bank={d['task']:d for d in raw}
    schedules={s:schedule(s) for s in ('scout','receive')}
    assert len({j['id'] for jobs in schedules.values() for j in jobs})==2304
    spans=[]
    for split in SPLITS:
        lock=read(OUT/split/'lock.json')
        assert lock['menus']==seal['messages']
        assert lock['freeze']['schedules']=={s:digest(v) for s,v in schedules.items()}
        spans.extend(g for g in lock['gates'] if split=='calibration' or g['stage']=='receive')
        for r in load(OUT/split/'scouts.csv')+load(OUT/split/'receivers.csv'):
            assert r['id'] not in records
            records[r['id']]=r
            if 'slot' in r:
                choices[r['task'],int(r['slot'])]=r['choice'] or None
            if split=='test' and 'mask' in r:
                assert when(r['started'])>cutoff
            else:
                assert when(r['finish'])<cutoff
    menus=assemble(raw,choices)
    assert menus==read(OUT/'menus.json') and digest(menus)==seal['messages']
    assert len(spans)==48 and all(s['hi']-s['lo']==48 and 0<=s['weekly_percent']<40 and
            -8<=when(s['launch']).timestamp()-s['checked_at']<150 for s in spans)
    for stage,group in schedules.items():
        assert sorted(k for s in spans if s['stage']==stage for k in range(s['lo'],s['hi']))==list(range(1152))
        prompts=[]
        for j in group:
            r=records[j['id']]
            assert int(r['position'])==j['position']
            assert (r['task'],r['model'],r['effort'])==(j['task'],j['model'],j['effort'])
            if stage=='scout':
                item=bank[j['task']]
                assert j['slot']==int(r['slot'])
                if r['status']=='ok':
                    assert r['choice'] in list('ABC')[:len(item['panels'][j['slot']])]
            else:
                item=menus[j['task']]['offers']
                assert j['mask']==r['mask']
            prompt=render(j,item)
            assert sha(prompt.encode())==r['prompt_sha256']
            prompts.append(digest(prompt))
        assert len(set(prompts))==1152
        if stage=='receive':
            for split in SPLITS:
                assert read(OUT/split/'lock.json')['prompts']==digest(prompts)
    print('Verified ordering, 48 ranges, 2,304 distinct assignments and all reconstructed prompt hashes.')


def losses(split):
    rows=[r for r in read(REG) if r['split']==split]
    answers=read(OUT/split/'answers.json')
    menus=read(OUT/'menus.json')
    for r in rows:
        assert digest(answers[r['task']])==r['key']
    out={}
    for j in load(OUT/split/'receivers.csv'):
        task,mask=j['task'],j['mask']
        w=np.array([int(j[k]) for k in 'ABCDU'])
        assert 0<=min(w)<=max(w)<=10 and sum(w)>0
        if j['status']!='ok':
            assert list(w)==[0,0,0,0,1]
        for i in range(2):
            assert mask[i]=='1' or w[2+i]==0
        key=answers[task]
        votes=[group[k] for group,k in zip(key['prob'],menus[task]['selected'],strict=True)]
        votes.append([.5]*20)
        pred=np.average(np.asarray(votes),axis=0,weights=w)
        target=np.array(key['y'])
        score=float(np.mean((pred-target)**2))
        same(score,j['brier'])
        # Exact ties should count as positive, allowing for last-bit floating summation.
        borderline=abs(pred-.5)<1.e-12
        if any(borderline):
            pred[borderline]=[math.fsum(float(votes[k][i])*int(w[k]) for k in range(5))/int(sum(w))
                              for i in np.flatnonzero(borderline)]
        same(np.mean((pred>=.5)==target),j['accuracy'])
        out[task,mask]=score
    assert len(out)==4*len(rows)
    return out


def forecasts(cal):
    """Independent SVD regression and explicit bootstrap predictions, without covariance shortcut."""
    menus=read(OUT/'menus.json')
    rows=read(REG)
    coeff=read(FIT/'model.json')
    def design(seq):
        return np.array([list(features(case_from(r,menus[r['task']]['offers']),m).values())
                         for r in seq for m in ACTIONS])
    train=[r for r in rows if r['split']=='calibration']
    valid=[r for r in rows if r['split']=='test']
    x=design(train)
    target=design(valid)
    y=np.array([cal[r['task'],'11']-cal[r['task'],m] for r in train for m in ACTIONS])
    def pred(indices):
        scaler=StandardScaler()
        z=scaler.fit_transform(x[indices])
        learner=Ridge(alpha=10.,solver='svd').fit(z,y[indices])
        return learner.predict(scaler.transform(target)),learner
    point,reg=pred(np.arange(len(y)))
    np.testing.assert_allclose(reg.coef_,coeff['coef'],atol=1.e-10)
    gen=np.random.default_rng(SEED)
    blocks=[]
    for name in ['beans','sat']:
        order=sorted({r['cluster'] for r in train if r['corpus']==name})
        where=np.array([[i for i,r in enumerate(train) if r['cluster']==k] for k in order])
        draw=where[gen.integers(0,15,size=(512,15))]
        blocks.append(draw.reshape(512,-1))
    samples=np.hstack(blocks)
    spread=np.std([pred((index[:,None]*3+np.arange(3)).ravel())[0] for index in samples],axis=0,ddof=1)
    masks=['11',*ACTIONS]
    for i,(row,r) in enumerate(zip(load(FIT/'decisions.csv'),valid,strict=True)):
        assert row['task']==r['task']
        for j,k in enumerate(ACTIONS):
            same(row['gain_'+k],point[i*3+j])
            same(row['sd_'+k],spread[i*3+j])
        for name,scores in [('uncertain',point-spread),('mean_only',point)]:
            choice=masks[np.argmax([0.,*scores[i*3:i*3+3]])]
            assert row[name]==choice
        known=set()
        eligible=''
        for j,entry in enumerate(menus[r['task']]['offers']):
            rec=entry['record']
            key=digest(rec)
            if j<2:
                known.add(key)
                continue
            a,b=rec['r1'],rec['r2']
            if key not in known and a*b>0 and min(abs(a),abs(b))>=1/math.sqrt(8):
                eligible+='1'
                known.add(key)
            else:
                eligible+='0'
        assert row['frozen']==eligible
    print('Reconstructed 504 point estimates, bootstrap SDs and actions via 513 separate SVD fits.')


def inference(test):
    assign={r['task']:r for r in read(REG)}
    decisions=load(FIT/'decisions.csv')
    ref=read(RESULTS/'test_summary.json')
    policy={}
    for key in POLICIES:
        policy[key]={r['task']:test[r['task'],r[key]] for r in decisions}
        same(statistics.fmean(policy[key].values()),ref['policies'][key]['brier'])
    prior=0.
    for base in ('always','frozen'):
        cmp=ref['compared_with'][base]
        clusters={}
        for name,v in policy[base].items():
            tag=assign[name]['cluster']
            clusters.setdefault(tag,[]).append(v-policy['uncertain'][name])
        assert len(clusters)==42 and all(len(v)==4 for v in clusters.values())
        halves=[[statistics.fmean(v) for k,v in clusters.items() if k.startswith(c+'-')]
                    for c in ('pen','forest')]
        delta=statistics.fmean(statistics.fmean(vals) for vals in halves)
        v,w=(statistics.variance(vals)/21 for vals in halves)
        se=math.sqrt(v+w)/2
        same(cmp['gain'],delta)
        same(cmp['se'],se)
        if se:
            df=20*(v+w)**2/(v*v+w*w)
            same(cmp['df'],df)
            p=float(t.cdf(-delta/se,df))
            same(cmp['lo'],t.interval(.95,df,loc=delta,scale=se)[0])
            same(cmp['lower95'],t.ppf(.05,df,loc=delta,scale=se))
        else:
            p=1.
        prior=max(prior,p)
        same(cmp['one_sided_p'],p)
        same(cmp['sequence_p'],prior)
        assert cmp['superior']==(prior<.05 and delta>0.)
    print('Verified 1,152 receiver losses, 8 test policies, both superiority tests and stopping logic.')


if __name__=='__main__':
    assert __debug__
    receipts()
    calibration,test=map(losses,SPLITS)
    forecasts(calibration)
    inference(test)
