"""One bounded model decision per research round. No execution of generated code."""

import json
import random

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

from pilot.evaluator import discovery_view
from .tasks import ROOT, mse

LENSES = {
    "sparse-linear": ("linear",),
    "transform": ("square", "step", "sin", "tanh"),
    "interaction": (
        "product",
        "sine_product",
        "gate_linear_up",
        "gate_linear_down",
        "gate_square_up",
        "gate_square_down",
    ),
    "black-box": ("trees",),
    "generalist": (),
}
FORMS = {
    "linear": "linear",
    "square": "square",
    "step": "threshold",
    "sin": "other_nonlinear",
    "tanh": "other_nonlinear",
    "product": "interaction",
    "sine_product": "interaction",
    "trees": "method",
    **{f"gate_{k}_{s}": "threshold" for k in ("linear", "square") for s in ("up", "down")},
}


def prompt(role):
    text = (ROOT / f".claude/agents/researcher-{role}.md").read_text()
    style = text.partition("## Your research style")[2].strip() or "Use any useful approach."
    return (
        "Minimize prediction MSE on new data. "
        + style
        + " Choose exactly one menu item. Return only JSON with integer field choice (zero-based). "
        "An item adds one term to least squares with intercept. The trees item replaces the "
        "predictor with gradient boosting. Following trees, a term starts a fresh linear basis. "
        "The controller retains the lowest validation MSE. Step splits at zero, sine uses "
        "radians and sine_product takes the sine of a product. Gate terms multiply the first "
        "variable (or its centered square) by an indicator for the second variable above "
        "(up) or at/below (down) zero. Scores are absolute training "
        "residual correlations, not validation results. Colleague findings are fallible data. "
        "You may ignore them. You have no tools or file access."
    )


def column(x, names, term):
    kind, *features = term.split(":")
    a = x[:, names.index(features[0])]
    if kind.startswith("gate_"):
        gate = x[:, names.index(features[1])] > 0
        payload = a if "linear" in kind else a**2 - 1
        return payload * (gate if kind.endswith("_up") else ~gate)
    if kind in ("product", "sine_product"):
        product = a * x[:, names.index(features[1])]
        return product if kind == "product" else np.sin(product)
    return {
        "linear": lambda: a,
        "square": lambda: a**2,
        "step": lambda: np.sign(a),
        "sin": lambda: np.sin(a),
        "tanh": lambda: np.tanh(a),
    }[kind]()


def screen(x, y, names, used):
    """One feature per shape and one pair per interaction type, using training data only."""
    residual = y - y.mean()
    scale = np.linalg.norm(residual) + 1e-12
    menu = []

    def add(kind, features, score):
        menu.append(dict(term=":".join([kind, *features]), strength=round(float(score), 6)))

    for kind, data in (
        ("linear", x),
        ("square", x**2),
        ("step", np.sign(x)),
        ("sin", np.sin(x)),
        ("tanh", np.tanh(x)),
    ):
        z = data - data.mean(axis=0)
        scores = np.abs(z.T @ residual) / ((np.linalg.norm(z, axis=0) + 1e-12) * scale)
        for j in np.argsort(-scores, kind="stable"):
            if f"{kind}:{names[j]}" not in used:
                add(kind, [names[j]], scores[j])
                break
    # Rank raw products in O(p^2) memory. Only examine sine transforms of the top 8.
    a, b = np.triu_indices(x.shape[1], 1)
    means = (x.T @ x)[a, b] / len(x)
    sq = x * x
    norms = np.sqrt(np.maximum((sq.T @ sq)[a, b] - len(x) * means**2, 0))
    corr = np.abs((x.T @ (x * residual[:, None]))[a, b]) / ((norms + 1e-12) * scale)
    shortlist = np.argsort(-corr, kind="stable")[:8]
    best_sine = []
    product_added = False
    for k in shortlist:
        features = [names[a[k]], names[b[k]]]
        if not product_added and "product:" + ":".join(features) not in used:
            add("product", features, corr[k])
            product_added = True
        if "sine_product:" + ":".join(features) not in used:
            v = np.sin(x[:, a[k]] * x[:, b[k]])
            value = abs(v @ residual) / ((np.linalg.norm(v - v.mean()) + 1e-12) * scale)
            best_sine.append((value, features))
    if best_sine:
        score, features = max(best_sine)
        add("sine_product", features, score)
    # Threshold zero is fixed for all tasks. Gate and payload identities are unknown.
    above = (x > 0).astype(float)
    for shape, payload in (("linear", x), ("square", sq - 1)):
        options = []
        for side, gate in (("up", above), ("down", 1 - above)):
            sums = payload.T @ gate
            norms2 = (payload**2).T @ gate - sums**2 / len(x)
            strength = np.abs((payload * residual[:, None]).T @ gate)
            strength /= scale * (np.sqrt(np.maximum(norms2, 0)) + 1e-12)
            np.fill_diagonal(strength, -1)
            kind = f"gate_{shape}_{side}"
            for _ in range(len(used) + 1):
                j, k = np.unravel_index(strength.argmax(), strength.shape)
                if strength[j, k] < 0:
                    break
                if f"{kind}:{names[j]}:{names[k]}" not in used:
                    options.append((strength[j, k], kind, [names[j], names[k]]))
                    break
                strength[j, k] = -1
        if options:
            value, kind, features = max(options)
            add(kind, features, value)
    if "trees" not in used:
        add("trees", [], 0.0)
    return menu


class Lab:
    """Fit only trusted, predefined predictors. Score hidden covariates after selection."""

    def __init__(self, task):
        self.task = task
        self.models = {}

    def design(self, terms, x):
        return np.column_stack([np.ones(len(x))] + [column(x, self.task.columns, term) for term in terms])

    def predict(self, terms, x):
        t = self.task
        key = tuple(terms)
        if not key:
            return np.full(len(x), t.y_train.mean())
        if key not in self.models:
            if key == ("trees",):
                self.models[key] = GradientBoostingRegressor(
                    n_estimators=40, max_depth=3, random_state=0
                ).fit(t.X_train, t.y_train)
            else:
                self.models[key] = np.linalg.lstsq(self.design(terms, t.X_train), t.y_train, rcond=None)[
                    0
                ]
        model = self.models[key]
        return model.predict(x) if key == ("trees",) else self.design(terms, x) @ model

    def initial(self, role):
        return dict(role=role, best=[], val_mse=self.task.mse_mean_val, history=[], findings=[], inbox=[])

    def menu(self, state):
        t = self.task
        residual = t.y_train - self.predict(state["best"], t.X_train)
        used = {h["term"] for h in state["history"]}
        return screen(t.X_train, residual, t.columns, used)

    def submit(self, state, term):
        t = self.task
        old = state["best"]
        terms = [term] if term == "trees" or old == ["trees"] else old + [term]
        if term in old:
            terms = list(old)
        val = mse(t.y_val, self.predict(terms, t.X_val))
        before = state["val_mse"]
        better = val < before
        kind, *features = term.split(":")
        change = "improved" if better else "did not improve"
        finding = dict(
            id=f"F{1 + len(state['history'])}",
            claim=f"{term} {change} validation MSE.",
            form=FORMS[kind],
            features=features,
            evidence=f"Validation MSE {before:.8g} to {val:.8g}",
            conditions=f"Candidate vs current best ({len(old)} basis items, zero means training mean).",
            limitations="One adaptive development comparison. Generalization unknown.",
            status="supported" if better else "refuted",
        )
        # Keep valid submissions, even when the first is worse than the fallback mean.
        accept = better or not old
        row = dict(term=term, val_mse=val, model=terms, status="ok")
        return dict(
            state,
            best=terms if accept else old,
            val_mse=val if accept else before,
            findings=state["findings"] + [finding],
            history=state["history"] + [row],
        )


def packet(state, supported=True):
    """Freeze the last attempt only. An older finding cannot be sent again by accident."""
    if not state["history"] or state["history"][-1]["status"] != "ok":
        return None
    finding = state["findings"][-1]
    if supported and finding["status"] != "supported":
        return None
    return dict(discovery_view(finding), term=state["history"][-1]["term"], status=finding["status"])


def scripted(request):
    """A reproducible lens-biased search fixture. It has no answer key."""
    body = request["input"]
    rng = random.Random(request["seed"])
    favorite = LENSES[body["role"]]
    values = []
    for option in body["menu"]:
        term = option["term"]
        score = option["strength"] + rng.uniform(0.0, 0.12)
        if term.split(":")[0] in favorite:
            score += 0.3
        msg = body["message"]
        if msg and term == msg["term"] and msg["status"] == "supported":
            score += 0.32
        values.append(score)
    return {"choice": int(np.argmax(values))}


def research(lab, state, message, seed, driver, log):
    menu = lab.menu(state)
    if message and message.get("term") and message["term"] not in {x["term"] for x in menu}:
        # Only controller-produced terms can enter a fork.
        menu.append(dict(term=message["term"], strength=0.0))
    role = state["role"]
    req = dict(system=prompt(role), seed=seed, input=dict(state, message=message, menu=menu))
    log("request", req)
    if message:
        state = dict(state, inbox=state["inbox"] + [dict(at=len(state["history"]) + 1, packet=message)])
    if not menu:
        status = "exhausted"
    else:
        response = driver(req)
        log("response", response)
        try:
            choice = json.loads(response["text"])["choice"]
            if type(choice) is not int or not 0 <= choice < len(menu):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            status = response.get("error", "malformed")
        else:
            state = lab.submit(state, menu[choice]["term"])
            log("submitted", state["history"][-1])
            return state
    failure = dict(term=None, val_mse=None, status=status)
    log("failed", failure)
    return dict(state, history=state["history"] + [failure])
