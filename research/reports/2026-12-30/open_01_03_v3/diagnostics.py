"""Additional descriptive checks from the public CSVs. No worker or hidden labels."""
from pathlib import Path
import csv
import json
import math
import statistics
from collections import Counter, defaultdict

OUT = Path('research/reports/2026-12-30/open_01_03_v3')


def diagnostics():
    with (OUT/'jobs.csv').open(newline='') as f:
        jobs = list(csv.DictReader(f))
    with (OUT/'comparisons.csv').open(newline='') as f:
        pairs = list(csv.DictReader(f))
    scores = json.loads((OUT/'metrics.json').read_text())
    by_id = {j['job_id']:j for j in jobs}
    assert len(jobs)==len(by_id)==len(set(j['trace_sha256'] for j in jobs))==327
    starts = {(j['task'],j['role']):j for j in jobs if j['stage']=='prefix'}
    follows = [j for j in jobs if j['stage']=='forks']
    copied = [j for j in follows if j['model_sha256']==starts[j['task'],j['role']]['model_sha256']]
    silent,shared = set(),set()
    mass = Counter()
    contributions,arms = defaultdict(list),defaultdict(list)
    for j in follows:
        arms[tuple(j[k] for k in ('task','role','sender','model','effort'))].append(j)
    assert len(arms)==156 and all(sorted(j['draw'] for j in xs)==['0','1'] for xs in arms.values())
    for p in pairs:
        s,m = by_id[p['silent_job']],by_id[p['message_job']]
        assert all(s[x]==m[x] for x in ['task','role','draw','model','effort','state_sha256'])
        assert s['sender']=='' and m['sender']==p['sender'] and m['job_id'] not in shared
        silent.add(s['job_id'])
        shared.add(m['job_id'])
        w = float(p['weight'])
        mass[s['job_id']] += w
        delta = float(s['risk'])-float(m['risk'])
        assert math.isclose(delta,float(p['gain']),abs_tol=1.e-12)
        contributions[m['task']].append(w*delta)
    assert len(silent)==120 and len(shared)==192 and not (silent & shared)
    assert all(math.isclose(w,1/120) for w in mass.values())
    task_gains = {k:3*math.fsum(v) for k,v in contributions.items()}
    assert len(task_gains)==3
    avg = statistics.mean(task_gains.values())
    assert math.isclose(avg,scores['primary']['gain'],abs_tol=1.e-12)
    # Descriptive normal-theory reference only. With df = 2 the exact t CDF
    # equals .5 + .5*x/sqrt(x*x+2). A two-sided sign test has a 0.25 floor.
    crit = math.sqrt(2)*.95/math.sqrt(1-.95**2)
    radius = crit*statistics.stdev(task_gains.values())/math.sqrt(3)
    assert all(abs(x)>1.e-10 for x in task_gains.values())
    positives = sum(x>0 for x in task_gains.values())
    sign_p = min(1,2*sum(math.comb(3,k) for k in range(min(positives,3-positives)+1))/8)
    tied = [p for p in pairs if abs(float(p['gain']))<=1.e-10]
    half = [p for p in tied if p['silent_retained']==p['shared_retained']=='1']
    raw = scores['primary']
    result = dict(unique_jobs=len(jobs),unique_model_files=len({j['model_sha256'] for j in jobs}),
          same_code_in_two_draws=sum(r[0]['model_sha256']==r[1]['model_sha256'] for r in arms.values()),
          continuation_code_equal_prefix=dict(Counter(j['model']+'/'+j['effort'] for j in copied)),
          matched_pairs=len(pairs),ties=len(tied),ties_both_keep_prefix=len(half),
          task_gains=task_gains,mean_gain=avg,reference_t_interval=[avg-radius,avg+radius],
          sign_p_two_sided=sign_p,absolute_risk_gain_before_validation=raw['attempt_gain'],
          relative_pct_before_validation=100*raw['attempt_gain']/raw['silent_attempt_risk'],
          unselected_risk_above_one=[j['job_id'] for j in follows if float(j['attempt_risk'])>1.],
          median_new_submission_error={arm:statistics.median(float(by_id[i]['attempt_risk']) for i in sel)
                                       for arm,sel in [('message',shared),('silent',silent)]},
          gain_fraction_excluding_dev_01=raw['leave_one_task_out']['dev_01']/statistics.mean(
                  scores['tasks'][t]['silent_risk'] for t in ('dev_02','dev_03')),
          task_share_of_net_gain={t:v/(3*avg) for t,v in task_gains.items()})
    return result


if __name__=='__main__':
    assert __debug__
    assert diagnostics()==json.loads((OUT/'diagnostics.json').read_text())
    print('Verified independent weights, replay IDs, task uncertainty and selection diagnostics.')
