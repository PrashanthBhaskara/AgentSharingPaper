"""Descriptive checks on changes of decision. No model fitting or selection."""
import math
import sys
from collections import Counter
from statistics import fmean as mean

from .analyze import RESULTS,close,matrix,paired
from .bank import OUT,read,put
from .router import FIT,POLICIES
from .score import load,csv_text


def mechanism(r):
    before,after=r['always_deploy'],r['two_stage_deploy']
    if before==after:
        return 'same'
    if before=='A':
        return 'induced'
    if after=='A':
        return 'prevented'
    return 'substituted'


def changes(tasks):
    decisions={d['task']:d for d in load(FIT/'decisions.csv')}
    menus=read(OUT/'menus.json')
    rows=[]
    for r in tasks:
        t=r['task']
        d=decisions[t]
        mask=r['two_stage']
        records=menus[t]['offers']['records']
        before,after=r['always_deploy'],r['two_stage_deploy']
        dropped=before!='A' and mask['BCD'.index(before)]=='0'
        rows.append(dict(task=t,corpus=r['corpus'],cluster=r['cluster'],budget=r['budget'],mask=mask,
             always=before,router=after,repeat=r['deploy_repeat'],wide=r['deploy_wide'],
             always_kind=records['ABCD'.index(before)]['kind'],router_kind=records['ABCD'.index(after)]['kind'],
             changed=mechanism(r),removed_selection=int(dropped),repeat_differs=int(before!=r['deploy_repeat']),
             expected=float(d['expected_'+mask])-float(d['expected_111']),
             realized=float(r['always_loss'])-float(r['two_stage_loss']),
             reports_saved=3-mask.count('1'),bytes_saved=int(r['always_bytes'])-int(r['two_stage_bytes'])))
    return rows


def breakdown(cases):
    if not cases:
        return dict(tasks=0)
    return dict(tasks=len(cases),win=sum(r['realized']>1.e-12 for r in cases),
        loss=sum(r['realized']< -1.e-12 for r in cases),changed=sum(r['changed']!='same' for r in cases),
        removed=sum(r['removed_selection'] for r in cases),repeats_changed=sum(r['repeat_differs'] for r in cases),
        reports_saved=sum(r['reports_saved'] for r in cases),bytes_saved=sum(r['bytes_saved'] for r in cases),
        expected=mean(r['expected'] for r in cases),realized=mean(r['realized'] for r in cases),
        contribution=math.fsum(r['realized'] for r in cases)/168)


def describe():
    tasks=load(RESULTS/'test_tasks.csv')
    cases=changes(tasks)
    assert len(cases)==168
    groups={'all':cases,'changed_mask':[r for r in cases if r['mask']!='111'],
            'same_all_repeat':[r for r in cases if not r['repeat_differs']]}
    for kind in ('same','induced','prevented','substituted'):
        groups[kind]=[r for r in cases if r['changed']==kind]
    for n in range(4):
        groups[f'sent_{n}']=[r for r in cases if r['mask'].count('1')==n]
    by={name:breakdown(rows) for name,rows in groups.items()}
    assert sum(by[k]['tasks'] for k in ('same','induced','prevented','substituted'))==168
    rates={}
    held=load(RESULTS/'test_gains.csv')
    base_rate=read(RESULTS/'calibration_summary.json')['diagnostics']['all']['switch_rate']
    rates['training_switch_rate']=base_rate
    rates['constant_switch_brier']=mean((float(r['switch'])-base_rate)**2 for r in held)
    nonzero=[r for r in held if r['switch']=='1']
    rates['zero_conditional_rmse']=math.sqrt(mean(float(r['gain'])**2 for r in nonzero)) if nonzero else None
    # These checks use the same holdout. Only the prespecified primary sequence can support superiority.
    baseline={}
    for k in POLICIES:
        fn=lambda r:float(r['always_loss'])-float(r[k+'_loss'])
        baseline[k]=paired(matrix(tasks,fn),False)
    estimates={}
    for mask in ('wide','repeat'):
        estimates[mask]=paired(matrix(tasks,lambda r:float(r['loss_'+mask])-float(r['two_stage_loss'])),False)
    total_bytes={k:sum(int(r[k+'_bytes']) for r in tasks) for k in POLICIES}
    for k in POLICIES:
        assert all(0<=int(r[k+'_bytes'])<=int(r['budget']) for r in tasks)
    handoffs=Counter(q['kind'] for r in read(OUT/'menus.json').values() for q in r['offers']['records'][1:])
    return dict(changes=by,all_peer_kinds=dict(handoffs),switch_diagnostics=rates,
                policy_gain_over_always=baseline,router_gain_over_diagnostic=estimates,
                peer_bytes=total_bytes),csv_text(cases)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    summary,rows=describe()
    if sys.argv[1]=='export':
        put(RESULTS/'mechanisms.json',summary)
        put(RESULTS/'changes.csv',rows)
    else:
        close(read(RESULTS/'mechanisms.json'),summary)
        assert (RESULTS/'changes.csv').read_text()==rows
    print('Verified changed decisions and byte use for all 168 held-out tasks.')
