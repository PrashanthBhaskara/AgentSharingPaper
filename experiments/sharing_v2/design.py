"""Controlled, paired information-transfer experiment. No provider code in this module."""
from pathlib import Path
import hashlib
import itertools
import json
import random

import numpy as np
from experiments.sharing_v1.researcher import column

RUN = "sharing-20261230-b48-v1"
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "runs/dhruv_v2"
HOME = BASE / RUN
PLAN = ROOT / "research/plans/2026-12-30/TEST_PLAN_v2.md"
MODELS = ("gpt-6-luna", "gpt-6.3-astra")
EFFORTS = ("low", "high")
MODES = ("fresh", "repeated", "subgroup")
BLOCKS = 48
SEED = 126123017
NAMES = [f"x{i:03}" for i in range(1, 8)]
TEMPLATES = (
    ("linear:2", "tanh:2", "sin:3", "product:2:4", "gate_linear_up:3:2"),
    ("square:3", "gate_square_down:3:2", "gate_square_up:3:2", "square:4", "linear:5"),
    ("product:2:3", "sine_product:2:3", "product:3:4", "sine_product:2:5", "gate_linear_up:3:2"),
    ("gate_linear_up:4:2", "gate_linear_down:4:2", "linear:4", "product:2:4", "linear:5"),
    ("step:2", "tanh:2", "step:3", "square:4", "gate_square_up:5:2"),
    ("sin:4", "sin:3", "tanh:4", "gate_linear_down:3:2", "sine_product:2:4"),
)
LETTERS = "ABCDE"


def put(path, data):
    with path.open("x") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n")


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(d):
    return sha(json.dumps(d, separators=(",", ":"), sort_keys=True, allow_nan=False).encode())


def code_hashes():
    root = Path(__file__).resolve().parent
    return {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in (
        PLAN, root/"design.py", root/"dispatch.py", ROOT/"experiments/sharing_v1/researcher.py")}


def basis(x, options):
    return np.column_stack([column(x, NAMES, t) for t in options])


def screen(x, residual):
    # Two disjoint halves, with signed correlations to the incumbent residual.
    info = []
    for a, b in zip(np.array_split(x, 2), np.array_split(residual, 2)):
        a = a - a.mean(axis=0)
        b = b - b.mean()
        z = (a.T @ b) / np.maximum(1e-12, np.linalg.norm(a, axis=0) * np.linalg.norm(b))
        info.append(z)
    return np.round(np.stack(info, axis=1), 3).tolist()


def case(block, family, mode):
    seed = [SEED, block, family]
    rng = np.random.default_rng(seed + [0])
    options = []
    for i in rng.permutation(5):
        kind, *idx = TEMPLATES[family][i].split(":")
        options.append(":".join([kind] + [NAMES[int(j)-1] for j in idx]))
    i, j = map(int, rng.choice(5, 2, replace=False))
    w = float(rng.uniform(.48, .92))
    weights = np.zeros(5)
    weights[[i,j]] = np.sqrt([w,1-w]) * rng.choice([-1, 1], 2)
    calibration = basis(np.random.default_rng(seed+[1]).normal(size=(4096,7)), options)
    beta = weights / np.maximum(1e-9, calibration.std(axis=0))
    beta /= np.std(calibration @ beta)
    intercept = -float(calibration.mean(axis=0) @ beta)
    noise = float(rng.uniform(.80, 1.45))

    def draw(k, n, restricted=False):
        g = np.random.default_rng(seed+[k])
        x = g.normal(size=(n,7))
        if restricted:
            x[:,1] = np.abs(x[:,1])
        z = basis(x, options)
        signal = z @ beta + intercept
        response = signal + g.normal(scale=noise, size=n)
        # All losses can subtract the fixed 0.7*x001 base from both y and predictions.
        return z, response, signal, sha(x.tobytes() + response.tobytes())

    a = draw(2, 24)
    b = a if mode=="repeated" else draw(3, 120, mode=="subgroup")
    tr, va, te = draw(4, 192), draw(5, 128), draw(6, 4096)
    local, peer = screen(*a[:2]), screen(*b[:2])
    raw = np.empty((3, 6))
    v = np.empty(6)
    for k in range(6):
        if k == 5:
            pred = lambda z: np.zeros(len(z))
        else:
            u = tr[0][:,k]
            co = np.dot(u-u.mean(), tr[1]-tr[1].mean()) / np.sum((u-u.mean())**2)
            off = tr[1].mean() - co*u.mean()
            pred = lambda z: off + co*z[:,k]
        v[k] = np.mean((va[1]-pred(va[0]))**2)
        p = pred(te[0])
        raw[:, k] = [np.mean((te[2]-p)**2), np.mean((te[1]-p)**2), np.mean(p**2)]
    keep = np.where(v < v[5], np.arange(6), 5)
    return dict(key=f"B{block:03d}T{family}", family=family, mode=mode, seed=seed,
                options=options, local=local, peer=peer, beta=beta.tolist(), offset=intercept,
                sigma=noise, sources=[s[3] for s in (a,b,tr,va,te)], val=v.tolist(),
                selected=keep.tolist(), risk=raw[0,keep].tolist(), raw=raw[0].tolist(),
                noisy=raw[1,keep].tolist())


def generate(b):
    rng = random.Random(SEED + 37001*b)
    modes = list(MODES)*2
    rng.shuffle(modes)
    tasks = [case(b,f,mode) for f,mode in enumerate(modes)]
    rng.shuffle(tasks)
    return tasks


def schedule():
    r = random.Random(SEED+319)
    order = list(range(BLOCKS))
    r.shuffle(order)
    senders = [dict(stage="sender", b=b, model=MODELS[0], effort="low", arm="survey", rep=0)
               for b in order]
    tests = []
    # Each pass covers full blocks before moving to the next shuffled group.
    for rep in [0,1]:
        r.shuffle(order)
        for b in order:
            if rep and b % 6 != 5:
                continue
            group = [dict(stage="receiver", b=b, model=m, effort=e, arm=a, rep=rep)
                     for m,e,a in itertools.product(MODELS, EFFORTS, ("silent","share"))]
            r.shuffle(group)
            tests.extend(group)
    jobs = senders + tests
    return [dict(j, id=digest([RUN,j])[:20], position=i) for i,j in enumerate(jobs)]


SCHEMA = dict(type="object", properties={f"q{i+1}":{"type":"string","enum":list(LETTERS)}
                                        for i in range(6)},
              required=[f"q{i+1}" for i in range(6)], additionalProperties=False)
CONTEXT = """Work only from this text. No tools, web, files or discussion. Make six independent choices for unrelated regression tasks. For each choose A-E to minimize new full-population MSE. A fixed baseline is already subtracted. For the chosen term a lab will refit an intercept and one coefficient on separate data and keep it only if validation improves. X variables are independent standard normal in the target population. gate_shape_up/down:a:b is a or (a squared minus one) active only when b is positive/nonpositive, step is sign, sine_product is sine of the product. Each table gives two signed Pearson correlations between that term and the baseline residual on disjoint training halves. Either sign can help. Consider strength, sampling error, stability and population relevance. Return only the six choices as JSON."""
SAMPLES = {"fresh":"independent full population, 60 rows per half",
           "repeated":"same rows as local screen, 12 per half",
           "subgroup":"independent restricted sample x002 > 0, 60 per half"}


def prompt(job, tasks, sender=None):
    donor = job["stage"]=="sender"
    intro = ("As a peer researcher, recommend one term per task using your own sample."
             if donor else "As the final researcher, choose one term per task. Your local full-population screen has 12 rows per half. A peer recommendation, if present, is fallible. Its scores are from the described peer sample.")
    pieces = [CONTEXT, intro]
    for idx, item in enumerate(tasks):
        sample = SAMPLES[item["mode"]]
        rows = item["peer"] if donor else item["local"]
        pieces.append(f"q{idx+1} | peer sample: {sample}")
        for key, term, (x,y) in zip(LETTERS, item["options"], rows):
            pieces.append(f"{key} {term} {x:+.3f} {y:+.3f}")
        if not donor:
            if job["arm"]=="share" and sender is not None:
                key = sender[idx]
                x,y = item["peer"][LETTERS.index(key)]
                pieces.append(f"Peer: {key} {x:+.3f} {y:+.3f}")
            else:
                pieces.append("Peer: no report")
    return "\n".join(pieces)


def prepare():
    home = HOME
    home.mkdir(parents=True, exist_ok=False)
    (home/"calls").mkdir()
    (home/"private").mkdir()
    put(home/"answers.schema.json", SCHEMA)
    jobs = schedule()
    assert len(jobs)==len({j["id"] for j in jobs})==496
    put(home/"schedule.json",jobs)
    registry = []
    hashes = {}
    used = set()
    for b in range(BLOCKS):
        items = generate(b)
        for c in items:
            assert len(set(c["sources"]))==5-(c["mode"]=="repeated")
            assert (c["local"]==c["peer"])==(c["mode"]=="repeated")
            assert not used.intersection(c["sources"])
            used.update(c["sources"])
            assert len(set(c["options"]))==5 and len(c["risk"])==6
            registry.append(dict(case=c["key"],block=b,template=c["family"],mode=c["mode"],
                                 seed=c["seed"],fingerprint=digest(c),train_sha256=c["sources"][2]))
        name = f"private/{b:03}.json"
        put(home/name,items)
        hashes[name] = digest(items)
    assert len(registry)==len({x["fingerprint"] for x in registry})==288
    put(home/"registry.json",registry)
    put(home/"freeze.json",dict(source=code_hashes(),jobs=digest(jobs),cases=digest(registry),
        schema=digest(SCHEMA),blocks=hashes,run=RUN))
    print(f"Frozen {len(jobs)} jobs, {len(registry)} cases, {len(used)} unique data sources")


if __name__=="__main__":
    prepare()
