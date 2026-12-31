"""One-shot local operator. Requires an external live account monitor for every range."""
import concurrent.futures
from pathlib import Path
import subprocess
import sys
import threading
import time

from experiments.sharing_v2.dispatch import CLI, ENV, VERSION, flags, parse, now, safe_issue
from .design import (NAME, ROOT, HOME, OUT, BANK, CUT, validate, schedule, read, put,
                     render, digest, sha, local_states, response)

LIMIT = 40
MAX_RANGE = 48
STOP = threading.Event()


def call(job,lock,packets,treatment):
    if STOP.is_set():
        return
    p = HOME/'calls'/job['id']
    work = Path('/private/tmp')/NAME/job['id']
    p.mkdir()
    work.mkdir(parents=True,mode=0o700)
    stage = job['stage']
    material = packets[job['task']]
    if stage=='receive':
        material=material['offers']
    text = render(job,material)
    assert len(text.encode())<4000
    if stage=='receive':
        assert digest(text)==treatment['prompts'][job['position']]
    opts = flags(job)
    put(p/'prompt.txt',text)
    put(p/'start.json',dict(job=job,start=now(),prompt=sha(text.encode()),cli=VERSION,flags=opts,
                             freeze=digest(lock)))
    t0 = time.monotonic()
    try:
        proc = subprocess.run([CLI,*opts,'-C',str(work),'--output-schema',str(HOME/(stage+'.schema.json')),'-'],
                      input=text.encode(),env=ENV,cwd=work,capture_output=True,timeout=210)
        result = parse(proc.stdout,proc.returncode)
        if result['status']=='hold':
            result['issue'] = safe_issue(proc.stderr.decode(errors='replace'))
    except subprocess.TimeoutExpired as e:
        result = parse(e.stdout or b'',-1)
        result['status'] = 'timeout'
    result['choice'] = None
    put(p/'response.json',result)
    if result['status']=='hold':
        STOP.set()
        put(p/'hold.json',dict(warning='Check account and provider status before further work.'))
    elif result['status']!='timeout':
        result['status'] = 'malformed'
        try:
            assert len(result['messages'])==1
            result['choice']=response(job,material,result['messages'][0])
            result['status']='ok'
        except Exception as exc:
            result['error'] = type(exc).__name__+' '+safe_issue(str(exc))[:240]
    result.update(job=job,finish=now(),seconds=time.monotonic()-t0)
    put(p/'result.json',result)
    if result['status']!='ok':
        print(job['position'],result['status'],str(result.get('issue',''))[:150],flush=True)


def run(stage,lo,hi,pct,epoch):
    assert __debug__
    assert stage in ('scout','receive')
    lock = validate(stage)
    jobs = schedule(stage)
    assert 0<=lo<hi<=len(jobs) and hi-lo<=MAX_RANGE
    assert 0<=pct<LIMIT and -8<=time.time()-epoch<150
    assert 'Logged in using ChatGPT' in subprocess.check_output([CLI,'login','status'],env=ENV,
        stderr=subprocess.STDOUT,text=True,timeout=12)
    assert VERSION in subprocess.check_output([CLI,'--version'],env=ENV,text=True,timeout=12)
    data = {d["task"]:d for d in read(BANK)}
    treatment = None
    if stage=='receive':
        assert hi<=CUT or lo>=CUT
        if lo>=CUT:
            seal = read(OUT/'fit/seal.json')
            assert seal==read(HOME/'seal.json')
            assert seal['messages']==digest(read(HOME/'messages.json'))
            for file,h in seal['sha256'].items():
                assert sha((ROOT/file).read_bytes())==h
        treatment = read(HOME/'messages.lock.json')
        data = read(HOME/'messages.json')
        assert treatment['states']==digest(data) and data==local_states()
    todo = jobs[lo:hi]
    for j in todo:
        if (HOME/'calls'/j['id']).exists() or (Path('/private/tmp')/NAME/j['id']).exists():
            raise FileExistsError(j['id'])
    gate = dict(stage=stage,lo=lo,hi=hi,weekly_percent=pct,checked_at=epoch,launch=now(),
                ids=[j['id'] for j in todo])
    put(HOME/'gates'/f'{stage}-{lo:04}-{hi:04}.json',gate)

    # The external monitor may authorize another range as the previous one drains.
    # Count pending jobs in the preceding range against a shared ten-job bound.
    def outstanding():
        n = 0
        for j in jobs[max(0,lo-MAX_RANGE):lo]:
            prev = HOME/'calls'/j['id']
            if (prev/'hold.json').exists():
                STOP.set()
            n += int(not (prev/'result.json').exists())
        return n
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futures = []
        for j in todo:
            while not STOP.is_set():
                for f in futures:
                    if f.done():
                        f.result()
                if outstanding()+sum(not f.done() for f in futures)<10:
                    break
                time.sleep(.45)
            if STOP.is_set():
                break
            futures.append(pool.submit(call,j,lock,data,treatment))
            time.sleep(1.15)
        for f in futures:
            f.result()
    if STOP.is_set():
        raise SystemExit('HOLD')
    print(stage,lo,hi,'complete',now(),flush=True)


if __name__=='__main__':
    if len(sys.argv)!=6:
        raise SystemExit('An external live allowance check is required. Stage, lo, hi, weekly percent, UTC epoch.')
    run(sys.argv[1],*map(int,sys.argv[2:]))
