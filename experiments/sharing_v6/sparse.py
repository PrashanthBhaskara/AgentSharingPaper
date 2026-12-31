"""Secondary sparse-contrast and receiver behavior checks. Never alters policy choices."""
from collections import Counter, defaultdict
from itertools import product
from math import fsum, isclose
from statistics import fmean
import sys

from .analyze import OUT, RESULTS, load, read, put, close, csv_text


def sign_p(contrasts):
    """Exact for the reference distribution under independent sign symmetry at zero."""
    nonzero=[v for v in contrasts if v!=0]
    if len(nonzero)>20:
        raise ValueError('Exact diagnostic supports up to 20 nonzero differences')
    observed=fsum(nonzero)
    count=sum(fsum(a*b for a,b in zip(signs,nonzero))>=observed-1.e-14
              for signs in product((-1,1),repeat=len(nonzero)))
    return dict(nonzero=len(nonzero),arrangements=2**len(nonzero),
                one_sided_p=count/(2**len(nonzero)))


def calculate():
    d=load(RESULTS/'test_tasks.csv')
    receivers={(j['task'],j['mask']):j for j in load(OUT/'test/receivers.csv')}
    groups=defaultdict(list)
    changed=[]
    total=Counter()
    target=read(OUT/'menus.json')
    for row in d:
        task=row['task']
        act=row['uncertain']
        before=receivers[task,'11']
        after=receivers[task,act]
        diff=float(before['brier'])-float(after['brier'])
        groups[row['cluster']].append(diff)
        if before['status']!='ok':
            total['invalid_broadcast']+=1
        zero=sum(int(before[k])==0 for k in 'CD')
        total['zero_full_weight']+=zero
        total['ignored_both']+=int(zero==2)
        if act=='11':
            assert diff==0
            continue
        dropped=[i for i,c in enumerate(act) if c=='0']
        withheld_weight=sum(int(before['CD'[i]]) for i in dropped)
        share=withheld_weight/sum(int(before[k]) for k in 'ABCDU')
        menu=target[task]['offers']
        reports=[menu[2+i]['record'] for i in dropped]
        known=[m['record'] for m in menu[:2]]
        changed.append(dict(task=task,cluster=row['cluster'],chosen=act,
            omitted=len(dropped),omitted_shifted=sum(q['shifted'] for q in reports),
            omitted_duplicate=sum(q in known for q in reports),full_weight=share,
            brier_all=before['brier'],brier_chosen=after['brier'],gain=diff))
    assert len(groups)==42 and all(len(g)==4 for g in groups.values())
    means=[fmean(g) for g in groups.values()]
    ref=read(RESULTS/'test_summary.json')['compared_with']['always']
    assert len(changed)==ref['disagree'] and isclose(fmean(means),ref['gain'],abs_tol=1.e-12)
    summary=dict(**total,changed=len(changed),pairs_changed=len({r['cluster'] for r in changed}),
        zero_omitted_weight=sum(r['full_weight']==0 for r in changed),
        mean_omitted_weight=fmean(r['full_weight'] for r in changed) if changed else None,
        reference=sign_p(means))
    return summary,csv_text(changed) if changed else 'task\n'


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    stats,detail=calculate()
    files=(RESULTS/'sparse.json',RESULTS/'changed.csv')
    if sys.argv[1:] == ['export']:
        put(files[0],stats)
        put(files[1],detail)
    else:
        close(read(files[0]),stats)
        assert files[1].read_text()==detail
    print('Checked every action differing from full broadcast and the exact sign reference.')
