"""Operator for a bounded range of frozen, text-only Codex jobs. Never runs generated code."""
import concurrent.futures
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from .design import (RUN, HOME, MODELS, EFFORTS, SCHEMA, BLOCKS, code_hashes, digest,
                     prompt, schedule, sha, read, put)

CLI = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
ENV = {"HOME":str(Path.home()),"PATH":"/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
       "LANG":"en_US.UTF-8","TERM":"dumb","RUST_LOG":"error"}
VERSION = "0.180.0-alpha.5.1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def flags(job):
    assert job["model"] in MODELS and job["effort"] in EFFORTS
    parts = ["-a","never","exec","--ignore-user-config","--skip-git-repo-check","--ephemeral",
             "-s","read-only","--json","-m",job["model"],"-c",'model_provider="openai"',
             "-c",'forced_login_method="chatgpt"',"-c",'model_reasoning_effort="'+job["effort"]+'"',
             "-c",'web_search="disabled"',"-c","model_context_window=32768","-c","project_doc_max_bytes=0"]
    for name in ("shell_tool","shell_snapshot","apps","memories","multi_agent","multi_agent_v2","unified_exec"):
        parts.extend(["--disable",name])
    return parts


def directory(j):
    return HOME/"calls"/j["id"]


def validate():
    lock = read(HOME/"freeze.json")
    assert lock["source"]==code_hashes() and lock["run"]==RUN
    assert digest(schedule())==lock["jobs"]==digest(read(HOME/"schedule.json"))
    assert digest(read(HOME/"answers.schema.json"))==lock["schema"]==digest(SCHEMA)
    assert digest(read(HOME/"registry.json"))==lock["cases"]
    return lock


def get_cases(lock,b):
    name=f"private/{b:03}.json"
    items=read(HOME/name)
    assert digest(items)==lock["blocks"][name]
    return items


def choices(message):
    obj = json.loads(message)
    assert set(obj)==set(SCHEMA["required"])
    out = [obj[k] for k in SCHEMA["required"]]
    assert all(c in list("ABCDE") for c in out)
    return out


def sender_records(jobs):
    packets={}
    for j in jobs[:BLOCKS]:
        d=directory(j)
        result=read(d/"result.json")
        assert result["job"]==j and result["status"]!="hold"
        packets[str(j["b"])]=dict(choice=result["choice"],record=digest(result))
    return packets


def safe_issue(text):
    clean=re.sub(r"(?i)(token|authorization|api[_-]?key|session|bearer|account_id)\s*[:= ]\s*\S+",r"\1 [removed]",str(text))
    return re.sub(r"[\w-]{55,}","[removed]",clean)[-480:]


def parse(stdout, rc):
    events=[]
    messages=[]
    usages=[]
    unexpected=False
    for line in stdout.decode(errors="replace").splitlines():
        try:
            v=json.loads(line)
        except ValueError:
            continue
        kind=v.get("type")
        item=v.get("item",{})
        if kind=="turn.completed":
            usages.append(v["usage"])
            events.append(kind)
        elif kind=="item.completed" and item.get("type")=="agent_message":
            messages.append(item["text"])
            events.append("message")
        elif kind in ("error","turn.failed"):
            events.append(safe_issue(v.get("message",v.get("error"))))
        elif item and item.get("type") not in ("reasoning","agent_message","error","warning"):
            unexpected=True
            events.append("unexpected:"+str(item.get("type")))
        elif kind in ("thread.started","turn.started"):
            events.append(kind)
        elif item.get("type") in ("warning","error"):
            events.append(safe_issue(item.get("message","")))
    result=dict(events=events, messages=messages, usage=usages[0] if len(usages)==1 else None,
                exit=rc, status="hold", choice=None)
    if rc==0 and len(usages)==1 and not unexpected:
        result["status"]="malformed"
        if len(messages)==1:
            try:
                result["choice"]=choices(messages[0])
                result["status"]="ok"
            except (ValueError,KeyError,AssertionError,TypeError):
                pass
    return result


def dispatch(lock,job,packets):
    b=job["b"]
    info=get_cases(lock,b)
    packet=packets[str(b)]["choice"] if job["stage"]=="receiver" else None
    text=prompt(job,info,packet)
    assert len(text.encode())<5600
    target=directory(job)
    work=Path("/private/tmp")/RUN/job["id"]
    target.mkdir()
    work.mkdir(parents=True,mode=0o700)
    opts=flags(job)
    put(target/"input.txt",text)
    start=now()
    put(target/"start.json",dict(start=start,job=job,cli=VERSION,flags=opts,
                                 prompt=sha(text.encode()),freeze=digest(lock)))
    t0=time.monotonic()
    try:
        proc=subprocess.run([CLI,*opts,"-C",str(work),"--output-schema",str(HOME/"answers.schema.json"),"-"],
                        env=ENV,cwd=work,input=text.encode(),capture_output=True,timeout=150)
        result=parse(proc.stdout,proc.returncode)
        if result["status"]=="hold":
            result["issue"]=safe_issue(proc.stderr.decode(errors="replace"))
    except subprocess.TimeoutExpired as e:
        result=parse(e.stdout or b"",-1)
        result["status"]="timeout"
        result["choice"]=None
    result.update(job=job,start=start,finish=now(),seconds=time.monotonic()-t0,prompt=sha(text.encode()))
    put(target/"result.json",result)
    if result["status"]!="ok":
        print(job["position"],result["status"],result["events"][-2:],result.get("issue",""),flush=True)
    return result["status"]


def main(argv):
    assert __debug__
    lock=validate()
    jobs=schedule()
    if argv==["lock-senders"]:
        summary=sender_records(jobs)
        put(HOME/"packets.json",summary)
        print("Sender packets frozen",len(summary),"present",sum(x["choice"] is not None for x in summary.values()))
        return
    if len(argv)!=6:
        raise SystemExit("Requires [start end current_used_percent balance_unchanged included_usage check_epoch] from the external subscription monitor, or lock-senders")
    start,end,pct,stable,ordinary,epoch=map(int,argv)
    assert 0<=start<end<=len(jobs) and end-start<=32 and 0<=pct<10 and stable==ordinary==1
    assert -10<=time.time()-epoch<120
    assert end<=BLOCKS or start>=BLOCKS
    assert "Logged in using ChatGPT" in subprocess.check_output([CLI,"login","status"],env=ENV,stderr=subprocess.STDOUT,text=True,timeout=12)
    assert VERSION in subprocess.check_output([CLI,"--version"],env=ENV,text=True,timeout=12)
    pack={}
    if start>=BLOCKS:
        pack=read(HOME/"packets.json")
        assert sender_records(jobs)==pack
    todo=jobs[start:end]
    assert all(not directory(j).exists() for j in todo)
    put(HOME/f"range-{start:03}-{end:03}.json",dict(start=start,end=end,weekly=pct,
        balance_unchanged=True,ordinary=True,checked=epoch,dispatch=now()))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for offset in range(0,len(todo),8):
            chunk=todo[offset:offset+8]
            results=list(pool.map(lambda j:dispatch(lock,j,pack),chunk))
            print("Completed",start+offset,start+offset+len(chunk),results.count("ok"),"valid",now(),flush=True)
            if "hold" in results:
                raise SystemExit("Check provider before continuing")
if __name__=="__main__":
    main(sys.argv[1:])
