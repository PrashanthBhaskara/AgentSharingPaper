"""Run from the repository root with python -B -m experiments.sharing_v1."""

import argparse
import json
from pathlib import Path
import random
import sys
import time
import traceback

from threadpoolctl import threadpool_limits
from pilot.evaluator import read_scores

from . import archive
from .analysis import diagnostics, paired, summary, health
from .driver import Driver, MAX_COMPLETION, MAX_REQUEST_BYTES, TIMEOUT_SECONDS
from .legacy import regrade
from .protocol import SUITES, SEED, checkpoint_blocks, plan, teams
from .tasks import ROOT, baselines, create, sha


def pipeline(args, path, config, driver, router):
    d = SUITES[args.suite]
    order = list(d.tasks)
    random.Random(SEED).shuffle(order)
    results, items = [], []
    with (path / "events.jsonl").open("x", buffering=1) as events:

        def log(event, info):
            entry = dict(time=archive.stamp(), task=task, event=event, data=info)
            events.write(json.dumps(entry, allow_nan=False) + "\n")

        for task in order:
            problem = create(task)
            directory = archive.save_task(path, problem)
            if d.kind == "baseline":
                record = dict(task=task, family=problem.family, baselines=baselines(problem))
            elif d.kind == "team":
                record = teams(problem, d, driver, log, router)
            else:
                record = checkpoint_blocks(problem, d, driver, log)
                items.extend(record.pop("judge_items"))
            archive.write(directory / "outcomes.json", record)
            results.append(record)
            print(f"{task} complete. {driver.calls} decisions so far.", flush=True)
    if items:
        random.Random(SEED).shuffle(items)
        archive.write(path / "judge_input.json", dict(items=items))
    archive.write(path / "paired.json", list(paired(results)))
    archive.write(
        path / "summary.json",
        dict(
            scope=config["engine"],
            tasks=len(results),
            order=order,
            health=health(results),
            usage=driver.usage(),
            contrasts=summary(results),
            eligible={r["task"]: r["eligible"] for r in results if "eligible" in r},
        ),
    )


def run(args):
    d = SUITES[args.suite]
    if args.router and d.kind != "team":
        raise ValueError("A frozen router is only used for team sessions")
    if args.engine == "scripted" and any(v is not None for v in (args.model, args.port, args.max_calls)):
        raise ValueError("Use --engine local for a text model")
    design = plan(args.suite, bool(args.router))
    if args.engine == "local":
        if not args.model or not args.port or not 0 < args.port < 65536 or not design["max_calls"]:
            raise ValueError("Local runs need an exact --model, loopback --port and a research suite")
        if not args.max_calls or args.max_calls < design["max_calls"]:
            raise ValueError(f"Explicit --max-calls must cover the planned maximum {design['max_calls']}")
    router = None
    config = dict(
        design,
        seed=SEED,
        engine=args.engine,
        model=args.model,
        port=args.port,
        max_request_bytes=MAX_REQUEST_BYTES,
        max_completion=MAX_COMPLETION,
        socket_timeout=TIMEOUT_SECONDS,
        local_threads=1,
        temperature=0.4,
    )
    if args.router:
        fitted = archive.verified(args.router)
        meta = archive.read(fitted / "manifest.json")
        fitted_cfg = meta["config"]
        if (
            fitted_cfg.get("kind") != "proxy_fit"
            or fitted_cfg["engine"] != args.engine
            or fitted_cfg["model"] != args.model
            or meta["files"] != archive.source_hashes()
            or set(fitted_cfg["training_tasks"]).intersection(d.tasks)
        ):
            raise ValueError("Incompatible extractor, model, source or training split")
        router = archive.read(fitted / "fit.json")["model"]
        config.update(router=args.router, frozen=router)
    path = archive.start(args.id or archive.name_for(args.suite), config)
    print(f"Starting {path.name}", flush=True)
    driver = Driver(design["max_calls"], args.model, args.port)
    wall, cpu = time.monotonic(), time.process_time()
    try:
        with threadpool_limits(limits=1):
            pipeline(args, path, config, driver, router)
        archive.write(
            path / "timing.json",
            dict(wall_seconds=time.monotonic() - wall, controller_cpu_seconds=time.process_time() - cpu),
        )
        archive.finish(path)
    except BaseException:
        archive.write(path / "failure.json", dict(trace=traceback.format_exc(), usage=driver.usage()))
        raise


def fit_run(args):
    source = archive.verified(args.source)
    meta = archive.read(source / "manifest.json")
    config = meta["config"]
    if config.get("suite") not in ("regime", "core"):
        raise ValueError("Use a completed regime or core development run")
    if meta["files"] != archive.source_hashes():
        raise ValueError("Training code changed. Reproduce in the recorded environment.")
    tasks = config["design"]["tasks"]
    records = [archive.read(source / "private" / name / "outcomes.json") for name in tasks]
    ratings = None
    if args.scores:
        ids = [r["pair_id"] for r in archive.read(source / "judge_input.json")["items"]]
        ratings = read_scores(args.scores, ids)
    options = dict(
        kind="judge_fit" if ratings is not None else "proxy_fit",
        engine=config["engine"],
        model=config["model"],
        source=args.source,
        training_tasks=tasks,
        source_checksum=sha((source / "complete.json").read_bytes()),
    )
    path = archive.start(args.id or archive.name_for("fit"), options)
    try:
        if ratings is not None:
            archive.write(path / "ratings.json", ratings)
        with threadpool_limits(limits=1):
            result = diagnostics(records, ratings)
        archive.write(path / "fit.json", result)
        print(json.dumps({k: v for k, v in result.items() if k not in ("model", "rows")}, indent=2))
        archive.finish(path)
    except BaseException:
        archive.write(path / "failure.json", dict(trace=traceback.format_exc()))
        raise


def audit(name):
    path = archive.verified(name)
    config = archive.read(path / "manifest.json")["config"]
    if "suite" in config:
        doc = archive.read(path / "summary.json")
        if doc["usage"]["calls"] > config["max_calls"]:
            raise ValueError("Budget exceeded")
        rows = []
        for task in doc["order"]:
            directory = path / "private" / task
            if create(task).fingerprint() != archive.read(directory / "task.json")["fingerprint"]:
                raise ValueError("Task fingerprint mismatch")
            rows.append(archive.read(directory / "outcomes.json"))
        if (
            sorted(doc["order"]) != sorted(config["design"]["tasks"])
            or doc["health"] != health(rows)
            or doc["contrasts"] != summary(rows)
            or archive.read(path / "paired.json") != list(paired(rows))
        ):
            raise ValueError("Inconsistent splits, pairs or summaries")
    print(f"Verified {name}")


def main():
    if not (ROOT / "agent.md").is_file():
        raise ValueError("Run from the paper repository root")
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("suite", nargs="?", choices=list(SUITES))
    p.add_argument("--learned", action="store_true")
    p = sub.add_parser("run")
    p.add_argument("suite", choices=list(SUITES))
    p.add_argument("--id")
    p.add_argument("--engine", choices=("scripted", "local"), default="scripted")
    p.add_argument("--model")
    p.add_argument("--port", type=int)
    p.add_argument("--max-calls", type=int)
    p.add_argument("--router", help="ID of a compatible frozen fit")
    p = sub.add_parser("fit")
    p.add_argument("source")
    p.add_argument("--id")
    p.add_argument("--scores", type=Path)
    p = sub.add_parser("prepare", help="Export five independent native model.py jobs")
    p.add_argument("task")
    p.add_argument("--id")
    p = sub.add_parser("collect", help="Ingest an externally completed set of native jobs")
    p.add_argument("source")
    p.add_argument("returns", type=Path)
    p.add_argument("--id")
    sub.add_parser("audit").add_argument("source")
    p = sub.add_parser("legacy")
    p.add_argument("pilot_dir", type=Path)
    p.add_argument("task")
    p.add_argument("--id")
    args = cli.parse_args()
    if args.command == "plan":
        for suite in [args.suite] if args.suite else SUITES:
            print(json.dumps(plan(suite, args.learned), sort_keys=True))
    elif args.command == "run":
        run(args)
    elif args.command == "fit":
        fit_run(args)
    elif args.command == "prepare":
        from .native import prepare

        prepare(args.task, args.id)
    elif args.command == "collect":
        from .native import collect

        collect(args.source, args.returns, args.id)
    elif args.command == "legacy":
        data = regrade(args.pilot_dir, args.task)
        path = archive.start(args.id or archive.name_for("legacy"), dict(kind="legacy"))
        archive.write(path / "legacy.json", data)
        archive.finish(path)
    elif args.command == "audit":
        audit(args.source)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileExistsError, FileNotFoundError) as exc:
        sys.exit(str(exc))
