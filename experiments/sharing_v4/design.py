"""Five-agent, three-arm experiment. No provider calls in this module."""
import hashlib
import itertools
import json
from pathlib import Path
import random
import collections
import sys

import numpy as np

from experiments.sharing_v2.native_bank import build, source, specification
from experiments.sharing_v2.design import read, put, digest, sha, MODELS, EFFORTS

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
NAME = 'novelty-20261230-v4'
HOME = ROOT/'runs/dhruv_v4'/NAME
PLANS = ROOT/'research/plans/2026-12-30'
BANK = PLANS/'NATIVE_BANK_v2.json'
PLAN = PLANS/'NOVELTY_PLAN_v4.md'
REG = PLANS/'RESERVED_v4.json'
SEED = 439721
ARMS = ('silent','repeat','new')
FAMILIES = ('linear','square','tanh__')
N = 64
SETTINGS = tuple(itertools.product(MODELS,EFFORTS))
SCHEMAS = {stage:{'type':'object','properties':{key:spec},'additionalProperties':False,'required':[key]}
           for stage,key,spec in [('scout','choice',{'type':'string','enum':list('ABCD')}),
                                   ('receive','model_py',{'type':'string'})]}


def lock_hashes():
    files = [CODE/f for f in ('design.py','operator_cli.py','isolate.py','__init__.py')]
    deps = [ROOT/'experiments/sharing_v2/dispatch.py', BANK, REG, PLAN]
    return dict(native=source(),trial={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files+deps})


def choose():
    bank = read(BANK)
    assert len(bank)==len({r['fingerprint'] for r in bank})==len({r['train_sha256'] for r in bank})==256
    rng = random.Random(SEED)
    selected = []
    for s in range(8):
        for i in rng.sample(list(range(s,256,8)),8):
            entry = bank[i]
            assert all(entry[k]==v for k,v in specification(i).items())
            selected.append(dict(**entry,index=i,stratum=s))
    rng.shuffle(selected)
    return selected


def check_previous(selected):
    # Block overlapping local native manifests and other wide reservations.
    wanted = {r['fingerprint'] for r in selected}
    for f in (ROOT/'runs').rglob('manifest.json'):
        if read(f).get('config',{}).get('fingerprint') in wanted:
            raise FileExistsError(f)
    for f in (ROOT/'research/plans').rglob('RESERVED*.json'):
        if f!=REG and any(r['fingerprint'] in wanted for r in read(f)):
            raise FileExistsError(f)


def columns(i):
    order = list(range(100))
    random.Random(SEED+1000+i).shuffle(order)
    return [order[j:j+25] for j in range(0,100,25)]


def basis(x):
    return (x,x*x-1,np.tanh(1.5*x))


def corr(x,y):
    x = x-x.mean(axis=0)
    y = y-y.mean()
    return (y@x)/(np.linalg.norm(y)*np.linalg.norm(x,axis=0))


def panels(i,x,y):
    # The scouts never see the training rows reserved for fitting.
    h = len(y)//4
    a = np.stack([corr(z,y[:h]) for z in basis(x[:h])])
    b = np.stack([corr(z,y[h:2*h]) for z in basis(x[h:2*h])])
    out = []
    for cols in columns(i):
        features = sorted(cols,key=lambda j:(-abs(a[:,j]).max(),j))[:4]
        candidates = []
        for j in features:
            k = int(abs(a[:,j]).argmax())
            candidates.append(dict(feature=f'x{j+1:03}',form=FAMILIES[k],
                  find=f'{a[k,j]:+.4f}',check=f'{b[k,j]:+.4f}',n=h))
        random.Random(SEED+10000+i*4+len(out)).shuffle(candidates)
        out.append(candidates)
    return out


def strength(p):
    r,s = float(p['find']),float(p['check'])
    return min(abs(r),abs(s))*(1 if r*s>0 else -1)


def line(p):
    return (f"{p['feature']} {p['form']} r1={p['find']} r2={p['check']} "
            f"n={p['n']:03d} each")


def checkpoint(candidates,choices):
    selected = []
    for group,c in zip(candidates,choices,strict=True):
        pick = group['ABCD'.index(c)] if c is not None else max(group,key=strength)
        selected.append(pick)
    assert len({p['feature'] for p in selected})==4
    selected.sort(key=lambda p:(-strength(p),p['feature']))
    assert len(set(len(line(p)) for p in selected))==1
    return dict(pair=selected[:2],base=selected[2:],by_scout=choices)


def job(stage,i,**kw):
    data = dict(stage=stage,i=i,**kw)
    return dict(id=digest([NAME,data])[:24],**data)


def schedule(stage):
    ids = [r['index'] for r in read(REG)]
    jobs = []
    for i in ids:
        if stage=='scout':
            jobs.extend(job(stage,i,scout=j,model=MODELS[0],effort='low') for j in range(4))
        else:
            assert stage=='receive'
            for (m,e),side,arm in itertools.product(SETTINGS,(0,1),ARMS):
                jobs.append(job(stage,i,model=m,effort=e,side=side,arm=arm))
    random.Random(SEED+(1 if stage=='scout' else 2)).shuffle(jobs)
    assert len(jobs)==len({j['id'] for j in jobs})==N*(4 if stage=='scout' else 24)
    return [dict(position=k,**j) for k,j in enumerate(jobs)]


def render(j,data):
    intro = ("Work independently and use only this message. No tools, files, network or outside state. "
         "Predict a continuous target from 100 numeric features. "
         "Training-only evidence reports Pearson correlations on disjoint screening and replication rows. "
         "linear means x, square means x*x-1 and tanh__ means tanh(1.5*x).\n")
    if j['stage']=='scout':
        return intro+("You cover an assigned group of 25 columns. For each column the strongest of three "
          "forms was chosen on the screening sample, then the top four columns were retained. "
          "Consider selection bias, directional agreement and the strength of replication. "
          "Choose the most credible predictive relationship to relay to a colleague. "
          "Return only its letter in choice.\n")+'\n'.join(
            f"{k} {line(p)}" for k,p in zip('ABCD',data[j['scout']]))
    seen,other = data['pair'][j['side']],data['pair'][1-j['side']]
    extra = {'new':line(other),'repeat':line(seen),'silent':'(none)'}[j['arm']]
    assert len({q['feature'] for q in data['base']+[seen,other]})==4
    return intro+f"""You are the generalist. Return one complete Python module as model_py, without Markdown.
Your starting predictor is ridge on the two base terms below. Propose a better predictor.
All attempts, including the starting model, fit on the same {2*seen['n']} fresh rows disjoint from both evidence samples.
Your model may use any of the 100 columns and learn new relationships during fit.
You may ignore unreliable findings. Identical statistics come from the same rows and provide no independent replication.
Use quantitative evidence, regularization and your own judgment. A separate validation set will choose between the starting predictor and your submission. Aim for low held-out MSE.
Implement class Model with fit(self,X,y) and predict(self,X) returning one finite value per row.
X is a pandas DataFrame with columns x001 through x100. y is a numeric pandas Series. No other data are provided.
Use numpy, pandas, scipy or sklearn. Include imports. Deterministic CPU, n_jobs=1, under 30 seconds. Be concise, aim for 250 tokens of code.
Base term one  {line(data['base'][0])}
Base term two  {line(data['base'][1])}
Existing notebook entry  {line(seen)}
Incoming peer report  {extra}
"""


def baseline(state,x,y,features):
    # Ridge with penalty 3 after standardization. No constant column penalty.
    def matrix(xx):
        return np.column_stack([basis(xx[:,int(p['feature'][1:])-1])[FAMILIES.index(p['form'])]
                                for p in features])
    train = matrix(x)
    offset,scale = train.mean(0),train.std(0)
    design = (train-offset)/scale
    coef = np.linalg.solve(design.T@design+3*np.eye(len(features)),design.T@(y-y.mean()))
    return [y.mean()+((matrix(xx)-offset)/scale)@coef for xx in state]


def prepare():
    rows = choose()
    check_previous(rows)
    assert read(REG)==rows
    HOME.mkdir(parents=True)
    for name in ('calls','inputs','gates'):
        (HOME/name).mkdir()
    for stage,schema in SCHEMAS.items():
        put(HOME/(stage+'.schema.json'),schema)
        put(HOME/(stage+'.jobs.json'),schedule(stage))
    hashes = {}
    for r in rows:
        i = r['index']
        problem = build(i)
        assert problem.fingerprint()==r['fingerprint']
        t = problem.data
        x,y = t.X_train,t.y_train
        assert sha(x.tobytes()+y.tobytes())==r['train_sha256']
        assert len(y)%4==0 and len(t.y_val)==750 and len(t.y_test)==10000
        path = HOME/'inputs'/r['task']
        path.mkdir()
        public = panels(i,x,y)
        put(path/'panels.json',public)
        h = len(y)//2
        with (path/'kit.npz').open('xb') as f:
            np.savez(f,columns=np.array(t.columns),X_train=x[h:],y_train=y[h:],X_val=t.X_val,X_test=t.X_test)
        hashes[str(i)] = dict(panels=digest(public),kit=sha((path/'kit.npz').read_bytes()))
    put(HOME/'freeze.json',dict(source=lock_hashes(),run=NAME,inputs=hashes,registry=digest(rows),
        schedule={s:digest(schedule(s)) for s in SCHEMAS}))
    print('Locked',len(rows),'tasks, 256 scouts and 1,536 continuation assignments')


def validate(stage):
    lock = read(HOME/'freeze.json')
    assert lock['source']==lock_hashes() and digest(read(REG))==lock['registry']
    assert digest(schedule(stage))==lock['schedule'][stage]==digest(read(HOME/(stage+'.jobs.json')))
    assert read(HOME/(stage+'.schema.json'))==SCHEMAS[stage]
    return lock


def states():
    group = collections.defaultdict(dict)
    for j in schedule('scout'):
        result = read(HOME/'calls'/j['id']/'result.json')
        assert result['job']==j and result['status'] in ('ok','malformed','timeout')
        group[j['i']][j['scout']] = result['choice']
    locked = validate('scout')
    out = {}
    for i,picks in group.items():
        raw = read(HOME/'inputs'/f'wide_{i:03}'/'panels.json')
        assert digest(raw)==locked['inputs'][str(i)]['panels']
        out[str(i)] = checkpoint(raw,[picks[q] for q in range(4)])
    return out


def freeze_messages():
    out = states()
    put(HOME/'messages.json',out)
    prompts = [digest(render(j,out[str(j['i'])])) for j in schedule('receive')]
    # Two orientations by three arms, sent under four different settings.
    assert len(out)==N and collections.Counter(prompts).most_common()[-1][1]==4
    assert len(set(prompts))==6*N
    put(HOME/'messages.lock.json',dict(states=digest(out),prompts=prompts))
    print('Locked',len(out),'task states with two counterbalanced orientations.')


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:] == ['reserve']:
        rows=choose()
        check_previous(rows)
        put(REG,rows)
        print('Reserved',len(rows),'tasks in',REG)
    elif sys.argv[1:] == ['prepare']:
        prepare()
    elif sys.argv[1:] == ['freeze']:
        freeze_messages()
    else:
        raise SystemExit('reserve | prepare | freeze')
