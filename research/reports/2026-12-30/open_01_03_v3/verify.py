"""Read-only audit of the nine local input, fork and result archives.
From the repo root run python -B research/reports/2026-12-30/open_01_03_v3/verify.py
No worker, network request, fitting or generated Python is executed.
"""
import ast
import collections
import csv
import datetime as dt
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from dataset.generate_regime import make_task
from experiments.sharing_v2.native_bank import source as source_hashes

HERE = ROOT / 'research/reports/2026-12-30/open_01_03_v3'
BASE = ROOT / 'runs/dhruv_v1'


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def digest(obj):
    b = json.dumps(obj, sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(b).hexdigest()


def close(a, b):
    assert math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-12), (a, b)


def mse(y, p):
    assert y.shape == p.shape and np.isfinite(p).all()
    return float((y-p) @ (y-p) / len(y))


STUDY = read(HERE/'study.json')
HOME = ROOT/STUDY['campaign_dir']
DESIGN = read(HOME/'design.json')
assert all(STUDY[k] == v for k, v in DESIGN.items())
ROLES = ('sparse-linear', 'transform', 'interaction', 'black-box', 'generalist')
SENDERS = ('transform', 'interaction')
MODELS = ('gpt-6-luna', 'gpt-6.3-astra')
EFFORTS = ('low', 'high')
VIEW = ('claim', 'form', 'features', 'evidence', 'conditions', 'limitations')


def inspect_archive(name, task, stage, parent):
    a = BASE/name
    manifest = read(a/'manifest.json')
    assert manifest['id'] == name
    c = manifest['config']
    assert c['kind'] == 'native_balanced_'+stage and c['origin'] == parent
    assert c['task'] == task and c['fingerprint'] == DESIGN['tasks'][task]['fingerprint']
    assert c['adapter_sources'] == source_hashes()
    assert all(sha(ROOT/k) == v for k,v in manifest['files'].items())
    assert {str(p.relative_to(a)):sha(p) for p in a.rglob('*')
            if p.is_file() and p != a/'complete.json'} == read(a/'complete.json')['hashes']
    return a


def truth(task, archives):
    # Regenerate the feature distributions, manually apply the term functions
    # and compare the matrices in each isolated grader to the independent splits.
    seed = [20261230, int(task[-2:])]
    terms = make_task(seed+[0])
    obs = {}
    for k,n in enumerate([1500,750,10000],1):
        rng = np.random.default_rng(seed+[k])
        x = rng.normal(size=(n,100))
        mu = np.zeros(n)
        for t in terms:
            kind,cols = t['type'],t['features']
            a = x[:,cols[0]]
            if kind == 'lin':
                z = a
            elif kind == 'tanh':
                z = np.tanh(a*t['scale']) / t['std']
            elif kind == 'sin_product':
                z = np.sin(t['scale']*a*x[:,cols[1]]) / t['std']
            else:
                assert kind in ('gated_linear','gated_square')
                gate = (x[:,cols[1]] > t['threshold']) == t['above']
                value = a if kind == 'gated_linear' else (a*a-1)/math.sqrt(2)
                z = np.where(gate,value,0.) / math.sqrt(t['gate_probability'])
            mu += t['coef']*z
        obs[k] = (x,mu+math.sqrt(3/7)*rng.normal(size=n),mu)
    for path in archives:
        with np.load(path/'grader/data.npz', allow_pickle=False) as kit:
            assert set(kit.files) == {'columns','X_train','X_val','X_test','y_train'}
            assert list(kit['columns']) == [f'x{i:03}' for i in range(1,101)]
            for k,label in enumerate(('train','val','test'),1):
                np.testing.assert_array_equal(kit['X_'+label], obs[k][0])
            np.testing.assert_allclose(kit['y_train'],obs[1][1],rtol=0,atol=1e-13)
        sample = next((path/'jobs').glob('*/train.csv'))
        np.testing.assert_allclose(np.loadtxt(sample, delimiter=',', skiprows=1),
            np.column_stack(obs[1][:2]),rtol=0,atol=1e-13)
    return obs, terms


def prompts():
    texts = []
    ops = {}
    for path in [HOME/'operator_v3.py',HOME/'operator_v3b.py']:
        text = path.read_text()
        ops[sha(path)] = path.name
        texts.append(text.split('    put(HERE/(phase+')[0])
    assert texts[0] == texts[1]
    constants = {node.targets[0].id:ast.literal_eval(node.value)
                 for node in ast.parse(texts[0]).body if isinstance(node, ast.Assign)
                 and isinstance(node.targets[0],ast.Name) and
                 node.targets[0].id in ('HEADER','EXP','SUB')}
    return ops, constants


OPS, TEXT = prompts()


def check_execution(task, phase, src, j, dest, response):
    job = j['id']
    public = src/'jobs'/job
    raw = HOME/(task+'-'+phase+'-returns')/job
    back = dest/'raw'/job
    info,trace = read(raw/'usage.json'),read(raw/'trace.json')
    assert info == response['usage'] and info['job_id'] == job
    assert info['model'] == j['model'] and info['effort'] == j['effort'] and info['usd'] == 0
    assert all(sha(p) == sha(raw/p.relative_to(back)) for p in back.rglob('*') if p.is_file())
    assert all(sha(raw/path) == h for path,h in trace['evidence'].items())
    launch = read(raw/'launch.json')
    assert launch == trace['launch'] and launch['task'] == task and launch['job_id'] == job
    assert launch['phase'] == phase and launch['design'] == sha(HOME/'design.json')
    assert launch['sandbox'] == sha(HOME/'box3.py')
    assert OPS[launch['operator']] == ('operator_v3b.py' if phase == 'forks' and launch['index'] >= 30 else 'operator_v3.py')
    f = launch['flags']
    assert f.count('-m') == 1 and f[f.index('-m')+1] == j['model']
    assert [s for s in f if s.startswith('model_reasoning_effort=')] == ['model_reasoning_effort="'+j['effort']+'"']
    assert all(x in f for x in ['--ephemeral','--ignore-user-config','read-only',
        'forced_login_method="chatgpt"','model_provider="openai"','web_search="disabled"'])
    files = {p.name:sha(p) for p in public.iterdir() if p.is_file()}
    assert files == launch['public_files'] and set(files) == {'brief.md','train.csv','checkpoint.json'}
    assert files['train.csv'] == DESIGN['tasks'][task]['train']
    assert read(public/'checkpoint.json') == dict(state=j['state'],message=j['message'])
    assert digest(j['state']) == j['checkpoint']
    base = TEXT['HEADER']+'\n'+(public/'brief.md').read_text()+'\ncheckpoint.json\n'+(public/'checkpoint.json').read_text()
    exp = base+TEXT['EXP']
    turns = trace['turns']
    assert 1 <= len(turns) <= 2
    status = info['status']
    assert status in ['ok','timeout','error','invalid','malformed','refused','exhausted']
    counts = collections.Counter()
    explore_exit = ''
    for idx,t in enumerate(turns):
        key = ('explore','submit')[idx]
        assert t['stage'] == key and read(raw/(key+'.event.json')) == t
        p = raw/(key+'.prompt.txt')
        assert sha(p) == t['prompt_hash']
        if idx == 0:
            assert p.read_text() == exp
        else:
            obs = read(raw/'observed.json')
            explore_exit = obs['exit']
            seen = (obs['stdout'][:4500]+'\nExit '+str(obs['exit'])+'\n'+
                    obs['stderr'].replace(str(ROOT),'[local]')[-850:])
            assert p.read_text() == base+TEXT['SUB']+'\nYour script\n'+code+'\nYour observed output\n'+seen
        ev = t['events']
        assert not any(x['type']=='unexpected' for x in ev)
        counts['reconnects'] += sum('Reconnecting' in x.get('issue','') for x in ev)
        counts['throttles'] += sum('429 Too Many Requests' in x.get('issue','') for x in ev)
        if not t['usage']:
            assert status in ('timeout','error')
            continue
        assert t['exit'] == 0 and sum(x['type']=='turn.completed' for x in ev)==1
        out = [x['output'] for x in ev if x['type']=='message']
        assert len(out) == 1
        answer = json.loads(out[0])
        if idx == 0:
            code = answer['python']
            assert code == (raw/'explore.py').read_text()
        else:
            assert answer['model_py'] == (raw/'model.py').read_text()
            assert answer['notebook_update'] == read(raw/'notebook_update.json')
        counts.update(t['usage'])
        counts['completed'] += 1
    for out, k in [('input_tokens','input_tokens'),('cached_tokens','cached_input_tokens'),('output_tokens','output_tokens')]:
        assert info[out] == counts[k]
    assert 0 <= counts['cached_input_tokens'] <= counts['input_tokens']
    if status == 'ok':
        assert counts['completed'] == 2 and info['explorations'] == 1
    i,c,o = STUDY['reference_rates'][j['model']]
    ref = ((info['input_tokens']-info['cached_tokens'])*i+info['cached_tokens']*c+info['output_tokens']*o)/1e6
    return dict(index=launch['index'],started=launch['started'],finished=trace['finished'],
        job_id=job,task=task,stage=phase,role=j['role'],model=j['model'],effort=j['effort'],
        draw=j['rep'],sender=j['sender'] or '',arm=j['arm'],state_sha256=j['checkpoint'],
        message_sha256=digest(j['message']) if j['sender'] else '',
        explore_prompt_sha256=turns[0]['prompt_hash'],trace_sha256=sha(raw/'trace.json'),
        status=status,explore_exit=explore_exit,completed_turns=counts['completed'],
        reconnects=counts['reconnects'],throttles=counts['throttles'],seconds=info['seconds'],
        input_tokens=info['input_tokens'],cached_tokens=info['cached_tokens'],
        output_tokens=info['output_tokens'],reasoning_tokens=counts['reasoning_output_tokens'],
        reference_units=ref)


def evaluate(row, src, target, result, obs, kit_hash, previous=None):
    raw = target/'raw'/row['job_id']
    y_train,y_val,y_test,mu = obs[1][1],obs[2][1],obs[3][1],obs[3][2]
    ok = row['status'] == 'ok'
    model = ''
    notebook = {'log_entry':row['status'],'findings':[]}
    if ok:
        p = raw/'grade/predictions.npz'
        assert read(raw/'grade/receipt.json') == dict(data=kit_hash,model=sha(raw/'model.py'),predictions=sha(p))
        with np.load(p,allow_pickle=False) as predictions:
            val,test = predictions['val'],predictions['test']
        model = (raw/'model.py').read_text()
        notebook = read(raw/'notebook_update.json')
    else:
        val = np.full_like(y_val,y_train.mean())
        test = np.full_like(y_test,y_train.mean())
    base = mse(y_test, np.full_like(y_test,y_train.mean()))
    test_mse = mse(y_test,test)
    current = dict(risk=mse(mu,test),test_mse=test_mse,val_mse=mse(y_val,val),
                   U=(base-test_mse)/(base-3/7))
    for k,v in current.items():
        close(v,result['outcome'][k])
    assert result['outcome']['fallback'] == (not ok)
    state = result['state']
    close(current['val_mse'],state['validation_mse'])
    assert state['status'] == row['status'] and state['model'] == model and state['notebook'] == notebook
    retain = previous is not None and previous['status']=='ok' and (
        not ok or previous['val_mse'] <= current['val_mse'])
    row.update({('attempt_'+k):v for k,v in current.items()})
    row.update({k:(previous[k] if retain else v) for k,v in current.items()})
    row.update(retained=int(retain),model_sha256=sha(raw/'model.py') if (raw/'model.py').exists() else '',
               prediction_sha256=sha(p) if ok else '',notebook_sha256=digest(notebook))
    return val


def packet_rows(task, initial, obs, terms, predictions):
    info = STUDY['message_review']
    expected,rows = {},[]
    for sender in SENDERS:
        findings = initial[sender]['state']['notebook']['findings']
        first = next(f for f in findings if f['status']=='supported')
        msg = {k:first[k] for k in VIEW}
        expected[sender] = msg
        for role in ROLES:
            if sender == role:
                continue
            ident = '/'.join((task,sender,role))
            cols = set(msg['features'])
            notes = initial[role]['state']['notebook']['findings']
            supported = [x for x in notes if x['status']=='supported' and x['form']==msg['form']]
            matches = [x for x in supported if cols and cols <= set(x['features'])]
            exact = [x for x in matches if set(x['features'])==cols]
            extra = info['features'].get(ident,info['methods'].get(ident,''))
            projected = ''
            if msg['form']=='method':
                assert not cols and extra
                label = 'same method' if role=='generalist' else 'different method claim'
                truth_label = 'method'
            else:
                assert cols and msg['form'] in ('square','linear','interaction')
                if exact:
                    label = 'same feature set'
                elif matches:
                    label = 'bundled in note'
                elif ident == 'dev_02/interaction/black-box':
                    label = 'screened in code'
                else:
                    assert extra
                    label = 'explicit in code'
                related = [t for t in terms if cols <= set(t['feature_names'])]
                assert len(related)==1
                truth_label = related[0]['type']
                feature = np.prod(obs[2][0][:,[int(q[1:])-1 for q in sorted(cols)]],axis=1)
                if msg['form']=='square':
                    feature = feature**2
                projected = float(np.corrcoef(feature,predictions[role])[0,1])
            rows.append(dict(task=task,sender=sender,role=role,message_sha256=digest(msg),
                        form=msg['form'],features=' '.join(sorted(cols)),sent_claim=msg['claim'],
                        sent_evidence=msg['evidence'],recipient_claim=' | '.join(x['claim'] for x in matches),
                        classification=label,review=extra,generator_component=truth_label,
                        validation_feature_correlation=projected))
    assert len(set(map(digest,expected.values()))) == 2
    return expected,rows


def crosscheck(paired, results):
    # Recompute the task-level aggregation without calling the bank's combiner.
    groups = collections.defaultdict(dict)
    for r in results:
        g = groups[r['role'],r['model'],r['effort'],r['draw']]
        assert r['sender'] not in g
        g[r['sender']] = r
    expected = {(c['recipient'],c['model'],c['effort'],c['rep'],c['donor']):c
                for c in paired['contrasts']}
    assert len(expected)==len(paired['contrasts'])==64 and len(groups)==40
    actual = collections.defaultdict(dict)
    for (role,m,e,draw),arms in groups.items():
        b = arms['']
        differences = []
        for sender,tr in arms.items():
            if not sender:
                continue
            stored = expected.pop((role,m,e,draw,sender))
            assert stored['packet']==tr['message_sha256']
            assert stored['silent_failed']==(b['status']!='ok') and stored['message_failed']==(tr['status']!='ok')
            close(stored['next_gain'],b['attempt_risk']-tr['attempt_risk'])
            gain = b['risk']-tr['risk']
            close(stored['gain'],gain)
            differences.append(gain)
        actual[m,e][role,draw] = len(differences),b['risk'],math.fsum(differences)/len(differences)
    assert len(paired['settings'])==4 and not expected
    for s in paired['settings']:
        cells = actual.pop((s['model'],s['effort']))
        close(s['mean_gain'],math.fsum(v[2] for v in cells.values())/10)
        for item in s['role_draws']:
            n,base,gain = cells.pop((item['role'],item['rep']))
            assert item['eligible']==n
            close(item['control_risk'],base)
            close(item['gain'],gain)
        assert not cells
    assert not actual


def collect(task, initial_only=False):
    name = DESIGN['name']+'-'+task
    a = inspect_archive(DESIGN['tasks'][task]['origin'],task,'prefix',None)
    b = inspect_archive(name+'-forks',task,'forks',a.name)
    obs,terms = truth(task,(a,b))
    start = read(b/'responses.json')
    assert set(start)==set(ROLES)
    first,predictions = {},{}
    kit = sha(a/'grader/data.npz')
    for j in read(a/'assignments.json'):
        assert j['state'] == j['message'] == j['sender'] == None
        assert j['model']==MODELS[1] and j['effort']=='medium' and j['arm']=='prefix' and j['rep']==0
        who = j['role']
        assert who not in first
        row = check_execution(task,'prefix',a,j,b,start[who])
        predictions[who] = evaluate(row,a,b,start[who],obs,kit)
        first[who] = row
    packets,rows = packet_rows(task,start,obs,terms,predictions)
    required = {(r,s,m,e,k) for r,s,m,e,k in itertools.product(ROLES,(None,)+SENDERS,MODELS,EFFORTS,(0,1)) if r!=s}
    jobs = read(b/'assignments.json')
    assert len(jobs)==len(required)==104
    for j in jobs:
        sender,recipient = j['sender'],j['role']
        required.remove((recipient,sender,j['model'],j['effort'],j['rep']))
        assert j['state']==start[recipient]['state'] and j['message']==packets.get(sender)
        assert (j['arm']=='silent') == (sender is None)
    assert not required
    if initial_only:
        return list(first.values()),rows
    c = inspect_archive(name+'-report',task,'report',b.name)
    replies = read(c/'responses.json')
    assert {j['id'] for j in jobs} == set(replies)
    kit = sha(b/'grader/data.npz')
    results = []
    for j in jobs:
        reply = replies[j['id']]
        row = check_execution(task,'forks',b,j,c,reply)
        evaluate(row,b,c,reply,obs,kit,first[j['role']])
        results.append(row)
    crosscheck(read(c/'paired.json'),results)
    return list(first.values())+results,rows


def csv_text(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def audit_all():
    records,edges = [],[]
    for task in DESIGN['tasks']:
        jobs,packets = collect(task)
        records.extend(jobs)
        edges.extend(packets)
    ids = [r['job_id'] for r in records]
    assert len(ids)==len(set(ids))==327 and len(edges)==24
    assert collections.Counter(ids) == collections.Counter(p.parent.name for p in HOME.glob('dev_*-returns/*/usage.json'))
    assert collections.Counter(ids) == collections.Counter(p.parent.name for p in HOME.glob('dev_*-returns/*/launch.json'))
    # A role's first-turn inputs should repeat exactly across settings/repeats.
    units = collections.defaultdict(set)
    for r in records:
        key = (r['task'],r['role'],r['stage'],r['sender'])
        units[key].add(r['explore_prompt_sha256'])
    # Prefix input is identical across tasks for a role. Only the numerical
    # operator knows what rows it will expose to the exploratory script.
    assert len(units)==54 and all(len(v)==1 for v in units.values())
    assert len({next(iter(v)) for k,v in units.items() if k[2]=='forks'})==39
    assert len({next(iter(v)) for k,v in units.items() if k[2]=='prefix'})==5
    for stage,expected in [('prefix',15),('forks',312)]:
        seen = {}
        for g in HOME.glob(stage+'-gate-*.json'):
            gate = read(g)
            lo,hi = map(int,g.stem.split('-')[-2:])
            assert 0 <= gate['weekly_percent'] < 20 and gate['total']==expected
            assert 0<=dt.datetime.fromisoformat(gate['launch']).timestamp()-gate['checked_at']<150
            assert 1<=hi-lo==len(gate['assignment_ids'])<=30
            for i,job in enumerate(gate['assignment_ids'],lo):
                assert i not in seen
                seen[i]=job
        assert len(seen)==expected and seen=={r['index']:r['job_id'] for r in records if r['stage']==stage}
    return {'jobs.csv':csv_text(sorted(records,key=lambda r:(r['stage']!='prefix',r['index']))),
            'packets.csv':csv_text(sorted(edges,key=lambda r:(r['task'],r['sender'],r['role'])))}


if __name__=='__main__':
    assert __debug__
    tables = audit_all()
    for key,contents in tables.items():
        assert (HERE/key).read_bytes()==contents.encode(),key
    print('Verified 9 archives, 15 starts, 312 continuations, 24 packet assignments and 192 matched differences.')
