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


def ensinar_boosting(y: np.ndarray, p: dict[str, Any]) -> Saida:
    from arqueia.familias.tabela.metodos import boosting

    k = int(p["atras"])
    return boosting(p, _atras(y, k)[k:-1], y[k:], False)


def boosting_serie(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    x = _atras(y, int(p["atras"]))
    passo = float(e["passo"])
    somas = [passo * a["valor"][pv.folhas(a, x[-1:]), 0][0] for a in pv.separar(e)]
    return {"prev": pv.bruto_boosting(e, x)[:, 0], "conta": {"inicio": float(e["inicio"][0]), "somas": [round(float(v), 6) for v in somas], "x": x[-1].tolist()}}


def _nivel_direcao_ciclo(y: list[float], d: int, a: Any, b: Any, g: Any, f: Any) -> tuple[list[Any], Any, Any, Any]:
    """Holt-Winters aditivo com direção que perde força. Os ajustes podem ser números ou listas, para testar várias de uma vez."""
    prev, soma, nivel = [y[0]], 0.0, y[0]
    for i, q in enumerate(y[:d]):
        soma += q
        nivel = soma / (i + 1)
        prev.append(nivel)
    if len(y) < d:
        return prev, nivel, 0.0, 0.0
    partes: list[Any] = [q - nivel for q in y[:d]]
    direcao: Any = 0.0
    prev[d] = nivel + partes[0]
    for i in range(d, len(y)):
        erro = y[i] - prev[i]
        nivel = nivel + f * direcao + a * erro
        direcao = f * direcao + a * b * erro
        partes[i % d] = partes[i % d] + g * erro
        prev.append(nivel + f * direcao + partes[(i + 1) % d])
    return prev, nivel, f * direcao, partes[len(y) % d]


def ensinar_holtwinters(y: np.ndarray, p: dict[str, Any]) -> Saida:
    """Testa combinações dos quatro ajustes e fica com a que menos errou no estudo."""
    d = int(p["dias"])
    v = np.array(np.meshgrid([0.05, 0.1, 0.2, 0.35, 0.55, 0.8], [0.0, 0.05, 0.15, 0.3], [0.02, 0.08, 0.2, 0.4], [0.9, 0.98])).reshape(4, -1)
    if len(y) < 3 * d:
        return {"v": np.array([0.3, 0.05, 0.1, 0.95])}
    prev = _nivel_direcao_ciclo(y.tolist(), d, *v)[0]
    erro = sum((y[i] - prev[i]) ** 2 for i in range(2 * d, len(y)))
    return {"v": v[:, int(np.argmin(erro))]}


def holtwinters(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    v = [float(q) for q in e["v"]]
    prev, nivel, direcao, parte = _nivel_direcao_ciclo(y.tolist(), int(p["dias"]), *v)
    return {"prev": np.array(prev), "conta": {"nivel": nivel, "direcao": direcao, "parte": parte, "ajustes": v, "dias": int(p["dias"])}}


def _diferenca(y: np.ndarray, p: dict[str, Any]) -> np.ndarray:
    return np.diff(y, prepend=y[0]) if p["diferenca"] else y


def ensinar_arima(y: np.ndarray, p: dict[str, Any]) -> Saida:
    """Hannan-Rissanen: uma autorregressão longa revela os erros, e uma regressão pesa valores e erros juntos."""
    z, k, q = _diferenca(y, p), int(p["atras"]), int(p["erros"])
    m = max(k, q)
    longo = min(max(2 * m, 10), max(m, (len(z) - 1) // 4))

    def ajustar(cols: np.ndarray, alvo: np.ndarray) -> np.ndarray:
        a = np.column_stack([cols, np.ones(len(cols))])
        freio = np.diag([1e-3 * float(np.trace(a.T @ a)) / a.shape[1]] * cols.shape[1] + [1e-9])
        return np.linalg.solve(a.T @ a + freio, a.T @ alvo)

    lz = _atras(z, longo)[:-1]
    w = ajustar(lz[longo:], z[longo:])
    erros = z - lz @ w[:-1] - w[-1]
    erros[:longo] = 0
    cols = np.column_stack([_atras(z, k)[:-1], _atras(np.concatenate([[0.0], erros]), q)[1:-1]]) if q else _atras(z, k)[:-1]
    ini = min(longo + m, len(z) - 1)
    w = ajustar(cols[ini:], z[ini:])
    peso_erros = w[k:-1].copy()
    # Os pesos dos erros precisam se apagar com o tempo. Sem isso, um erro antigo cresceria para sempre.
    if q:
        maior = float(np.abs(np.roots(np.concatenate([[1.0], peso_erros]))).max())
        if maior > 0.95:
            peso_erros *= (0.95 / maior) ** np.arange(1, q + 1)
    return {"w": w[:k], "t": peso_erros, "c": np.float64(w[-1])}


def arima(y: np.ndarray, p: dict[str, Any], e: Saida) -> Saida:
    z, q = _diferenca(y, p), int(p["erros"])
    x = _atras(z, int(p["atras"]))
    t, zs, prev, erros = e["t"].tolist(), z.tolist(), (x @ e["w"] + float(e["c"])).tolist(), [0.0] * (q + 1)
    for i in range(1, len(prev)):  # o primeiro período não tem passado e não conta como erro
        prev[i] += sum(b * v for b, v in zip(t, reversed(erros), strict=False))
        if i < len(zs):
            erros.append(zs[i] - prev[i])
    base = np.concatenate([y[:1], y]) if p["diferenca"] else np.zeros(len(y) + 1)
    saida = np.array(prev) + base
    saida[0] = y[0]
    return {"prev": saida, "conta": {"w": e["w"].tolist(), "x": x[-1].tolist(), "t": t, "erros": erros[::-1][:q], "c": float(e["c"]), "base": float(base[-1]), "diferenca": bool(p["diferenca"])}}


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
    # Só entram desvios já conhecidos em cada período j: o ciclo em volta deles precisa ter terminado.
    j = np.arange(2 * d, n + frente)[:, None]
    q = j - d * np.arange(1, 8)
    pronto = q + d // 2 < np.minimum(j, n)
    vale = (q >= d) & (pronto | (q < j - d))
    vale &= (np.cumsum(vale, 1) <= 6) & pronto & (q < n)
    v = np.where(vale, desvio[np.clip(q, 0, n - 1)], 0.0)
    vale &= ~np.isnan(v)
    parte[2 * d :] = np.where(vale, v, 0.0).sum(1) / np.maximum(1, vale.sum(1))
    return parte


FAZER: dict[str, Callable[[np.ndarray, dict[str, Any], Saida], Saida]] = {f.__name__: f for f in (ultimo, semana, media, suave, tendencia, holtwinters, autorreg, arima, floresta_serie, boosting_serie, provas)}
ENSINAR: dict[str, Callable[[np.ndarray, dict[str, Any]], Saida]] = {"autorreg": ensinar_autorreg, "floresta_serie": ensinar_floresta, "boosting_serie": ensinar_boosting, "holtwinters": ensinar_holtwinters, "arima": ensinar_arima}


def rodar(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], ensinar: bool = False, x: Saida | None = None) -> dict[str, dict[str, Any]]:
    """Passa a série por todas as peças. Com ``ensinar``, as que aprendem guardam o que aprenderam em ``estados``.

    ``x`` traz as outras colunas da série. Só a LEBRE as olha, e sempre com um período de atraso.
    """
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
        elif t == "lebre":
            from arqueia.familias.serie import adaptativa

            s = adaptativa.prever(de["y"], a, x)
            v[i] = {**s, "volta": de["volta"], "prev": s["prev"] + de["volta"]}
        elif t == "votacao_serie":
            v[i] = {"prev": np.mean([v[q]["prev"] for q in p["de"]], 0)}
        else:
            v[i] = de
    return v


def futuro(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], h: int, x: Saida | None = None) -> np.ndarray:
    """Cada previsão entra como se fosse real para chegar à seguinte. As outras colunas param no último valor conhecido."""
    q = y
    if x:
        x = {**x, "valores": np.asarray(x["valores"], np.float64)[: len(y)]}
    for _ in range(h):
        q = np.append(q, rodar(pecas, q, estados, x=x)[pecas[-1]["id"]]["prev"][-1])
    return q[len(y) :]
