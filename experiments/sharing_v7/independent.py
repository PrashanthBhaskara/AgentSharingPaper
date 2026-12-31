"""Public replay with independent Newton, SVD, loss and superiority calculations."""
from collections import Counter
from datetime import datetime
import math
import statistics

import numpy as np
from scipy.stats import t
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .bank import OUT, REG, BANK, SPLITS, SEED, SEND, BRANCHES, TEST_BRANCHES, digest, read
from .design import sha, schedule, assemble, render, hashes
from .score import load
from .router import FIT, ACTIONS, POLICIES, encode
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
    assert len({j['id'] for jobs in schedules.values() for j in jobs})==3336
    spans=[]
    for split in SPLITS:
        lock=read(OUT/split/'lock.json')
        assert lock['freeze']['source']==hashes()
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
    assert len(spans)==70 and all(1<=s['hi']-s['lo']<=48 and 0<=s['weekly_percent']<40 and
            -8<=when(s['launch']).timestamp()-s['checked_at']<150 for s in spans)
    for stage,group in schedules.items():
        assert sorted(k for s in spans if s['stage']==stage for k in range(s['lo'],s['hi']))==list(range(len(group)))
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
            assert len(prompt.encode())==int(r['prompt_bytes'])
            prompts.append(digest(prompt))
        if stage=='scout':
            assert len(set(prompts))==1056
        else:
            assert Counter(Counter(prompts).values())=={1:1944,2:168}
            by={(j['task'],j['mask']):p for j,p in zip(group,prompts,strict=True)}
            assert all(p==by[k,'111'] for (k,m),p in by.items() if m=='repeat')
        if stage=='receive':
            for split in SPLITS:
                assert read(OUT/split/'lock.json')['prompts']==digest(prompts)
    print('Verified ordering, 70 ranges, 3,336 distinct assignments and all reconstructed prompt hashes.')


def losses(split):
    rows=[r for r in read(REG) if r['split']==split]
    answers=read(OUT/split/'answers.json')
    menus=read(OUT/'menus.json')
    for r in rows:
        assert digest(answers[r['task']])==r['key']
    out={}
    for j in load(OUT/split/'receivers.csv')+load(OUT/split/'local.csv'):
        task,mask=j['task'],j['mask']
        menu=menus[task]
        use=j.get('choice') or 'A'
        assert mask in ('wide','repeat') or use=='A' or mask['BCD'.index(use)]=='1'
        idx='ABCD'.index(use)
        assert j['deploy']==('A' if menu['offers']['records'][idx]['kind']=='R' else use)
        if mask in ACTIONS:
            assert int(j['peer_bytes'])<=menu['offers']['budget']
        key=answers[task]
        pred=np.array(key['prob'][idx][menu['selected'][idx]])
        target=np.array(key['y'])
        loss=np.average(np.square(pred-target))
        same(loss,j['brier'])
        same(np.average((pred>=.5)==target),j['accuracy'])
        out[task,mask]=loss
    assert len(out)==(1+len(TEST_BRANCHES if split=='test' else BRANCHES))*len(rows)
    return out


def newton(train,allowed,labels,test,visible):
    """Reconstruct the choice fit by solving the score equation with exact curvature."""
    scale=StandardScaler().fit(train[allowed])
    def augment(x):
        raw=scale.transform(x.reshape(-1,x.shape[-1])).reshape(x.shape)
        return np.concatenate((np.ones((*x.shape[:2],1)),raw),axis=2)
    x=augment(train)
    target=(np.arange(1,4)[None,:]==labels[:,None]).astype(float)
    beta=np.zeros(x.shape[-1])
    def probs(data,permitted):
        odds=np.where(permitted,np.exp(data@beta),0.)
        return odds/(1+odds.sum(axis=1,keepdims=True))
    for _ in range(60):
        p=probs(x,allowed)
        means=(x*p[:,:,None]).sum(1)
        g=10*beta+np.einsum('ijk,ij->k',x,p-target)
        if max(abs(g))<1.e-9:
            break
        flat=x.reshape(-1,len(beta))
        H=10*np.eye(len(beta))+flat.T@(flat*p.reshape(-1,1))-means.T@means
        step=np.linalg.solve(H,g)
        def objective(par):
            odds=np.where(allowed,np.exp(np.minimum(500,x@par)),0.)
            return np.sum(np.log1p(odds.sum(axis=1))) - (target*(x@par)).sum()+5*(par@par)
        scale_step=1.
        while scale_step>1.e-6 and objective(beta-scale_step*step)>objective(beta)+1.e-10:
            scale_step*=.5
        beta-=scale_step*step
    else:
        raise ValueError('Score equation did not converge')
    return probs(augment(test),visible)


def regression(x,y,test):
    if not len(y):
        return np.zeros(test.shape[:-1])
    scaler=StandardScaler()
    reg=Ridge(alpha=10.,solver='svd').fit(scaler.fit_transform(x),y)
    return reg.predict(scaler.transform(test.reshape(-1,x.shape[-1]))).reshape(test.shape[:-1])


def forecasts(cal):
    menus=read(OUT/'menus.json')
    train,test=([r for r in read(REG) if r['split']==split] for split in SPLITS)
    def features(rows):
        return encode([case_from(r,menus[r['task']]['offers']) for r in rows])[:4]
    a,u,x,d=features(train)
    b,v,z,w=features(test)
    y=np.array([cal[r['task'],'000']-cal[r['task'],m] for r in train for m in SEND])
    choices={(r['task'],r['mask']):'ABCD'.index(r['deploy']) for r in load(OUT/'calibration/receivers.csv')}
    labels=np.array([choices[r['task'],m] for r in train for m in SEND])
    def refit(index):
        i=(index[:,None]*7+np.arange(7)).ravel()
        p=newton(u[i],a[i],labels[i],v,b)
        take=i[labels[i]>0]
        g=np.where(b,regression(x[take,labels[take]-1],y[take],z),0.)
        return p,g,np.sum(p*g,axis=1).reshape(-1,7)
    probs,gains,pred=refit(np.arange(96))
    direct=np.where(b.any(axis=1),regression(d,y,w),0.).reshape(-1,7)
    rng=np.random.default_rng(SEED)
    chunks=[]
    for name in ('optical','spoken'):
        pairs=sorted({r['cluster'] for r in train if r['corpus']==name})
        pos=np.array([[j for j,r in enumerate(train) if r['cluster']==c] for c in pairs])
        chunks.append(pos[rng.integers(0,24,size=(128,24))].reshape(128,-1))
    boot=np.array([refit(index)[2] for index in np.hstack(chunks)])
    spread=np.std(np.concatenate((np.zeros((128,168,1)),boot),axis=2)-boot[:,:,-1:],axis=0,ddof=1)
    for i,(row,r) in enumerate(zip(load(FIT/'decisions.csv'),test,strict=True)):
        assert row['task']==r['task'] and row['always']=='111'
        for j,m in enumerate(SEND):
            for k,c in enumerate('BCD'):
                assert abs(probs[7*i+j,k]-float(row[f'p_{c}_{m}']))<1.e-5
                same(gains[7*i+j,k],row[f'g_{c}_{m}'])
            assert abs(pred[i,j]-float(row['expected_'+m]))<1.e-6
            same(direct[i,j],row['direct_'+m])
        for j,m in enumerate(ACTIONS):
            assert abs(spread[i,j]-float(row['paired_sd_'+m]))<1.e-6
        full=np.r_[0.,pred[i]]
        assert row['two_stage']==ACTIONS[np.argmax(full)]
        adjusted=full-spread[i]
        assert row['uncertain']==(ACTIONS[np.argmax(adjusted)] if adjusted.max()>full[-1] else '111')
        records=menus[r['task']]['offers']['records'][1:]
        def passes(p):
            s,t=p['raw_r1'],p['raw_r2']
            return p['kind']!='R' and s*t>0 and min(abs(s),abs(t))>=1/math.sqrt(8)
        assert row['frozen']==''.join(str(int(passes(p))) for p in records)
    print('Reconstructed 1,176 held-out predictions and the 128 paired bootstrap refits by Newton and SVD.')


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
            clusters.setdefault(tag,[]).append(v-policy['two_stage'][name])
        assert len(clusters)==84 and all(len(v)==2 for v in clusters.values())
        halves=[[statistics.fmean(v) for k,v in clusters.items() if k.startswith(c+'-')]
                    for c in ('letters','fashion')]
        delta=statistics.fmean(statistics.fmean(vals) for vals in halves)
        v,w=(statistics.variance(vals)/42 for vals in halves)
        se=math.sqrt(v+w)/2
        same(cmp['gain'],delta)
        same(cmp['se'],se)
        if se:
            df=41*(v+w)**2/(v*v+w*w)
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
    print('Verified 2,280 receiver losses, 264 local defaults, 11 test policies, both superiority tests and stopping logic.')


if __name__=='__main__':
    assert __debug__
    receipts()
    calibration,test=map(losses,SPLITS)
    with threadpool_limits(limits=1):
        forecasts(calibration)
    inference(test)
