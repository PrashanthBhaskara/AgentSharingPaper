from pathlib import Path
import sys, json, os, subprocess
def protected(cmd, readable, writable, cwd, timeout=50):
    def fmt(name): return json.dumps(str(Path(name).resolve()))
    profile="""(version 1)
(deny default)
(allow process-exec (subpath "/opt/anaconda3/bin"))
(allow process-fork)
(allow file-map-executable)
(allow mach-lookup (global-name "com.apple.dyld"))
(allow system-info)
(allow signal (target self))
(allow sysctl-read)
(allow mach-lookup (global-name "com.apple.system.logger") (global-name "com.apple.system.opendirectoryd.libinfo") (global-name "com.apple.system.coreservices.launchservicesd"))
(allow file-read-metadata)
(allow file-read* (subpath "/opt/anaconda3") (subpath "/usr/lib") (subpath "/usr/share") (literal "/") (subpath "/System/Library") (subpath "/System/Volumes/Preboot/Cryptexes/OS/System/Library") (subpath "/private/preboot/Cryptexes") (subpath "/dev/ignition") (subpath "/usr/libexec") (subpath "/Library/Apple") (subpath "/private/var/db/timezone") (subpath "/private/etc") (literal "/dev/urandom") (literal "/dev/random") (literal "/dev/null"))
(allow file-write* (literal "/dev/null"))
(deny network*)
"""
    for p in readable:
        profile+='(allow file-read* ('+('subpath' if Path(p).is_dir() else 'literal')+' '+fmt(p)+'))\n'
    for p in writable: profile+='(allow file-read* file-write* (subpath '+fmt(p)+'))\n'
    env=dict(PATH="/opt/anaconda3/bin:/usr/bin:/bin",LANG="en_US.UTF-8", HOME="/var/empty",
        OMP_NUM_THREADS="2",MKL_NUM_THREADS="2",VECLIB_MAXIMUM_THREADS="2",NUMEXPR_NUM_THREADS="2",OPENBLAS_NUM_THREADS="2")
    return subprocess.run(["/usr/bin/sandbox-exec","-p",profile,sys.executable,"-I","-B"]+list(map(str,cmd)),
          env=env, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
