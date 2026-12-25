"""Run an agent's exploration script inside its own workspace.

On macOS the process runs under `sandbox-exec`: no network, no reads or writes
under any `deny_roots` (dataset/, the run directory with other agents'
workspaces and private logs) except the agent's own workspace.
On other platforms, refuse unless `allow_unsandboxed=True`.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

MAX_OUTPUT_CHARS = 4000
TIMEOUT_S = 60


def _profile(ws: Path, deny_roots) -> str:
    lines = ["(version 1)", "(allow default)", "(deny network*)"]
    for r in deny_roots:
        lines.append(f'(deny file-read* file-write* (subpath "{Path(r).resolve()}"))')
    lines.append(f'(allow file-read* file-write* (subpath "{ws}"))')  # last matching rule wins
    return "\n".join(lines)


def truncate(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + f"\n... [{len(text) - limit} characters truncated] ...\n" + text[-half:]


def sandbox_available() -> bool:
    return sys.platform == "darwin" and shutil.which("sandbox-exec") is not None


def run_python(code: str, workspace, deny_roots, timeout=TIMEOUT_S, allow_unsandboxed=False) -> str:
    ws = Path(workspace).resolve()
    script = ws / "_explore.py"
    script.write_text(code)
    cmd = [sys.executable, "-I", str(script)]
    if sandbox_available():
        cmd = ["sandbox-exec", "-p", _profile(ws, deny_roots)] + cmd
    elif not allow_unsandboxed:
        raise RuntimeError("no OS sandbox available; pass allow_unsandboxed=True to run anyway")
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    env.update(MPLBACKEND="Agg", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2",
               VECLIB_MAXIMUM_THREADS="2", PYTHONHASHSEED="0")
    try:
        p = subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"[timeout after {timeout}s]"
    out = p.stdout
    if p.stderr.strip():
        out += ("\n[stderr]\n" if out else "[stderr]\n") + p.stderr
    out = out.strip() or "[no output]"
    if p.returncode != 0:
        out += f"\n[exit code {p.returncode}]"
    return truncate(out)
