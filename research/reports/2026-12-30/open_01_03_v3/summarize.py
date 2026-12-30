"""Audit the exported tables and recompute all descriptive results. Standard library only.
Run python -B research/reports/2026-12-30/open_01_03_v3/summarize.py
from the repo root. No calls, generated model execution or file writes.
"""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import csv
import io
import itertools
import json
import math
import statistics

OUT = Path('research/reports/2026-12-30/open_01_03_v3')
TASKS = ['dev_01','dev_02','dev_03']
L,A = MODELS = ('gpt-6-luna','gpt-6.3-astra')
EFFORTS = ['low','high']
ROLES = ['black-box','generalist','interaction','sparse-linear','transform']
DONORS = ['transform','interaction']
SETTINGS = [m+'/'+e for m in MODELS for e in EFFORTS]
EPS = 1e-10
MEASURES = ['risk','test_mse','U','attempt_risk']


def mean(xs):
    x = list(xs)
    return math.fsum(x)/len(x)


def rms(xs):
    return math.sqrt(mean(x*x for x in xs))


def signs(values):
    v = list(values)
    return dict(n=len(v),helped=sum(x>EPS for x in v),hurt=sum(x < -EPS for x in v),
                tied=sum(abs(x)<=EPS for x in v))


def subset(rows, **where):
    return [r for r in rows if all(r[k]==v for k,v in where.items())]


def group(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return groups


def resource(rows):
    sums = {k:sum(r[k] for r in rows) for k in ['input_tokens','cached_tokens','output_tokens',
         'reasoning_tokens','completed_turns','reconnects','throttles','retained','reference_units','seconds']}
    return dict(jobs=len(rows),status=dict(Counter(r['status'] for r in rows)),
         failed_explorations=sum(r['explore_exit']!='0' for r in rows),
         median_seconds=statistics.median(r['seconds'] for r in rows),
         average_units=sums['reference_units']/len(rows),
         jobs_with_retry=sum(r['reconnects']>0 for r in rows),**sums)


def read_jobs():
    with (OUT/'jobs.csv').open(newline='') as f:
        jobs = list(csv.DictReader(f))
    for row in jobs:
        for k in ['index','draw','completed_turns','reconnects','throttles','input_tokens',
                  'cached_tokens','output_tokens','reasoning_tokens','retained']:
            row[k] = int(row[k])
        for k in ['seconds','reference_units','risk','test_mse','U','val_mse',
                  'attempt_risk','attempt_test_mse','attempt_U','attempt_val_mse']:
            row[k] = float(row[k])
            assert math.isfinite(row[k])
        row['setting'] = row['model']+'/'+row['effort']
    assert len(jobs)==len({r['job_id'] for r in jobs})==327
    return jobs


def summaries(jobs, packets, old, controlled):
    prefix = {(r['task'],r['role']):r for r in jobs if r['stage']=='prefix'}
    assert len(prefix)==15 and all(v['status']=='ok' for v in prefix.values())
    follow = subset(jobs,stage='forks')
    silent = subset(follow,sender='')
    sent = [r for r in follow if r['sender']]
    assert len(silent)==120 and len(sent)==192 and len(packets)==24
    edge = {(p['task'],p['role'],p['sender']):p for p in packets}
    assert len(edge)==24
    cells = group(follow,('task','role','setting','draw'))
    assert len(cells)==120
    paired,balanced = [],[]
    for (task,role,setting,k),rows in sorted(cells.items()):
        key = dict(task=task,role=role,setting=setting,draw=k)
        arms = {r['sender']:r for r in rows}
        assert len(rows)==len(arms) and set(arms)=={'',*DONORS}-{role}
        base = arms.pop('')
        assert len({r['state_sha256'] for r in rows})==1
        for r in rows:
            prior = prefix[task,role]
            retain = r['status']!='ok' or prior['val_mse']<=r['attempt_val_mse']
            assert r['retained']==int(retain)
            for v in MEASURES[:3]:
                assert r[v] == (prior[v] if retain else r['attempt_'+v])
        for sender,tr in sorted(arms.items()):
            p = edge[task,role,sender]
            assert p['message_sha256']==tr['message_sha256']
            paired.append(dict(**key,sender=sender,classification=p['classification'],
                silent_job=base['job_id'],message_job=tr['job_id'],silent=base['risk'],shared=tr['risk'],
                gain=base['risk']-tr['risk'],attempt_gain=base['attempt_risk']-tr['attempt_risk'],
                noisy_gain=base['test_mse']-tr['test_mse'],utility_gain=tr['U']-base['U'],
                silent_retained=base['retained'],shared_retained=tr['retained'],
                silent_valid=int(base['status']=='ok'),shared_valid=int(tr['status']=='ok')))
        # One vote per recipient per model, effort, task and draw, even if two
        # donors were available. Silence is counted once, not duplicated.
        row = dict(**key,model=base['model'],effort=base['effort'])
        for v in MEASURES:
            row['silent_'+v] = base[v]
            row['shared_'+v] = mean(r[v] for r in arms.values())
        row['gain'] = row['silent_risk']-row['shared_risk']
        balanced.append(row)
    for task,role,setting in itertools.product(TASKS,ROLES,SETTINGS):
        for k in [0,1]:
            assert (task,role,setting,k) in cells
    assert len(balanced)==120 and len(paired)==192

    def report(rs):
        a = {arm+'_'+v:mean(r[arm+'_'+v] for r in rs)
             for arm in ('silent','shared') for v in MEASURES}
        g = a['silent_risk']-a['shared_risk']
        return dict(**a,gain=g,relative_pct=100*g/a['silent_risk'],
            attempt_gain=a['silent_attempt_risk']-a['shared_attempt_risk'],
            noisy_gain=a['silent_test_mse']-a['shared_test_mse'],
            utility_gain=a['shared_U']-a['silent_U'],
            midpoint_risk=(a['silent_risk']+a['shared_risk'])/2)

    def aggregate(rs):
        d = report(rs)
        t = {task:report(subset(rs,task=task))['gain'] for task in TASKS}
        assert math.isclose(mean(t.values()),d['gain'],abs_tol=1e-12)
        return dict(**d,task_gain=t,task_signs=signs(t.values()),task_sd=statistics.stdev(t.values()),
                    leave_one_task_out={task:mean(x for name,x in t.items() if name!=task) for task in TASKS},
                    by_draw=[report(subset(rs,draw=k))['gain'] for k in (0,1)])

    primary = aggregate(balanced)
    settings = {s:aggregate(subset(balanced,setting=s)) for s in SETTINGS}
    for s,row in settings.items():
        row.update(usage=resource(subset(follow,setting=s)),
                   controlled_gain=controlled['cells'][s]['mean'])
    tasks = {}
    for name in TASKS:
        task = subset(balanced,task=name)
        diffs = defaultdict(list)
        for (role,setting),rows in group(task,('role','setting')).items():
            assert len(rows)==2
            diffs[setting].append(rows[0]['silent_risk']-rows[1]['silent_risk'])
        noise = rms(d for dd in diffs.values() for d in dd)
        s_noise = {s:rms(dd) for s,dd in diffs.items()}
        starting = {r:prefix[name,r]['risk'] for r in ROLES}
        tasks[name] = dict(**report(task),silent_replay_rms=noise,
              per_setting_rms=s_noise,prefix_risk=starting,
              recipients_above_noise=sum(v>noise for v in starting.values()),
              recipients_above_largest_rms=sum(v>max(s_noise.values()) for v in starting.values()),
              unique_senders=len({p['sender'] for p in packets if p['task']==name}),
              by_draw=[report(subset(task,draw=k))['gain'] for k in (0,1)])
    gate = {'dev_00': dict(silent_replay_rms=old['rms_replay'],
                   recipients_above_noise=sum(r['prefix']>old['rms_replay'] for r in old['checkpoints'].values()),
                   unique_senders=len(old['by_sender']))}
    for name,t in tasks.items():
        gate[name] = {k:t[k] for k in gate['dev_00']}
    for row in gate.values():
        row['passes'] = row['unique_senders']>0 and row['recipients_above_noise']>0

    def differences(rs):
        cells = {s:report(subset(rs,setting=s)) for s in SETTINGS}
        def val(m,e,k='gain'):
            return cells[m+'/'+e][k]
        g = {m:val(m,'high')-val(m,'low') for m in MODELS}
        return dict(astra_minus_luna_gain=mean(val(A,e)-val(L,e) for e in EFFORTS),
             high_minus_low_gain=mean(g.values()),effort_gain_by_model=g,
             interaction_gain=g[A]-g[L],
             astra_error_advantage=mean(val(L,e,'midpoint_risk')-val(A,e,'midpoint_risk') for e in EFFORTS),
             high_effort_error_advantage={m:val(m,'low','midpoint_risk')-val(m,'high','midpoint_risk') for m in MODELS})

    def packet_summary(pairs):
        diffs = group(pairs,('task','role','sender','setting'))
        assert all(len(p)==2 for p in diffs.values())
        gr = [mean(r['gain'] for r in pair) for pair in diffs.values()]
        return dict(**signs(r['gain'] for r in pairs),edge_weighted_gain=mean(gr),
                    mean_two_draw_signs=signs(gr),
                    better_both=sum(max(r['shared'] for r in p) < min(r['silent'] for r in p)-EPS for p in diffs.values()),
                    worse_both=sum(min(r['shared'] for r in p) > max(r['silent'] for r in p)+EPS for p in diffs.values()),
                    rms_replay_shared=rms(p[0]['shared']-p[1]['shared'] for p in diffs.values()))

    groups = {k:{v:packet_summary(subset(paired,**{k:v})) for v in sorted({p[k] for p in paired})}
               for k in ['sender','classification','setting','task']}
    # Each of the five roles receives total weight 1/5 in the primary mean.
    # Attribute that weight to the single eligible packet or split it in two.
    for r in paired:
        r['weight'] = (1. if r['role'] in DONORS else .5)/len(balanced)
    assert math.isclose(math.fsum(r['weight'] for r in paired),1.)
    assert math.isclose(math.fsum(r['weight']*r['gain'] for r in paired),primary['gain'],abs_tol=1e-12)
    decomposition = {}
    for key in ('sender','classification','task'):
        decomposition[key] = {}
        for (v,),rs in group(paired,(key,)).items():
            mass = math.fsum(r['weight'] for r in rs)
            total = math.fsum(r['weight']*r['gain'] for r in rs)
            decomposition[key][v] = dict(weight=mass,contribution=total,mean_gain=total/mass)
    for t in TASKS:
        decomposition[t] = {}
        for sender in DONORS:
            rs = subset(paired,task=t,sender=sender)
            mass = math.fsum(r['weight'] for r in rs)
            total = math.fsum(r['weight']*r['gain'] for r in rs)
            decomposition[t][sender] = dict(weight=mass,contribution=total,mean_gain=total/mass)
    unit_effects = [mean(r['gain'] for r in rs) for rs in group(balanced,('task','role','setting')).values()]
    duration = (max(datetime.fromisoformat(r['finished']) for r in jobs)-
                min(datetime.fromisoformat(r['started']) for r in jobs)).total_seconds()
    stats = dict(primary=primary,settings=settings,tasks=tasks,
         model={m:aggregate(subset(balanced,model=m)) for m in MODELS},
         effort={e:aggregate(subset(balanced,effort=e)) for e in EFFORTS},
         roles={r:aggregate(subset(balanced,role=r)) for r in ROLES},
         contrasts=differences(balanced),
         contrasts_by_task={t:differences(subset(balanced,task=t)) for t in TASKS},
         leave_one_role_out={r:report([h for h in balanced if h['role']!=r])['gain'] for r in ROLES},
         contribution=decomposition,
         donors_and_content=groups,packet_comparisons=packet_summary(paired),
         checkpoint_setting_signs=signs(unit_effects),
         silent_rms=rms(pair[0]['silent_risk']-pair[1]['silent_risk'] for pair in
                        group(balanced,('task','role','setting')).values()),
         gate=gate,packet_counts=dict(Counter(p['classification'] for p in packets)),
         usage=dict(all_jobs=resource(jobs),prefix=resource(list(prefix.values())),receivers=resource(follow),
                    silent=resource(silent),shared=resource(sent),elapsed_seconds=duration))
    return stats,paired


def render():
    jobs = read_jobs()
    with (OUT/'packets.csv').open(newline='') as f:
        packets = list(csv.DictReader(f))
    old,controlled = [json.loads((OUT.parent/s/'metrics.json').read_text()) for s in ('dev00_v1','sharing_v2')]
    metrics,pairs = summaries(jobs,packets,old,controlled)
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream,fieldnames=list(pairs[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(pairs)
    return {'metrics.json':json.dumps(metrics,allow_nan=False,sort_keys=True,indent=2)+'\n',
            'comparisons.csv':stream.getvalue()}


if __name__=='__main__':
    assert __debug__
    for path,value in render().items():
        assert (OUT/path).read_bytes()==value.encode(),path
    print('The two tables reproduce the reported metrics and all paired differences.')
