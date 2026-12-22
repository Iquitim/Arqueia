"""Métodos de previsão. Todos veem só o passado: ``prev[i]`` usa apenas ``y[:i]``."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

from arqueia.familias.tabela import prever as pv

Saida = dict[str, Any]


def ultimo(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    return {"prev": np.concatenate([y[:1], y]), "conta": {"ultimo": float(y[-1])}}


def semana(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    d = int(p["dias"])
    prev = np.concatenate([np.full(min(d, len(y) + 1), y[0]), y[: max(0, len(y) + 1 - d)]])[: len(y) + 1]
    return {"prev": prev, "conta": {"dias": d, "valor": float(y[-d] if len(y) >= d else y[0])}}


def media(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    j, s = int(p["janela"]), np.concatenate([[0.0], np.cumsum(y)])
    i = np.arange(1, len(y) + 1)
    a = np.maximum(0, i - j)
    return {"prev": np.concatenate([y[:1], (s[i] - s[a]) / (i - a)]), "conta": {"janela": j, "valores": y[-j:].tolist()}}


def suave(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    v = p["velocidade"] / 100
    prev = np.empty(len(y) + 1)
    prev[0] = n = float(y[0])
    for i, q in enumerate(y.tolist()):
        n += v * (q - n)
        prev[i + 1] = n
    return {"prev": prev, "conta": {"velocidade": v, "nivel": float(prev[-2]), "ultimo": float(y[-1]), "erro": float(y[-1] - prev[-2])}}


def tendencia(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    v, b = p["velocidade"] / 100, p["embalo"] / 100
    prev = np.empty(len(y) + 1)
    prev[0] = n = float(y[0])
    t = 0.0
    for i, q in enumerate(y.tolist()):
        antes = n
        n = v * q + (1 - v) * (n + t)
        t = b * (n - antes) + (1 - b) * t
        prev[i + 1] = n + t
    return {"prev": prev, "conta": {"velocidade": v, "embalo": b, "nivel": n, "direcao": t}}


def _atras(y: np.ndarray, k: int) -> np.ndarray:
    """Uma linha por período a prever, com os ``k`` valores anteriores, do mais recente ao mais antigo."""
    c = np.concatenate([np.full(k, y[0]), y])
    return np.lib.stride_tricks.sliding_window_view(c, k)[:, ::-1]


def ensinar_autorreg(y: np.ndarray, p: dict[str, Any]) -> Saida:
    k = int(p["atras"])
    x, alvo = _atras(y, k)[k:-1], y[k:]
    m, d = float(y.mean()), float(y.std()) or 1.0
    a = np.column_stack([(x - m) / d, np.ones(len(x))])
    w = np.linalg.solve(a.T @ a + np.diag([1.0] * k + [1e-9]), a.T @ ((alvo - m) / d))
    return {"w": w[:-1], "b": np.float64(m + d * w[-1] - m * w[:-1].sum())}


def autorreg(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    x = _atras(y, int(p["atras"]))
    return {"prev": x @ e["w"] + e["b"], "conta": {"w": e["w"].tolist(), "b": float(e["b"]), "x": x[-1].tolist()}}


def ensinar_floresta(y: np.ndarray, p: dict[str, Any]) -> Saida:
    from sklearn.ensemble import RandomForestRegressor

    from arqueia.familias.tabela.metodos import _arvores

    k = int(p["atras"])
    x = _atras(y, k)[k:-1]
    return _arvores(RandomForestRegressor(int(p["arvores"]), max_depth=6, min_samples_leaf=3, random_state=7).fit(x, y[k:]).estimators_)


def floresta_serie(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    x = _atras(y, int(p["atras"]))
    votos = [a["valor"][pv.folhas(a, x), 0] for a in pv.separar(e)]
    return {"prev": np.mean(votos, 0), "conta": {"votos": [round(float(v[-1]), 4) for v in votos], "x": x[-1].tolist()}}


def provas(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    """O copo enche com erros grandes e seguidos. Só ao transbordar o nível muda. Inspirado na ideia da LEBRE."""
    aquece, rigor = min(14, max(3, len(y) // 4)), float(p["rigor"])
    n = float(y[: min(7, len(y))].mean())
    ruido = float(np.median(np.abs(np.diff(y[: max(aquece, 3)])))) or float(y.std()) or 1.0
    copo, copos, trocas, prev = 0.0, [], [], [n]
    for i in range(len(y)):
        if i < aquece:
            n = float(y[: i + 1].mean())
        else:
            copo = max(0.0, copo + (abs(y[i] - n) / ruido - 1.5) / 1.5)
            if copo >= rigor:
                n = float(y[max(0, i - 2) : i + 1].mean())
                trocas.append(i)
                copo = 0.0
        copos.append(min(1.0, copo / rigor))
        prev.append(n)
    return {"prev": np.array(prev), "copos": copos, "trocas": trocas, "conta": {"nivel": n, "copo": copos[-1], "rigor": rigor, "ruido": ruido}}


def ciclo(y: np.ndarray, d: int, frente: int = 1) -> np.ndarray:
    """A parte que se repete, período a período, aprendida só com os ciclos anteriores."""
    n = len(y)
    parte = np.zeros(n + frente)
    if n < 2 * d:
        return parte
    s = np.concatenate([[0.0], np.cumsum(y)])
    i = np.arange(d, n)
    desvio = np.full(n, np.nan)
    # Compara cada valor com a média do ciclo em volta dele. No fim da série, com a do ciclo que acabou.
    meio = np.minimum(i + d // 2 + 1, n)
    desvio[i] = y[i] - (s[meio] - s[meio - d]) / d
    for j in range(2 * d, n + frente):
        # Só entram desvios já conhecidos no período j: o ciclo em volta deles precisa ter terminado.
        qs = [q for q in range(j - d, d - 1, -d) if q + d // 2 < min(j, n) or q < j - d][:6]
        if qs:
            vs = [desvio[q] if q < n and q + d // 2 < min(j, n) else np.nan for q in qs]
            vs = [v for v in vs if not np.isnan(v)]
            parte[j] = float(np.mean(vs)) if vs else 0.0
    return parte


FAZER: dict[str, Callable[[np.ndarray, dict[str, Any], Saida], Saida]] = {f.__name__: f for f in (ultimo, semana, media, suave, tendencia, autorreg, floresta_serie, provas)}
ENSINAR: dict[str, Callable[[np.ndarray, dict[str, Any]], Saida]] = {"autorreg": ensinar_autorreg, "floresta_serie": ensinar_floresta}


def rodar(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], ensinar: bool = False) -> dict[str, dict[str, Any]]:
    """Passa a série por todas as peças. Com ``ensinar``, as que aprendem guardam o que aprenderam em ``estados``."""
    v: dict[str, dict[str, Any]] = {}
    zero = np.zeros(len(y) + 1)
    for p in pecas:
        i, t, a = p["id"], p["tipo"], p["params"]
        de = v[p["de"][0]] if p["de"] else {"y": y, "volta": zero}
        if t == "ciclo":
            parte = ciclo(de["y"], int(a["dias"]))
            v[i] = {"y": de["y"] - parte[:-1], "volta": de["volta"] + parte, "parte": parte}
        elif t in FAZER:
            if ensinar and t in ENSINAR:
                estados[i] = ENSINAR[t](de["y"], a)
            s = FAZER[t](de["y"], a, estados.get(i, {}))
            v[i] = {**s, "volta": de["volta"], "prev": s["prev"] + de["volta"]}
        elif t == "votacao_serie":
            v[i] = {"prev": np.mean([v[q]["prev"] for q in p["de"]], 0)}
        else:
            v[i] = de
    return v


def futuro(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], h: int) -> np.ndarray:
    """Cada previsão entra como se fosse real para chegar à seguinte."""
    q = y
    for _ in range(h):
        q = np.append(q, rodar(pecas, q, estados)[pecas[-1]["id"]]["prev"][-1])
    return q[len(y) :]
