"""Predict which reports will influence deployment and whether switching helps."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import softmax

from .bank import ACTIONS, BUDGETS, OUT, SEND, SETTINGS, read
from .design import width

FIT=OUT/'fit'
VERSION='competition_v7'
POLICIES=('two_stage','always','frozen','retuned','never','dedup','matched','probe',
          'direct','certain_adoption','uncertain')
FIELDS={'kind','audit','check','agree','r1','r2','fit','positive','wins','losses',
        'margin','raw_r1','raw_r2'}
RECORDS='BCD'


def validate(case):
    if set(case)!={'model','effort','records','budget'} or len(case['records'])!=4:
        raise ValueError('Supply the model, effort, budget and four records A through D')
    if (case['model'],case['effort']) not in SETTINGS or case['budget'] not in BUDGETS:
        raise ValueError('Unsupported receiver setting or communication limit')
    a=case['records'][0]
    for j,p in enumerate(case['records']):
        if set(p)!=FIELDS or p['kind'] not in ('T','X','R') or (not j and p['kind']!='T'):
            raise ValueError('Invalid fields or population')
        for name in ('audit','check','fit','margin','agree','positive','wins','losses'):
            end=1000 if name in ('audit','check','fit','margin') else 8
            if type(p[name]) is not int or not 0<=p[name]<=end:
                raise ValueError('Metric out of range')
        for name in ('r1','r2'):
            val=p['raw_'+name]
            if not -1<=val<=1 or round(100*val)!=p[name]:
                raise ValueError('Invalid correlation')
        if p['wins']+p['losses']>8 or (p['kind']=='R' and any(p[k]!=a[k] for k in FIELDS-{'kind'})):
            raise ValueError('Invalid overlap counts or repeated evidence')
    if a['agree']!=8 or a['wins'] or a['margin'] or a['losses']:
        raise ValueError('A is its own reference')


def strength(p):
    x,y=p['raw_r1'],p['raw_r2']
    return (1 if x*y>0 else -1)*min(abs(x),abs(y))*math.sqrt(8)


def threshold(case,cutoff,match=False):
    """Record equality to A is known. Distinct peers cannot copy one another in this bank."""
    def accept(p):
        ok=cutoff=='all' or (cutoff!='none' and p['raw_r1']*p['raw_r2']>0 and strength(p)>=float(cutoff))
        return p['kind']!='R' and ok and (not match or p['kind']=='T')
    return ''.join('1' if accept(p) else '0' for p in case['records'][1:])


def delta(a,p):
    """Features used in the conditional gain stage, in the upstream summary units."""
    shift=int(p['kind']=='X')
    gap=a['audit']-p['audit']
    rep=a['check']-p['check']
    return dict(probe_gap=gap,rep_gap=rep,fit_gap=a['fit']-p['fit'],
                reliability_gap=strength(p)-strength(a),
                shift=shift,shift_probe=shift*gap,shift_replication=shift*rep,
                shift_reliability=shift*strength(p),vote_gap=abs(a['positive']-4)-abs(p['positive']-4),
                signed_wins=p['wins']-p['losses'],disagreement=8-p['agree'],distance=p['margin'])


def slate(case,mask):
    """Candidate rows for choice and value. Aggregate summaries for the direct ablation."""
    if mask not in SEND:
        raise ValueError('Expected a nonempty subset')
    a,*peers=case['records']
    active=[k for k,p in enumerate(peers) if mask[k]=='1' and p['kind']!='R']
    seen=[peers[k] for k in active]
    w=width(case['budget'],mask)
    common=dict(astra=int(case['model']=='gpt-6.3-astra'),high=int(case['effort']=='high'),
                detail=w,compressed=int(w<24),count=len(active),copies=mask.count('1')-len(active),
                local_probe=a['audit'],local_rep=a['check'])
    offers=[]
    for k,p in enumerate(peers):
        x=delta(a,p)
        rivals=[peers[j] for j in active if k!=j]
        u=dict(**common,**x,second=int(k==1),third=int(k==2),
               best_probe=min([a['audit']]+[r['audit'] for r in rivals])-p['audit'],
               best_rep=min([a['check']]+[r['check'] for r in rivals])-p['check'],
               beats=int(x['probe_gap']>0 and x['rep_gap']>0),
               conflict=int(x['probe_gap']*x['rep_gap']<0),
               hidden_corr=int(w<24)*x['reliability_gap'])
        offers.append((k in active,u,x))
    best=min(seen or [a],key=lambda r:r['audit'])
    group=dict(**common,**delta(a,best),shifted=sum(p['kind']=='X' for p in seen),
               max_rep=max([0]+[a['check']-p['check'] for p in seen]),
               max_joint=max([0]+[a['audit']+a['check']-p['audit']-p['check'] for p in seen]))
    return offers,group


def encode(cases):
    if not cases:
        raise ValueError('Empty input')
    valid,u,x,group=[],[],[],[]
    for case in cases:
        validate(case)
        for mask in SEND:
            rows,g=slate(case,mask)
            valid.append([v for v,_,_ in rows])
            u.append([list(o.values()) for _,o,_ in rows])
            x.append([list(p.values()) for _,_,p in rows])
            group.append(list(g.values()))
    names=dict(choice=list(rows[0][1]),value=list(rows[0][2]),direct=list(g))
    return np.asarray(valid),np.array(u,float),np.array(x,float),np.array(group,float),names


def apply(x,model):
    return (x-np.array(model['mean']))/np.array(model['scale'])@np.array(model['coef'])+model['intercept']


def forward(valid,u,x,params):
    # Category zero is the committed classifier, including adoption of an exact copy.
    scores=np.where(valid,apply(u,params['choice']),-np.inf)
    prob=softmax(np.column_stack((np.zeros(len(u)),scores)),axis=1)[:,1:]
    gain=np.where(valid,apply(x,params['value']),0.)
    return prob,gain,(prob*gain).sum(axis=1)


def choose(v):
    # ACTIONS is already ordered by increasing count, then position.
    return ACTIONS[int(np.argmax(v))]


def predict(cases,model):
    valid,u,x,group,names=encode(cases)
    if model['version']!=VERSION or model['features']!=names:
        raise ValueError('Incompatible model')
    p,g,mu=forward(valid,u,x,model)
    direct=np.where(valid.any(axis=1),apply(group,model['direct']),0.)
    draws=np.asarray([forward(valid,u,x,b)[2].reshape(-1,len(SEND)) for b in model['boot']])
    # Uncertainty of a paired contrast, including the uncertainty of always sharing.
    draws=np.concatenate((np.zeros((*draws.shape[:2],1)),draws),axis=2)
    sd=(draws-draws[:,:,[-1]]).std(axis=0,ddof=1)
    if not all(np.isfinite(z).all() for z in (p,g,mu,direct,sd)):
        raise ValueError('Nonfinite prediction')
    results=[]
    for i,case in enumerate(cases):
        a,*peers=case['records']
        start=i*len(SEND)
        loc=slice(start,start+len(SEND))
        expected=np.r_[0.,mu[loc]]
        adjusted=expected-sd[i]
        penalties=choose(adjusted) if max(adjusted)>expected[-1] else '111'
        single=[g[start+j,j] if valid[start+j,j] else -np.inf for j in range(3)]
        audit=[a['audit']-q['audit'] if q['kind']!='R' else -np.inf for q in peers]
        policies=dict(two_stage=choose(expected),always='111',frozen=threshold(case,1.),
             retuned=threshold(case,model['cutoff']),never='000',dedup=threshold(case,'all'),
             matched=threshold(case,1.,True),probe=choose([0.]+audit),
             direct=choose(np.r_[0.,direct[loc]]),certain_adoption=choose([0.]+single),
             uncertain=penalties)
        assert tuple(policies)==POLICIES
        scores={'000':dict(switch=0.,expected=0.,paired_sd=float(sd[i,0]),direct=0.)}
        for j,mask in enumerate(SEND,start):
            scores[mask]=dict(switch=float(p[j].sum()),expected=float(mu[j]),
                   paired_sd=float(sd[i,j-start+1]),direct=float(direct[j]),
                   **{'p_'+c:float(p[j,k]) for k,c in enumerate(RECORDS)},
                   **{'g_'+c:float(g[j,k]) for k,c in enumerate(RECORDS)})
        results.append(dict(policies=policies,scores=scores))
    return results


def route(case,model):
    return predict([case],model)[0]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Route a local JSON case with the locked v7 fit')
    parser.add_argument('case',type=Path)
    parser.add_argument('--model',type=Path,default=FIT/'model.json')
    args=parser.parse_args()
    print(json.dumps(route(read(args.case),read(args.model)),indent=2,allow_nan=False))
