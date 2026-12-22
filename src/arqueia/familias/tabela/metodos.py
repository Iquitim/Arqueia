"""Ensino de cada método de tabela. O scikit-learn treina, e o resultado vira números no formato de ``prever.py``."""

from __future__ import annotations

import warnings
from collections.abc import Callable
from typing import Any

import numpy as np
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.naive_bayes import GaussianNB
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from arqueia.erros import ErroArqueia

Estado = dict[str, np.ndarray]
SEMENTE = 7
MAX_VIZINHOS = 8000


def _arvores(ts: list[Any]) -> Estado:
    """Junta as árvores em listas compridas. ``ini`` marca onde cada uma começa."""
    ini = np.cumsum([0, *(t.tree_.node_count for t in ts)])
    junta = lambda f, d: np.concatenate([np.asarray(f(t.tree_)) for t in ts]).astype(d)  # noqa: E731
    return {
        "ini": ini, "esq": junta(lambda t: t.children_left, np.int32), "dir": junta(lambda t: t.children_right, np.int32), "col": junta(lambda t: t.feature, np.int32),
        "corte": junta(lambda t: t.threshold, np.float64), "valor": junta(lambda t: t.value[:, 0, :], np.float64), "n": junta(lambda t: t.n_node_samples, np.int32), "mistura": junta(lambda t: t.impurity, np.float64),
    }


def arvore(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    m = (DecisionTreeClassifier if c else DecisionTreeRegressor)(max_depth=int(p["prof"]), min_samples_leaf=min(int(p["folha"]), max(1, len(x) // 4)), random_state=SEMENTE)
    return _arvores([m.fit(x, y)])


def floresta(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    m = (RandomForestClassifier if c else RandomForestRegressor)(int(p["arvores"]), max_depth=int(p["prof"]), min_samples_leaf=2, max_features="sqrt" if c else 0.6, n_jobs=4 if len(x) > 3000 else 1, random_state=SEMENTE)
    return _arvores(m.fit(x, y).estimators_)


def boosting(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    m = (GradientBoostingClassifier if c else GradientBoostingRegressor)(n_estimators=int(p["rodadas"]), max_depth=int(p["prof"]), learning_rate=p["passo"] / 100, subsample=1.0 if len(x) <= 5000 else 0.3, random_state=SEMENTE)
    m.fit(x, y)
    return {**_arvores(list(m.estimators_.ravel())), "inicio": np.asarray(m._raw_predict_init(x[:1]), float).ravel(), "passo": np.float64(p["passo"] / 100)}


def bayes(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    if not c:
        raise ErroArqueia("Bayes só responde tipos, como sim ou não. Para estimar um número, use outro método.")
    m = GaussianNB(var_smoothing=1e-4).fit(x, y)
    return {"prior": np.log(m.class_prior_), "media": m.theta_, "var": m.var_}


def vizinhos(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    if len(x) > MAX_VIZINHOS:
        i = np.random.default_rng(SEMENTE).choice(len(x), MAX_VIZINHOS, replace=False)
        x, y = x[np.sort(i)], y[np.sort(i)]
    return {"x": x, "y": y, "k": np.int64(min(int(p["k"]), len(x)))}


def linear(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    """Treina na mesma escala e devolve os pesos na medida original, para a fórmula ser legível."""
    m, d = x.mean(0), x.std(0)
    d[d < 1e-12] = 1
    z, freio = (x - m) / d, p["freio"] / 10
    if c:
        r = LogisticRegression(alpha=max(freio, 1e-6), max_iter=2000).fit(z, y)
        w, b = r.coef_.T, r.intercept_
    else:
        r = Ridge(alpha=max(freio, 1e-9)).fit(z, y)
        w, b = r.coef_.reshape(-1, 1), np.atleast_1d(r.intercept_)
    w = w / d[:, None]
    return {"w": w, "b": b - m @ w, "media": m, "desvio": d}


def rede(p: dict[str, Any], x: np.ndarray, y: np.ndarray, c: bool) -> Estado:
    voltas = min(int(p["voltas"]), max(30, 3_000_000 // len(x)))
    pequeno = len(x) < 3000
    op = {"hidden_layer_sizes": (int(p["neuronios"]),) * int(p["camadas"]), "activation": "relu", "solver": "lbfgs" if pequeno else "adam", "alpha": 0.01 if not pequeno else 0.3, "max_iter": voltas, "random_state": SEMENTE}
    my, dy = (0.0, 1.0) if c else (float(y.mean()), float(y.std()) or 1.0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)  # parar nas voltas pedidas é o esperado
        m = MLPClassifier(**op).fit(x, y) if c else MLPRegressor(**op).fit(x, (y - my) / dy)
    e: Estado = {"camadas": np.int64(len(m.coefs_)), "media_y": np.float64(my), "desvio_y": np.float64(dy)}
    for i, (w, b) in enumerate(zip(m.coefs_, m.intercepts_, strict=True)):
        e |= {f"w{i}": w, f"b{i}": b}
    return e


ENSINAR: dict[str, Callable[[dict[str, Any], np.ndarray, np.ndarray, bool], Estado]] = {f.__name__: f for f in (arvore, floresta, boosting, bayes, vizinhos, linear, rede)}
PRECISA_ESCALA = {"vizinhos", "rede"}
