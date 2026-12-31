"""Five-agent, prospective policy experiment. No provider calls in this module."""
import itertools
from pathlib import Path
import random
import collections
import sys

import numpy as np

from experiments.sharing_v2.native_bank import build, source, specification
from experiments.sharing_v2.design import read, put, digest, sha, MODELS, EFFORTS

from experiments.sharing_v4.design import panels, checkpoint, strength, line, baseline

ROOT = Path(__file__).resolve().parents[2]
CODE = Path(__file__).resolve().parent
NAME = 'gain-20261231-v5'
HOME = ROOT/'runs/dhruv_v5'/NAME
PLANS = ROOT/'research/plans/2026-12-31'
PRIOR = ROOT/'research/plans/2026-12-30'
OUT = ROOT/'research/reports/2026-12-31/gain_v5'
BANK = PRIOR/'NATIVE_BANK_v2.json'
PLAN = PLANS/'GAIN_PLAN_v5.md'
REG = PLANS/'RESERVED_v5.json'
SEED = 927531
ARMS = ('silent','exact','rewrite','peer','alternate')
SPLITS = ('calibration','test')
N = 192
CUT = N//2*len(ARMS)
SETTINGS = tuple(itertools.product(MODELS,EFFORTS))
SCHEMAS = {stage:{'type':'object','properties':{key:spec},'additionalProperties':False,'required':[key]}
           for stage,key,spec in [('scout','choice',{'type':'string','enum':list('ABCD')}),
                                   ('receive','model_py',{'type':'string'})]}


def lock_hashes():
    files = [CODE/f for f in ('design.py','operator_cli.py','__init__.py')]
    deps = [ROOT/'experiments/sharing_v2/dispatch.py', BANK, REG, PLAN,
            PRIOR/'RESERVED_v4.json',ROOT/'experiments/sharing_v4/design.py',
            ROOT/'experiments/sharing_v4/isolate.py',ROOT/'harness/checks.py',ROOT/'harness/runner.py']
    return dict(native=source(),trial={str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files+deps})


def choose():
    bank = read(BANK)
    old = read(PRIOR/'RESERVED_v4.json')
    assert len(bank)==len({r['fingerprint'] for r in bank})==len({r['train_sha256'] for r in bank})==256
    used = {r['index'] for r in old}
    assert len(old)==len(used)==64
    for r in old:
        assert all(r[k]==v for k,v in bank[r['index']].items())
    rng = random.Random(SEED)
    selected = []
    for s in range(8):
        available = [i for i in range(s,256,8) if i not in used]
        assert len(available)==24
        rng.shuffle(available)
        for split in SPLITS:
            # Three complete blocks of four settings per stratum and split.
            for fold in range(3):
                first = (s+fold)%2
                for k,(m,e) in enumerate(SETTINGS):
                    i = available.pop()
                    entry = bank[i]
                    assert all(entry[key]==v for key,v in specification(i).items())
                    selected.append(dict(**entry,index=i,stratum=s,split=split,
                         fold=fold if split=='calibration' else None,model=m,effort=e,side=(first+k)%2))
    rng.shuffle(selected)
    assert len(selected)==N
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


def variant(p):
    # Same fields, values, sample and byte count. Order alone changes.
    return (f"{p['form']} {p['feature']} n={p['n']:03d} each "
            f"r2={p['check']} r1={p['find']}")


def packet(state,arm):
    seen = state['note']
    if arm=='silent':
        return '(none)'
    if arm=='rewrite':
        return variant(seen)
    return line({'exact':seen,'peer':state['peer'],'alternate':state['alternate']}[arm])


def make_state(row,raw,choices):
    cp = checkpoint(raw,choices)
    note,peer = cp['pair'][::1 if row['side']==0 else -1]
    panel = next(g for g in raw if peer in g)
    alt = max((p for p in panel if p!=peer),key=lambda p:abs(float(p['find'])))
    assert len({p['feature'] for p in cp['base']+[note,peer,alt]})==5
    state = dict(note=note,peer=peer,alternate=alt,base=cp['base'],by_scout=choices)
    reports = [packet(state,a) for a in ARMS[1:]]
    assert len(set(reports))==4 and len({len(a.encode()) for a in reports})==1
    return state


def job(stage,i,**kw):
    data = dict(stage=stage,i=i,**kw)
    return dict(id=digest([NAME,data])[:24],**data)


def schedule(stage):
    jobs = []
    rows = read(REG)
    if stage=='scout':
        jobs = [job(stage,r['index'],scout=k,model=MODELS[0],effort='low')
                for r in rows for k in range(4)]
        random.Random(SEED+1).shuffle(jobs)
    else:
        assert stage=='receive'
        for k,split in enumerate(SPLITS):
            group = [job(stage,r['index'],model=r['model'],effort=r['effort'],arm=a,split=split)
                     for r in rows if r['split']==split for a in ARMS]
            random.Random(SEED+2+k).shuffle(group)
            jobs.extend(group)
    assert len(jobs)==len({j['id'] for j in jobs})==N*(4 if stage=='scout' else len(ARMS))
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
    seen,extra = data['note'],packet(data,j['arm'])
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
    print('Locked',len(rows),'tasks, 768 scouts and 960 continuation assignments')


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
    rows = {r['index']:r for r in read(REG)}
    for i,picks in group.items():
        raw = read(HOME/'inputs'/f'wide_{i:03}'/'panels.json')
        assert digest(raw)==locked['inputs'][str(i)]['panels']
        out[str(i)] = make_state(rows[i],raw,[picks[q] for q in range(4)])
    return out


def freeze_messages():
    out = states()
    put(HOME/'messages.json',out)
    prompts = [digest(render(j,out[str(j['i'])])) for j in schedule('receive')]
    assert len(out)==N and len(set(prompts))==len(prompts)==len(ARMS)*N
    put(HOME/'messages.lock.json',dict(states=digest(out),prompts=prompts))
    print('Locked',len(out),'task states and all five continuations per task.')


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
