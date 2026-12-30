"""Audit the integration commit against every local branch and remote branch tip.

Run from the checkout with Python 3.10+. Add --live to query every configured remote
and include GitHub pull request heads. This reads Git objects and never fetches, checks
out or writes files. Exit 1 means review is needed, including when an object is missing.
A prior merge alone cannot prove the branch's files made it into the active workflow.
"""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
IMPORT = "research/imports/2026-12-28"
# Only these original paths have reviewed exceptions. Require the exact file and mode.
ALTERNATES = {
    "README.md": (
        f"{IMPORT}/upstream-readmes/evaluation-harness.md",
        f"{IMPORT}/upstream-readmes/regime-v1-dataset.md",
    ),
    "harness/evaluate.py": (f"{IMPORT}/upstream-variants/evaluation-harness/harness/evaluate.py",),
    "dataset/__pycache__/generate.cpython-313.pyc": (
        f"{IMPORT}/upstream-variants/main/generate.cpython-313.pyc.bin",
    ),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8", "surrogateescape")


def tips(live):
    refs = ["refs/heads"] if live else ["refs/heads", "refs/remotes"]
    for row in git("for-each-ref", "--format=%(objectname) %(refname) %(symref)", *refs).splitlines():
        sha, name, alias = row.split(" ", 2)
        if not alias:
            yield name, sha
    if live:
        remotes = git("remote").splitlines()
        if not remotes:
            raise ValueError("No configured remotes to check")
        for remote in remotes:
            rows = git("ls-remote", "--refs", remote, "refs/heads/*", "refs/pull/*/head").splitlines()
            if not rows:
                raise ValueError(f"No branches advertised by {remote}")
            for row in rows:
                sha, ref = row.split("\t")
                yield f"{remote}/{ref}", sha


@lru_cache(maxsize=None)
def tree(sha):
    entries = {}
    for record in git("ls-tree", "-r", "-z", sha).split("\0"):
        if record:
            identity, path = record.split("\t", 1)
            entries[path] = identity
    return entries


def compare(target, source):
    archived, unresolved = {}, []
    for path, identity in source.items():
        if target.get(path) == identity:
            continue
        for alternate in ALTERNATES.get(path, ()):
            if target.get(alternate) == identity:
                archived[path] = alternate
                break
        else:
            unresolved.append(path)
    return archived, unresolved


def audit(live):
    head = git("rev-parse", "HEAD").strip()
    target = tree(head)
    print(f"Checking committed tree {head} against {'live' if live else 'local and cached'} refs")
    passed = True
    for name, sha in tips(live):
        result = subprocess.run(["git", "merge-base", "--is-ancestor", sha, head], cwd=ROOT)
        if result.returncode > 1:
            print(
                f"REVIEW {name} {sha} unavailable locally. Fetch the advertised commit and check again."
            )
            passed = False
            continue
        source = tree(sha)
        archived, unresolved = compare(target, source)
        covered = result.returncode == 0 and not unresolved
        passed &= covered
        print(
            f"{'OK' if covered else 'REVIEW'} {name} {sha[:12]} "
            f"active={len(source) - len(archived) - len(unresolved)} archived={len(archived)} "
            f"unresolved={len(unresolved)} ancestor={result.returncode == 0}"
        )
        for path, alternate in archived.items():
            print(f"  {path} -> {alternate}")
        for path in unresolved:
            print(f"  inspect {path}")
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Check GitHub refs via git ls-remote")
    try:
        sys.exit(0 if audit(parser.parse_args().live) else 1)
    except (subprocess.CalledProcessError, ValueError) as error:
        sys.exit(f"Branch inventory incomplete: {error}")
