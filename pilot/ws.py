"""Agent-facing commands. Run from inside your workspace directory:

    python pilot/ws.py brief                         # instructions + notebook + history for this iteration
    python pilot/ws.py explore <script.py>           # run an exploration script (sandboxed, limited)
    python pilot/ws.py submit model.py               # score your model (once per iteration)
    python pilot/ws.py notebook notebook_update.json # record findings; ends the iteration
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import Workspace, WorkspaceError  # noqa: E402


def main(argv):
    if not argv or argv[0] not in {"brief", "explore", "submit", "notebook"}:
        print(__doc__)
        return 2
    try:
        w = Workspace(Path.cwd())
        cmd = argv[0]
        if cmd == "brief":
            print(w.brief())
        else:
            if len(argv) != 2:
                raise WorkspaceError(f"usage: ws.py {cmd} <file>")
            if Path(argv[1]).is_absolute() or ".." in Path(argv[1]).parts:
                raise WorkspaceError("give a file name inside your working directory")
            if cmd == "explore":
                print(w.explore(argv[1]))
            elif cmd == "submit":
                print(json.dumps(w.submit(argv[1]), indent=1))
            else:
                w.write_notebook(argv[1])
                print("Notebook saved. Iteration complete.")
    except (WorkspaceError, FileNotFoundError) as e:
        print(f"ERROR: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
