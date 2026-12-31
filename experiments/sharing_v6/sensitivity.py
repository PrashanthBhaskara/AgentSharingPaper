"""Descriptive sensitivity checks. No additional confirmatory tests or policy selection."""
from collections import defaultdict
from statistics import fmean
import sys

from .analyze import (RESULTS, OUT, REG, read, put, load, close, csv_text)


def robustness():
    registry={r['task']:r for r in read(REG)}
    rows=load(RESULTS/'test_tasks.csv')
    menus=read(OUT/'menus.json')
    assert len(rows)==168
    result={}
    def advantage(d,base):
        return float(d[base+'_loss'])-float(d['uncertain_loss'])
    for base in ('always','frozen','mean_only'):
        different=[r for r in rows if r[base]!=r['uncertain']]
        effects=[advantage(r,base) for r in different]
        assert all(advantage(r,base)==0 for r in rows if r[base]==r['uncertain'])
        result[base]=dict(changed=len(different),improved=sum(x>1.e-12 for x in effects),
            harmed=sum(x< -1.e-12 for x in effects),net_gain=sum(effects)/168,
            changed_mean=fmean(effects) if effects else None)
    # Remove each class in turn from both positive and negative roles of the target pair.
    dropped=[]
    for corpus in ('pen','forest'):
        pairs={r['task']:{registry[r['task']][k] for k in ('positive','negative')}
               for r in rows if r['corpus']==corpus}
        for k in sorted(set.union(*pairs.values())):
            keep=[r for r in rows if k not in pairs.get(r['task'],set())]
            diffs={}
            for base in ('always','frozen'):
                diffs[base]=fmean(fmean(advantage(r,base) for r in keep if r['corpus']==c)
                                  for c in ('pen','forest'))
            dropped.append(dict(corpus=corpus,removed_class=k,retained_pairs=len(keep)//4,**diffs))
    # This identity separates the observable two-report interaction from isolated effects.
    interaction=[float(r['loss_10'])+float(r['loss_01'])-float(r['loss_11'])-float(r['loss_00'])
                 for r in rows]
    result['interaction']=dict(mean=fmean(interaction),mean_absolute=fmean(abs(v) for v in interaction))
    flags=defaultdict(list)
    for r in rows:
        parts=menus[r['task']]['offers']
        known=[v['record'] for v in parts[:2]]
        for j,p in enumerate(parts[2:]):
            rec=p['record']
            label='duplicate' if rec in known else ('shifted' if rec['shifted'] else 'matched_new')
            flags[label].append((r,j))
    result['by_evidence']={label:dict(offers=len(v),**{
        b:sum(int(r[b][j]) for r,j in v) for b in ('always','frozen','mean_only','uncertain')})
        for label,v in flags.items()}
    assert sum(r['offers'] for r in result['by_evidence'].values())==336
    return result,csv_text(dropped)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['export'],['verify'])
    for filename,d in zip(('sensitivity.json','leave_class_out.csv'),robustness(),strict=True):
        file=RESULTS/filename
        if sys.argv[1:] == ['export']:
            put(file,d)
        elif isinstance(d,str):
            assert file.read_text()==d
        else:
            close(read(file),d)
    print('Checked differences, class omissions, evidence types and joint interactions.')
