"""Offline uncertainty-aware routing from the same information shown to the receiver."""
import argparse
import json
import math
from pathlib import Path
import sys

FIT=Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/transfer_v6/fit'
ACTIONS=('10','01','00')
POLICIES=('always','frozen','never','dedup','retuned','matched','mean_only','uncertain')
NUMS=('r1','r2','loss1','loss2','positive','agree_a','agree_b')


def validate(case):
    if set(case)!={'model','effort','records'} or len(case['records'])!=4:
        raise ValueError('Supply exactly model, effort and four records A to D')
    if case['model'] not in ('gpt-6-luna','gpt-6.3-astra') or case['effort'] not in ('low','high'):
        raise ValueError('Unknown receiver')
    records={}
    for i,p in enumerate(case['records']):
        if set(p)!=set(NUMS)|{'id','shifted'} or not isinstance(p['id'],str) or not p['id']:
            raise ValueError('Unrecognized or incomplete evidence')
        if p['shifted'] not in (0,1) or (i<2 and p['shifted']):
            raise ValueError('Only a peer can have a changed negative population')
        if not all(-1<=p[k]<=1 for k in ('r1','r2')) or not all(0<=p[k]<=1 for k in ('loss1','loss2')):
            raise ValueError('Out-of-range diagnostic')
        if not all(type(p[k]) is int and 0<=p[k]<=16 for k in ('positive','agree_a','agree_b')):
            raise ValueError('Counts must describe the 16 local vectors')
        if p['id'] in records and p!=records[p['id']]:
            raise ValueError('Record ID collision')
        records[p['id']]=p
    if len({p['id'] for p in case['records'][:2]})!=2:
        raise ValueError('Two distinct notebook records required')


def strength(p):
    return (1 if p['r1']*p['r2']>0 else -1)*min(abs(p['r1']),abs(p['r2']))*math.sqrt(8)


def threshold(case,cutoff,require_match=False):
    a,b,*peers=case['records']
    known={a['id'],b['id']}
    mask=''
    for p in peers:
        supported=(cutoff=='all' or (cutoff!='none' and p['r1']*p['r2']>0 and strength(p)>=float(cutoff)))
        send=p['id'] not in known and supported and not (require_match and p['shifted'])
        mask+='1' if send else '0'
        if send:
            known.add(p['id'])
    return mask


def features(case,mask):
    """Features characterize what would be withheld relative to sending both peers."""
    if mask not in ACTIONS:
        raise ValueError('Expected a strict subset of the two reports')
    a,b,*peers=case['records']
    dropped=[p for p,c in zip(peers,mask) if c=='0']
    kept=[a,b]+[p for p,c in zip(peers,mask) if c=='1']
    best=min(kept,key=lambda p:p['loss2'])
    agree='agree_a' if a['loss2']<=b['loss2'] else 'agree_b'
    known={p['id'] for p in kept}
    def total(fn):
        return math.fsum(fn(p) for p in dropped)
    return dict(
        both=int(len(dropped)==2),
        astra=int(case['model']=='gpt-6.3-astra'),high=int(case['effort']=='high'),
        notebook_best=min(a['loss2'],b['loss2']),notebook_agreement=a['agree_b']/16,
        retained_loss=best['loss2'],retained_shift=best['shifted'],
        removed_best=min(p['loss2'] for p in dropped),
        replication_advantage=max(0.,best['loss2']-min(p['loss2'] for p in dropped)),
        duplicates=total(lambda p:p['id'] in known),
        shifted=total(lambda p:p['shifted']),
        replicated=total(strength),
        instability=total(lambda p:abs(p['loss2']-p['loss1'])),
        imbalance=total(lambda p:abs(p['positive']/16-.5)),
        agreement=total(lambda p:p[agree]/16),
        shift_strength=total(lambda p:p['shifted']*strength(p)),
        shift_disagreement=total(lambda p:p['shifted']*(1-p[agree]/16)),
        shift_imbalance=total(lambda p:p['shifted']*abs(p['positive']/16-.5)),
        shifted_agreement_gap=total(lambda p:p['shifted']*abs(p['agree_a']-p['agree_b'])/16))


def estimate(x,model):
    """Covariance is across complete bootstrap refits on the raw feature scale."""
    if model['version']!='transfer_v6' or list(x)!=model['features']:
        raise ValueError('Incompatible model')
    v=list(x.values())
    gain=model['intercept']+math.fsum((a-m)/s*b for a,m,s,b in
             zip(v,model['mean'],model['scale'],model['coef'],strict=True))
    w=[1.]+v
    cov=model['bootstrap_cov']
    variance=math.fsum(a*b*c for a,row in zip(w,cov,strict=True)
                       for b,c in zip(w,row,strict=True))
    if not math.isfinite(gain) or not math.isfinite(variance) or variance< -1.e-10:
        raise ValueError('Invalid model or nonfinite forecast')
    sd=math.sqrt(max(variance,0.))
    return dict(gain=gain,sd=sd,adjusted=gain-sd)


def route(case,model):
    """A one in the first position delivers C. A one in the second delivers D."""
    validate(case)
    scores={'11':dict(gain=0.,sd=0.,adjusted=0.)}
    for mask in ACTIONS:
        scores[mask]=estimate(features(case,mask),model)
    best=lambda metric:max(scores,key=lambda m:scores[m][metric])
    policies=dict(always='11',frozen=threshold(case,1.),never='00',dedup=threshold(case,'all'),
                  retuned=threshold(case,model['cutoff']),matched=threshold(case,1.,True),
                  mean_only=best('gain'),uncertain=best('adjusted'))
    return dict(send=policies['uncertain'],policies=policies,scores=scores)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case',type=Path,nargs='?',help='JSON input file or standard input')
    cli.add_argument('--model',type=Path,default=FIT/'model.json')
    args=cli.parse_args()
    case=json.loads(args.case.read_bytes()) if args.case else json.load(sys.stdin)
    print(json.dumps(route(case,json.loads(args.model.read_bytes())),allow_nan=False,indent=2))
