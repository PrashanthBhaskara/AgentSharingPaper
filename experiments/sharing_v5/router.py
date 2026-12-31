"""Inference for the single-candidate wide-bank policy. Standard library only."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

FIT = Path(__file__).resolve().parents[2]/'research/reports/2026-12-31/gain_v5/fit'
MODELS = ('gpt-6-luna','gpt-6.3-astra')
POLICIES = ('never','always','exact','statistical','content','filtered','ridge')
FIELDS = ('model','effort','base_one','base_two','note','inbound')
CORR = r'[+-](?:0\.[0-9]{4}|1\.0000)'
FORM = r'(linear|square|tanh__)'
COLUMN = r'(x(?:00[1-9]|0[1-9][0-9]|100))'
N = r'(150|375)'
STANDARD = re.compile(fr'{COLUMN} {FORM} r1=({CORR}) r2=({CORR}) n={N} each')
REORDERED = re.compile(fr'{FORM} {COLUMN} n={N} each r2=({CORR}) r1=({CORR})')


def parse(text):
    """Canonicalize only the two known layouts. Samples are common by protocol."""
    if not isinstance(text,str):
        raise ValueError('Expected one formatted evidence line')
    if hit:=STANDARD.fullmatch(text):
        col,form,a,b,n=hit.groups()
    elif hit:=REORDERED.fullmatch(text):
        form,col,n,b,a=hit.groups()
    else:
        raise ValueError('Unrecognized evidence format')
    return col,form,float(a),float(b),int(n)


def support(t):
    _,_,a,b,_=t
    return min(abs(a),abs(b))*(1 if a*b>0 else -1)


def features(case):
    if set(case)!=set(FIELDS):
        raise ValueError('Use only model, effort, base_one, base_two, note and inbound')
    if case['model'] not in MODELS or case['effort'] not in ('low','high'):
        raise ValueError('Receiver outside study')
    known=[case[k] for k in ('base_one','base_two','note')]
    base1,base2,note=[parse(s) for s in known]
    p=parse(case['inbound'])
    prior=(base1,base2,note)
    if len({q[0] for q in prior})!=3 or any(q[-1]!=p[-1] for q in prior):
        raise ValueError('Checkpoint columns or sample sizes outside design')
    if any(p[0]==q[0] and p!=q for q in prior):
        raise ValueError('Independent or conflicting remeasurement outside design')
    _,form,a,b,n=p
    new=int(p not in prior)
    exact=int(case['inbound'] in known)
    astra=int(case['model']==MODELS[1])
    high=int(case['effort']=='high')
    large=int(n==375)
    s=support(p)
    # Predict the signed change, including the possibility of harm from reminders.
    x=dict(new=new,exact=exact,large_sample=large,astra=astra,high=high,
           notebook_strength=support(note),base_strength=(support(base1)+support(base2))/2,
           new_screen=new*abs(a),new_replication=new*abs(b),new_agreement=new*int(a*b>0),
           new_strength=new*s,new_product=new*a*b,new_square=new*int(form=='square'),
           new_tanh=new*int(form=='tanh__'),new_astra=new*astra,new_high=new*high,
           new_large=new*large)
    return x,s*math.sqrt(n)


def passes(z,cut):
    if cut=='none':
        return False
    if cut=='all':
        return True
    return z>=float(cut)


def route(case,model,cost=0.):
    """Apply fixed rules. Cost is a loss-equivalent penalty per delivered message."""
    if not math.isfinite(cost) or cost<0:
        raise ValueError('Expected finite nonnegative cost')
    x,z=features(case)
    if model['version']!='gain_v5' or list(x)!=model['features']:
        raise ValueError('Incompatible model or feature order')
    contributions={key:(x[key]-mean)/sd*beta for key,mean,sd,beta in zip(
        model['features'],model['mean'],model['scale'],model['coef'],strict=True)}
    gain=model['intercept']+math.fsum(contributions.values())
    if not math.isfinite(gain):
        raise ValueError('Nonfinite score')
    decisions=dict(never=False,always=True,exact=not x['exact'],statistical=z>=2.,
                   content=bool(x['new']),filtered=bool(x['new'] and passes(z,model['cutoff'])),
                   ridge=gain>cost)
    return dict(expected_gain=gain,net_gain=gain-cost,send=decisions['ridge'],support_z=z,
                policies=decisions,contributions=contributions)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case',nargs='?',type=Path,help='JSON case, or standard input')
    cli.add_argument('--model',type=Path,default=FIT/'model.json')
    cli.add_argument('--cost',type=float,default=0.)
    args=cli.parse_args()
    case=json.loads(args.case.read_text()) if args.case else json.load(sys.stdin)
    print(json.dumps(route(case,json.loads(args.model.read_bytes()),args.cost),indent=2,allow_nan=False))


if __name__=='__main__':
    main()
