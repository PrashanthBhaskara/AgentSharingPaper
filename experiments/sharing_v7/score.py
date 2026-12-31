"""Local receipt and scoring audit. Never starts a model or executes responses."""
import csv
import datetime
import io
import math
import sys

from experiments.sharing_v2.dispatch import flags, VERSION
from .design import (HOME,OUT,REG,BANK,SPLITS,SCOUTS,CUT,read,put,sha,digest,
                     validate,schedule,render,payload,response,local_states)
from .bank import BRANCHES, TEST_BRANCHES, RECEIVERS


def csv_text(rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def load(file):
    with file.open(newline='') as f:
        return list(csv.DictReader(f))


def truth_score(key,selected,letter):
    idx='ABCD'.index(letter)
    forecast=key['prob'][idx][selected[idx]]
    y=key['y']
    assert len(y)==len(forecast)==20 and sum(y)==10 and set(y)=={0,1} and all(0<=p<=1 for p in forecast)
    return dict(brier=math.fsum((p-t)**2 for p,t in zip(forecast,y,strict=True))/20,
                accuracy=sum((p>=.5)==t for p,t in zip(forecast,y,strict=True))/20)


def receipt(j,material,lock):
    folder=HOME/'calls'/j['id']
    r,start,raw=[read(folder/f) for f in ('result.json','start.json','response.json')]
    assert r['job']==start['job']==j and start['freeze']==digest(lock)
    assert start['flags']==flags(j) and start['cli']==VERSION
    prompt=render(j,material)
    assert (folder/'prompt.txt').read_text()==prompt and sha(prompt.encode())==start['prompt']
    assert all(r[k]==raw[k] for k in ['messages','events','usage','exit'])
    assert not any(k.startswith('unexpected:') for k in raw['events'])
    assert r['status'] in ('ok','malformed','timeout')
    assert raw['events'].count('turn.completed')==int(bool(raw['usage']))
    if r['status']=='ok':
        assert raw['exit']==0 and len(raw['messages'])==1 and raw['usage']
        assert response(j,material,raw['messages'][0])==r['choice']
    else:
        assert r['choice'] is None
    u=r['usage'] or {}
    assert 0<=u.get('cached_input_tokens',0)<=u.get('input_tokens',0)
    return dict(id=j['id'],position=j['position'],task=j['task'],model=j['model'],effort=j['effort'],
            started=start['start'],finish=r['finish'],status=r['status'],seconds=r['seconds'],
            turns=r['events'].count('turn.completed'),reconnects=sum('Reconnecting' in e for e in r['events']),
            rate_limits=sum('429 Too Many Requests' in e for e in r['events']),
            input_tokens=u.get('input_tokens',0),cached_tokens=u.get('cached_input_tokens',0),
            output_tokens=u.get('output_tokens',0),reasoning_tokens=u.get('reasoning_output_tokens',0),
            prompt_bytes=len(prompt.encode()),prompt_sha256=start['prompt'],response_sha256=sha((folder/'response.json').read_bytes()),
            result_sha256=sha((folder/'result.json').read_bytes())),r['choice']


def gates(split,jobs):
    out=[]
    for stage,group in jobs.items():
        check={}
        for file in (HOME/'gates').glob(stage+'-*.json'):
            g=read(file)
            assert g['stage']==stage and 1<=len(g['ids'])==g['hi']-g['lo']<=48
            if stage=='receive':
                assert g['hi']<=CUT or g['lo']>=CUT
                if (g['lo']>=CUT)!=(split=='test'):
                    continue
            assert 0<=g['weekly_percent']<40
            assert -8<=datetime.datetime.fromisoformat(g['launch']).timestamp()-g['checked_at']<150
            for pos,jid in enumerate(g['ids'],g['lo']):
                assert pos not in check
                check[pos]=jid
            out.append({k:v for k,v in g.items() if k!='ids'})
        assert check=={j['position']:j['id'] for j in group}
    return sorted(out,key=lambda g:g['checked_at'])


def collect(split):
    assert split in SPLITS
    bank={d['task']:d for d in read(BANK)}
    lock=validate('scout')
    assert validate('receive')==lock
    state=read(OUT/'menus.json')
    assert state==read(HOME/'messages.json')==local_states()
    manifest=read(HOME/'messages.lock.json')
    assert manifest['states']==digest(state)
    jobs=dict(scout=schedule('scout'),receive=[j for j in schedule('receive') if j['split']==split])
    check=gates(split,jobs)
    present={p.name for p in (HOME/'calls').iterdir()}
    assert not list((HOME/'calls').glob('*/hold.json'))
    assert {j['id'] for group in jobs.values() for j in group}<=present
    assert present<={j['id'] for j in jobs['scout']+schedule('receive')}
    if split=='test':
        assert len(present)==SCOUTS+RECEIVERS and read(OUT/'fit/seal.json')==read(HOME/'seal.json')
    answers=read(HOME/(split+'.answers.json'))
    sub=[r for r in read(REG) if r['split']==split]
    assert set(answers)=={r['task'] for r in sub}
    for r in sub:
        name=r['task']
        assert digest(answers[name])==r['key'] and digest(bank[name])==r['evidence']
    scouts,receivers=[],[]
    for j in jobs['scout']:
        if j['split']==split:
            data,c=receipt(j,bank[j['task']],lock)
            scouts.append(dict(**data,slot=j['slot'],choice=c or ''))
    for j in jobs['receive']:
        name=j['task']
        m=state[name]
        data,w=receipt(j,m['offers'],lock)
        assert digest(render(j,m['offers']))==manifest['prompts'][j['position']]
        choice=w or 'A'
        index='ABCD'.index(choice)
        deploy='A' if m['offers']['records'][index]['kind']=='R' else choice
        value=truth_score(answers[name],m['selected'],choice)
        assert value==truth_score(answers[name],m['selected'],deploy)
        b=len(payload(m['offers'],j['mask']).encode('ascii'))
        receivers.append(dict(**data,mask=j['mask'],choice=w or '',deploy=deploy,peer_bytes=b,**value))
    assert len(scouts)==4*len(sub)
    assert len(receivers)==len(sub)*len(TEST_BRANCHES if split=='test' else BRANCHES)
    default=[]
    for r in sub:
        name=r['task']
        default.append(dict(task=name,mask='000',deploy='A',peer_bytes=0,
                  **truth_score(answers[name],state[name]['selected'],'A')))
    return {'local.csv':csv_text(default),'scouts.csv':csv_text(scouts),'receivers.csv':csv_text(receivers),
            'answers.json':answers,'lock.json':dict(freeze=lock,menus=digest(state),
                 prompts=digest(manifest['prompts']),gates=check)}


if __name__=='__main__':
    assert __debug__
    if len(sys.argv)!=3 or sys.argv[1] not in ('export','verify') or sys.argv[2] not in SPLITS:
        raise SystemExit('{export,verify} {calibration,test}')
    mode,split=sys.argv[1:]
    if mode=='export' and split=='calibration':
        assert len(list((HOME/'calls').iterdir()))==SCOUTS+CUT
    results=collect(split)
    dest=OUT/split
    if mode=='export':
        dest.mkdir()
        for filename,value in results.items():
            put(dest/filename,value)
    else:
        for filename,value in results.items():
            assert (dest/filename).read_text()==value if isinstance(value,str) else read(dest/filename)==value
    print('Checked',split,'prompts, receipts, usage, choices, labels and scores for',
          len(results['answers.json']),'tasks.')
