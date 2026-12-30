"""Non-destructive checks. All disk fixtures live in unique ignored run directories."""

import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import numpy as np
from threadpoolctl import threadpool_limits
from pilot.evaluator import FEATURES

from . import analysis, archive, grading, native
from .driver import Driver
from .legacy import regrade
from .protocol import (
    SUITES,
    Design,
    checkpoint_blocks,
    digest,
    features,
    plan,
    route,
    schedules,
    team_session,
    POLICIES,
)
from .researcher import Lab, LENSES, packet, research
from .tasks import ROOT, CORE, STRESS, FROZEN, REGIME, create, mse


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.threads = threadpool_limits(limits=1)
        cls.base = archive.location(archive.name_for("checks"))
        cls.base.mkdir(parents=True)
        print("Preserved test fixtures:", cls.base)
        cls.problem = create("S02_0")

    @classmethod
    def tearDownClass(cls):
        cls.threads.restore_original_limits()

    def example(self):
        lab = Lab(self.problem.data)
        start = lab.initial("generalist")
        return lab, start, packet(lab.submit(start, "square:x002"))

    def test_01_counts_and_splits(self):
        self.assertEqual(plan("core")["max_continuations"], 432)
        self.assertEqual(plan("core")["max_calls"], 1392)
        self.assertEqual(plan("regime")["max_continuations"], 312)
        self.assertEqual(plan("team", True)["team_sessions"], 84)
        self.assertEqual(plan("team", True)["max_calls"], 1008)
        for name, d in SUITES.items():
            if d.kind != "team":
                self.assertFalse(set(d.tasks) & set(SUITES["team"].tasks))

    def test_02_examples_valid_and_reproducible(self):
        self.assertEqual((len(CORE), len(STRESS)), (24, 6))
        for name in CORE + STRESS:
            p = create(name)
            self.assertEqual(p.fingerprint(), create(name).fingerprint())
            self.assertEqual(p.score(p.mean)["risk"], 0.0)
            self.assertGreater(p.score(np.zeros_like(p.mean))["risk"], 0.1)
            self.assertAlmostEqual(p.score(np.full_like(p.mean, p.data.y_train.mean()))["U"], 0.0)
        with self.assertRaises(ValueError):
            create("../unknown")

    def test_03_hidden_means(self):
        p = self.problem
        x = p.data.X_test
        np.testing.assert_allclose(p.mean, 2 * x[:, 0] + 3 * x[:, 1] ** 2 + 1.5 * x[:, 2] * x[:, 3])
        p = create("S12_0")
        x, w, flag = p.data.X_test.T
        self.assertTrue(np.all(w[flag == 0] == 0.0))
        np.testing.assert_allclose(p.mean, 2 * x + 3 * (flag * w * w + 1 - flag))
        self.assertAlmostEqual(mse(p.mean, 2 * x + 3 * w * w), 4.5, delta=0.35)
        self.assertEqual(p.data.noise_var, 9.25)

    def test_04_stress_laws(self):
        p = create("S10_0")
        self.assertGreater(np.corrcoef(p.data.X_train[:, :2].T)[0, 1], 0.98)
        self.assertLess(abs(np.corrcoef(p.data.X_test[:, :2].T)[0, 1]), 0.08)
        self.assertEqual(len(create("S09_0").data.y_train), 32)
        p = create("S11_0")
        a, b = p.data.X_test.T[:2]
        np.testing.assert_array_equal(p.mean, 2 * (a + b - 2 * a * b))
        self.assertEqual(create("S07_0").data.noise_var, 0.5)

    def test_05_teammate_banks(self):
        for name in ("main_000", FROZEN, REGIME[0]):
            p = create(name)
            self.assertAlmostEqual(mse(p.data.y_test, p.mean), p.data.noise_var, delta=0.08)
            with self.assertRaises(ValueError):
                p.score(p.mean[:, None])
            with self.assertRaises(ValueError):
                p.score(np.full_like(p.mean, np.nan))

    def test_06_regime_grading(self):
        p = create(FROZEN)

        def f(form, names, status="supported"):
            return dict(form=form, features=names.split(), status=status)

        notes = [f("square", "x061 x084")]
        d = f("threshold", "x080 x061 x069")
        before = grading.grade(p, d, notes, np.zeros_like(p.data.y_val))
        self.assertEqual(before["o_true"], 1)
        self.assertEqual(before["o_known"], 0.25)
        self.assertGreater(before["o_gap_U"], 0)
        self.assertEqual(grading.grade(p, notes[0], [])["o_true"], 0.5)
        self.assertEqual(grading.grade(p, f("method", ""), [])["o_true"], None)
        self.assertEqual(grading.grade(p, f("irrelevant", "x061"), notes)["o_conflict"], 1)
        self.assertEqual(
            grading.grade(p, f("linear", "x069 x075 x079 x090 x098 x048"), [])["o_true"], 4 / 6
        )
        self.assertEqual(len(grading.covered(p, [d])), 2)

    def test_07_candidate_cutoffs(self):
        lab, state, msg = self.example()
        self.assertIsNone(packet(state))
        for n in range(3):
            self.assertEqual(len(schedules("local", [msg] * n)), 1 + n)
        arms = schedules("timing", [msg])
        self.assertEqual((arms["early"][0], arms["late"][0]), (1, 3))
        self.assertEqual(digest(arms["early"][1]), digest(arms["late"][1]))
        self.assertEqual(list(schedules("timing", [])), ["none"])
        old = lab.submit(state, msg["term"])
        self.assertFalse(features(msg, old)["novelty"])
        self.assertTrue(features(msg, state)["novelty"])
        self.assertEqual(schedules("controls", [msg])["claim"][1]["evidence"], "")

    def test_08_replay_and_blinding(self):
        log = []
        d = Design("timing", ["S02_0"], 2, 3, 3)
        r = checkpoint_blocks(self.problem, d, Driver(40), lambda ev, val: log.append((ev, val)))
        self.assertEqual(len(r["blocks"]), 2)
        for block in r["blocks"]:
            self.assertEqual(block["details"]["early"]["packet"], block["details"]["late"]["packet"])
            for trial in block["trials"]:
                self.assertEqual(trial["results"]["none"]["step1"], trial["results"]["late"]["step1"])
        states = [x for ev, x in log if ev == "restore"]
        for b in r["blocks"]:
            self.assertEqual(sum(s["checkpoint"] == b["checkpoint"] for s in states), 6)
        for item in r["judge_items"]:
            self.assertRegex(item["pair_id"], r"^[a-f0-9]{20}$")
            self.assertFalse({"source", "recipient", "oracle", "task", "gain"} & item.keys())
        for ev, val in log:
            if ev == "request":
                for forbidden in ("answer_key", "test_mse", "o_true", "S02_0", "y_val", "X_test"):
                    self.assertNotIn(forbidden, json.dumps(val))

    def test_09_no_self_sends_and_reproducibility(self):
        d = Design("local", [], 1, 1, 3, tuple(LENSES))

        def once():
            return checkpoint_blocks(self.problem, d, Driver(18), lambda *_: None)

        r = once()
        self.assertEqual(digest(r), digest(once()))
        for b in r["blocks"]:
            if b["recipient"] in ("transform", "interaction"):
                self.assertLessEqual(len(b["details"]), 1)
        self.assertEqual(len(r["blocks"]), 5)

    def test_10_failure_fallback_and_budget(self):
        lab, base, _ = self.example()
        failed = research(lab, base, None, 0, lambda _: dict(text='{"choice":true}'), lambda *_: None)
        self.assertEqual(len(base["history"]), 0)
        self.assertEqual(failed["history"][0]["status"], "malformed")
        self.assertFalse(failed["best"])
        self.assertIsNone(packet(failed))
        with self.assertRaises(RuntimeError):
            Driver(0)({})
        d = Design("local", [], 1, 1, 3)
        r = checkpoint_blocks(self.problem, d, lambda _: dict(text="", error="timeout"), lambda *_: None)
        self.assertFalse(list(analysis.paired([r])))
        self.assertEqual(analysis.health([r])["continuations"]["fallback"], 2)
        self.assertEqual(r["blocks"][0]["trials"][0]["results"]["none"]["U"], 0.0)

    def test_11_local_contract_without_network(self):
        lab, base, _ = self.example()

        def respond(body):
            self.assertEqual(body["max_tokens"], 64)
            self.assertEqual(len(body["messages"]), 2)
            self.assertNotIn("tools", body)
            return dict(
                model="unit-model",
                usage=dict(prompt_tokens=22, completion_tokens=5),
                choices=[dict(message=dict(content='{"choice":0}'))],
            )

        driver = Driver(1, "unit-model", transport=respond)
        end = research(lab, base, None, 0, driver, lambda *_: None)
        self.assertEqual(end["history"][0]["status"], "ok")
        self.assertEqual(driver.usage()["completion_tokens"], 5)

        def timeout(_):
            raise TimeoutError

        driver = Driver(1, "unit-model", transport=timeout)
        self.assertEqual(driver(dict(system="", input={}, seed=0))["error"], "timeout")
        self.assertEqual(driver.usage()["unknown_usage"], 1)

    def test_12_team_cost_and_selection(self):
        driver = Driver(84)
        for policy in POLICIES:
            rec = team_session(
                self.problem, Lab(self.problem.data), policy, 0, driver, lambda *_: None, None
            )
            self.assertEqual(rec["communication"] + rec["research"], 12)
            self.assertEqual(min(w["val_mse"] for w in rec["workers"]), rec["outcome"]["val_mse"])
            if policy in ("never", "solo"):
                self.assertEqual(rec["sent"], 0)
        model = dict(columns=["length"], mean=[0], sd=[1], weights=[0], intercept=-1)
        _, state, msg = self.example()
        self.assertFalse(route("learned", 1, msg, state, 4, model))

    def test_12b_equal_work(self):
        result = team_session(
            self.problem, Lab(self.problem.data), "always", 0, Driver(12), lambda *_: None, None, 0
        )
        self.assertEqual(result["research"], 12)
        self.assertEqual(result["communication"], 0)
        self.assertGreater(result["sent"], 0)

    def test_13_holdout_leakage(self):
        records = [
            checkpoint_blocks(create(name), Design("local", [], 1, 1, 3), Driver(10), lambda *_: None)
            for name in ("S02_0", "S02_1", "S03_0", "S04_0", "S05_0")
        ]
        a = analysis.diagnostics(records)
        for r in records:
            if r["family"] == "S02":
                for b in r["blocks"]:
                    b["trials"][0]["results"]["none"]["risk"] += 10
        b = analysis.diagnostics(records)
        for x, y in zip(a["rows"], b["rows"]):
            if x["group"] == "S02":
                self.assertEqual(x["predictions"], y["predictions"])
        self.assertFalse({"o_true", "o_gap_U", "test_mse", "gain"} & set(a["model"]["columns"]))
        self.assertTrue(set(FEATURES) <= set(a["model"]["columns"]))
        with self.assertRaises(ValueError):
            analysis.diagnostics(records[:1])

    def test_14_write_once_and_invalid_ids(self):
        with patch.object(archive, "RUNS", self.base):
            path = archive.start("test-run", dict(kind="fixture"))
            archive.finish(path)
            old = archive.inventory(path)
            with self.assertRaises(FileExistsError):
                archive.start("test-run", {})
            with self.assertRaises(FileExistsError):
                archive.write(path / "manifest.json", {})
            with self.assertRaises(ValueError):
                archive.location("../other")
            self.assertEqual(archive.inventory(archive.verified("test-run")), old)
            archive.write(path / "extra.json", {})
            with self.assertRaises(ValueError):
                archive.verified("test-run")

    def test_15_legacy_predictions(self):
        task = create("main_000")
        root = self.base / "legacy" / "private"
        root.mkdir(parents=True)
        archive.write(root / "run_config.json", dict(task="dataset/main/main_000"))
        pair = dict(recipient="a", fork="b", t_fork=2)
        archive.write(root / "pairs.json", dict(ok=pair, missing=dict(pair, fork="c")))
        for folder, pred in [("agents/a", np.zeros_like(task.mean)), ("forks/b", task.mean)]:
            target = root / folder / "preds"
            target.mkdir(parents=True)
            with (target / "iter_002.npz").open("xb") as f:
                np.savez(f, test=pred)
        before = archive.inventory(root)
        out = regrade(root.parent, "main_000")
        self.assertGreater(out["scored"][0]["gain"], 0.8)
        self.assertEqual(len(out["unavailable"]), 1)
        self.assertEqual(before, archive.inventory(root))

    def test_16_native_round_trip(self):
        with patch.object(archive, "RUNS", self.base):
            native.prepare("S02_0", "prefix")
            submission = ROOT / "harness/examples/mean_model.py"
            for name, dest in [("prefix", "forks"), ("forks", "report")]:
                src = archive.verified(name)
                replies = self.base / (name + "-replies")
                jobs = archive.read(src / "assignments.json")
                self.assertEqual(len(jobs), 5 if name == "prefix" else 18)
                # Execute only the repository's known, inspected training-mean fixture.
                grade = self.base / (name + "-fixture-grade")
                subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        "-B",
                        str(src / "grader/grade_submission.py"),
                        str(submission),
                        str(grade),
                    ],
                    check=True,
                    timeout=45,
                )
                with np.load(src / "grader/data.npz", allow_pickle=False) as data:
                    self.assertEqual(
                        set(data.files), {"columns", "X_train", "y_train", "X_val", "X_test"}
                    )
                for job in jobs:
                    public = src / "jobs" / job["id"]
                    self.assertEqual(
                        {p.name for p in public.iterdir()}, {"brief.md", "train.csv", "checkpoint.json"}
                    )
                    d = replies / job["id"]
                    (d / "grade").mkdir(parents=True)
                    native.copy_bytes(submission, d / "model.py")
                    for file in ("predictions.npz", "receipt.json"):
                        native.copy_bytes(grade / file, d / "grade" / file)
                    archive.write(d / "trace.json", ["scripted fixture for transport only"])
                    archive.write(
                        d / "usage.json",
                        dict(
                            status="ok",
                            model="fixture",
                            job_id=job["id"],
                            input_tokens=0,
                            output_tokens=0,
                            cached_tokens=0,
                            explorations=0,
                            seconds=0,
                            usd=0,
                        ),
                    )
                    f = dict(
                        id="F1",
                        claim="fixture " + job["role"],
                        form="method",
                        features=[],
                        evidence="fixture",
                        conditions="fixture",
                        limitations="fixture",
                        status="supported",
                    )
                    archive.write(d / "notebook_update.json", dict(log_entry="fixture", findings=[f]))
                native.collect(name, replies, dest)
            report = archive.verified("report")
            pairs = archive.read(report / "paired.json")
            self.assertEqual(len(pairs), 13)
            self.assertTrue(all(row["gain"] == 0.0 for row in pairs))


if __name__ == "__main__":
    unittest.main()
