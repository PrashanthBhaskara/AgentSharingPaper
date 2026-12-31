"""Exploratory comparisons of all policies, added after the prespecified analysis."""
import itertools
import math
import sys

from statsmodels.stats.multitest import multipletests

from .analyze import ANALYSIS, POLICIES, load, paired, matrix, holm, read, put, close


def all_pairs():
    rows=load(ANALYSIS/'test_tasks.csv')
    assert len(rows)==96 and [int(r['stratum']) for r in rows]==[i//12 for i in range(96)]
    policies=list(POLICIES)
    results={}
    primary=read(ANALYSIS/'test_summary.json')
    for b,a in itertools.combinations(policies,2):
        comp=paired(matrix(float(r[a])-float(r[b]) for r in rows),True)
        comp['relative_pct']=100*comp['gain']/primary['policies'][b]['risk']
        if a=='ridge':
            assert math.isclose(comp['gain'],primary['versus'][b]['gain'],abs_tol=1e-12)
        results[a+'_over_'+b]=comp
    assert len(results)==21
    corrected=holm({k:v['p'] for k,v in results.items()})
    check=multipletests([v['p'] for v in results.values()],method='holm')[1]
    for (key,record),ref in zip(results.items(),check,strict=True):
        assert math.isclose(corrected[key],ref)
        record['exploratory_holm_21']=corrected[key]
    return results


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    file=ANALYSIS/'exploratory_pairs.json'
    results=all_pairs()
    if sys.argv[1:] == ['export']:
        put(file,results)
    else:
        close(read(file),results)
    print('Checked 21 exploratory comparisons with a separate Holm adjustment.')
