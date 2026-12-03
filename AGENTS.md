# Project instructions

Read [agent.md](agent.md) before working on this project. It defines the research mission, evidence standards, experiment workflow, and handoff contract. Read [LITERATURE_REVIEW.md](LITERATURE_REVIEW.md) for the project purpose, prior art, company measurements, and proposed methodology.

## Data preservation

- Never delete data under any circumstances.
- Treat raw, downloaded, licensed, cached, intermediate, processed, derived, generated, ignored, untracked, and oversized local files as data.
- Repository cleanup, release preparation, publication packaging, and requests to reduce repository size authorize excluding data from Git or release artifacts, but never authorize deleting local data.
- Never run deletion, cleanup, trash, unlink, overwrite, or destructive Git operations against any file or directory that contains or may contain data.
- Before an operation that could remove or overwrite files, enumerate the exact targets and verify that none are data. If uncertain, treat the files as data and preserve them.
- If data must be moved, copied, archived, or excluded, preserve the original and record its location. If preservation is impossible, stop without changing anything and ask the user.

Create new versioned paths for revised research artifacts. Preserve original inputs, every generated version, failed runs, and checkpoints. Use new isolated snapshots for experiment replay.
