"""Post hoc reference and robustness checks. No model service or supplied predictors."""
from collections import defaultdict
from pathlib import Path
import json
import statistics
import sys

import numpy as np
from scipy.stats import binomtest

from .analyze import get, OUT, paired, SETTINGS, COMPARE, txt
from .design import REG, read, put, build, baseline


def run():
    tasks={row['task']:row for row in get('tasks.csv')}
    packets=defaultdict(list)
    for r in get('packets.csv'):
        packets[r['task']].append(r)
    examples=[]
    for reg in sorted(read(REG),key=lambda v:(v['stratum'],v['task'])):
        name=reg['task']
        a,b=packets[name]
        assert a['side']=='0' and b['side']=='1'
        p=build(reg['index'])
        assert p.fingerprint()==reg['fingerprint']
        t=p.data
        n=len(t.y_train)//2
        # A deterministic reader fits the union of the base terms with all
        # distinct findings it has seen. It always ignores exact duplicates.
        terms=[]
        for text in [a['base_one'],a['base_two'],a['packet'],b['packet']]:
            feature,form=text.split()[:2]
            terms.append(dict(feature=feature,form=form))
        val,test=baseline([t.X_val,t.X_test],t.X_train[n:],t.y_train[n:],terms)
        start=float(tasks[name]['risk'])
        prior=[float(q['term_risk']) if q['term_retained']=='1' else start for q in [a,b]]
        control=statistics.mean(prior)
        accepted=float(np.mean((t.y_val-val)**2))<float(tasks[name]['val'])
        new=float(np.mean((p.mean-test)**2)) if accepted else start
        examples.append(dict(task=name,silent=control,repeat=control,new=new,gain=control-new,
                    validation_kept_new=int(accepted)))
    means={k:statistics.mean(r[k] for r in examples) for k in ['silent','repeat','new']}
    test=paired(np.asarray([r['gain'] for r in examples]).reshape(8,8))
    records=get('matched.csv')
    effects=get('task_effects.csv')
    sign={}
    sensitivity={}
    for c in COMPARE:
        gains=[float(row[c]) for row in effects if abs(float(row[c]))>1e-10]
        sign[c]=float(binomtest(sum(g>0 for g in gains),len(gains)).pvalue)
        sensitivity[c]={m:statistics.mean(float(row[c]) for row in records if row['setting']!=m)
                        for m in SETTINGS}
    usage=read(OUT/'metrics.json')['settings']
    units={}
    for m in SETTINGS:
        inp,cache,out=(200.,10.,1000.) if 'astra' in m else (2.5,.25,12.5)
        u=usage[m]['usage']
        units[m]=((u['input_tokens']-u['cached_tokens'])*inp+u['cached_tokens']*cache+
                 u['output_tokens']*out)/1e6/u['n']
    result=dict(ridge_union=means,ridge_new_vs_repeat=test,sign_tests=sign,
                leaving_one_setting_out=sensitivity,standard_reference_units_per_job=units)
    return {'posthoc.json':json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n',
            'ridge_reference.csv':txt(examples)}


if __name__=='__main__':
    assert __debug__
    data=run()
    if sys.argv[1:]==['export']:
        for k,v in data.items():
            put(OUT/k,v)
    else:
        for k,v in data.items():
            assert (OUT/k).read_text()==v
    print('Checked deterministic term-union reference, sign tests, omitted settings and resource weights.')
