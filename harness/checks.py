"""Static checks on an agent's model.py before it is executed.

Rules (best-effort; real OS-level sandboxing is a later step):
  * only allowlisted imports (numpy, pandas, scipy, sklearn, stdlib math/utility modules)
  * no file / network / process access: no open/exec/eval/__import__, no pandas/numpy
    readers or writers, no dunder attribute tricks
  * a top-level `class Model` with `fit` and `predict` methods
"""
from __future__ import annotations

import ast
import re

ALLOWED_MODULES = {
    "numpy", "pandas", "scipy", "sklearn",
    "math", "itertools", "functools", "collections", "typing", "warnings", "dataclasses",
    "statistics", "random", "copy", "abc", "enum", "operator", "heapq", "bisect", "numbers",
    "__future__",
}
BANNED_SUBMODULES = ("sklearn.datasets", "scipy.io", "numpy.lib.npyio", "pandas.io", "numpy.ctypeslib")
BANNED_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars",
    "breakpoint", "input", "memoryview", "getattr", "setattr", "delattr", "__builtins__", "__loader__", "__spec__",
}
ALLOWED_DUNDERS = {"__init__", "__name__", "__class__", "__call__", "__repr__"}
BANNED_ATTR = re.compile(
    r"^(read_\w*|load\w*|save\w*|fromfile|tofile|genfromtxt|fetch_\w*|"
    r"to_(csv|pickle|parquet|json|excel|hdf|sql|feather|html|latex|stata|clipboard|xml|markdown|orc))$"
)


class CheckError(Exception):
    pass


def check_source(src: str) -> None:
    """Raise CheckError with a readable message if the submission breaks a rule."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise CheckError(f"SyntaxError: {e}") from None

    errors = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.Import):
            for a in node.names:
                _check_module(a.name, line, errors)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                errors.append(f"line {line}: relative imports are not allowed")
            else:
                _check_module(node.module or "", line, errors)
                for a in node.names:
                    _check_module(f"{node.module}.{a.name}", line, errors, only_banned=True)
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            errors.append(f"line {line}: use of `{node.id}` is not allowed")
        elif isinstance(node, ast.Attribute):
            a = node.attr
            if a.startswith("__") and a.endswith("__") and a not in ALLOWED_DUNDERS:
                errors.append(f"line {line}: access to `{a}` is not allowed")
            elif BANNED_ATTR.match(a):
                errors.append(f"line {line}: file I/O (`.{a}`) is not allowed inside model.py")

    cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Model"]
    if not cls:
        errors.append("model.py must define a top-level `class Model`")
    else:
        methods = {n.name for n in cls[0].body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for m in ("fit", "predict"):
            if m not in methods:
                errors.append(f"class Model is missing method `{m}`")

    if errors:
        raise CheckError("\n".join(errors))


def _check_module(name: str, line, errors, only_banned=False):
    if any(name == b or name.startswith(b + ".") for b in BANNED_SUBMODULES):
        errors.append(f"line {line}: import of `{name}` is not allowed")
    elif not only_banned and name.split(".")[0] not in ALLOWED_MODULES:
        errors.append(f"line {line}: import of `{name}` is not allowed "
                      f"(allowed: {', '.join(sorted(ALLOWED_MODULES - {'__future__'}))})")
