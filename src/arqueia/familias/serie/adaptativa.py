"""A LEBRE de verdade, pelo pacote publicado ``lebre``. Aqui só se entregam os dados e se lê o que ela decidiu.

Cada período é previsto antes de o seu valor ser conhecido. As outras colunas entram com o valor do período anterior,
que é o que se sabe na hora de prever.
"""

from __future__ import annotations

import copy
import hashlib
import threading
from dataclasses import dataclass
from typing import Any

import numpy as np

GUARDADAS = 40  # cabem os passos de uma previsão longa sem perder a série inteira


@dataclass(frozen=True)
class Passada:
    """A LEBRE depois de ver a série até o fim. Nunca muda: seguir adiante parte de uma cópia."""

    chave: Any
    y: np.ndarray
    modelo: Any
    prev: list[float]  # uma por período, e a do próximo no fim
    baixo: list[float]
    alto: list[float]


_guardadas: list[Passada] = []
_trava = threading.Lock()


def entradas(x: dict[str, Any] | None, fora: list[str]) -> tuple[list[str], np.ndarray]:
    """As colunas que ela pode olhar. A LEBRE pede ao menos uma, e uma coluna parada não influencia nada."""
    nomes = [c for c in (x or {}).get("nomes", []) if c not in fora]
    if not x or not nomes:
        return [], np.zeros((1, 1))
    return nomes, np.asarray(x["valores"], np.float64)[:, [x["nomes"].index(c) for c in nomes]]


def _linha(xs: np.ndarray, t: int) -> np.ndarray:
    """O que se sabe antes do período ``t``. Depois do fim, repete o último valor conhecido."""
    return xs[max(0, min(t - 1, len(xs) - 1))]


def correr(y: np.ndarray, xs: np.ndarray, ciclo: int) -> Passada:
    """Percorre a série uma vez. Se já percorreu o começo dela, continua dali."""
    chave = (ciclo, xs.shape, hashlib.sha256(xs.tobytes()).digest())
    with _trava:
        servem = [p for p in _guardadas if p.chave == chave and len(p.y) <= len(y) and np.array_equal(p.y, y[: len(p.y)])]
    base = max(servem, key=lambda p: len(p.y), default=None)
    if base and len(base.y) == len(y):
        return base
    if base:
        m, prev, lo, hi, de = copy.deepcopy(base.modelo), base.prev[:-1], base.baixo[:-1], base.alto[:-1], len(base.y)
    else:
        from lebre import Lebre

        m, prev, lo, hi, de = Lebre(xs.shape[1], season=ciclo if ciclo >= 2 else None), [], [], [], 0
    for t in range(de, len(y)):
        f = m.predict(_linha(xs, t))
        _anotar(f, float(y[t - 1]) if t else float(y[0]), prev, lo, hi)
        m.observe(float(y[t]))
    _anotar(copy.deepcopy(m).predict(_linha(xs, len(y))), float(y[-1]), prev, lo, hi)
    p = Passada(chave, y.copy(), m, prev, lo, hi)
    with _trava:
        _guardadas.append(p)
        del _guardadas[:-GUARDADAS]
    return p


def _anotar(f: Any, antes: float, prev: list[float], lo: list[float], hi: list[float]) -> None:
    """Nos primeiros períodos ela ainda não tem como prever: vale o último valor."""
    prev.append(f.value if np.isfinite(f.value) else antes)
    lo.append(f.lower)
    hi.append(f.upper)


def prever(y: np.ndarray, p: dict[str, Any], x: dict[str, Any] | None) -> dict[str, Any]:
    nomes, xs = entradas(x, p.get("fora", []))
    c = correr(y, xs, int(p["dias"]))
    return {"prev": np.array(c.prev), "conta": {"sai": c.prev[-1]}, "lebre": (c, nomes, xs)}


# ---------------------------------------------------------------- o que ela decidiu
def _nome(unidade: str | None, nomes: list[str]) -> str:
    """``x0`` vira o nome da coluna, e ``x0[8-15]`` diz também quantos períodos atrás."""
    if not unidade:
        return ""
    base, _, faixa = unidade.partition("[")
    nome = {"own_past": "o próprio passado", "residual_state": "os erros recentes"}.get(base)
    if nome is None:
        i = int(base[1:])
        nome = nomes[i] if i < len(nomes) else "nenhuma coluna"
    if not faixa:
        return nome
    a, b = (int(q) + 1 for q in faixa.rstrip("]").split("-"))  # a coluna já entra com um período de atraso
    return f"{nome}, de {a} a {b} períodos atrás"


def _influencia(c: Passada, nomes: list[str], xs: np.ndarray) -> list[dict[str, Any]]:
    """Quanto a próxima previsão muda se a coluna tivesse sido um pouco maior no último período. Medido, e não lido dos pesos."""
    agora, out = _linha(xs, len(c.y)), []
    for i, nome in enumerate(nomes):
        d = float(np.std(xs[-200:, i]))
        if d < 1e-12:
            out.append({"nome": nome, "mais": 0.0, "muda": 0.0, "valor": float(agora[i])})
            continue
        q = agora.copy()
        q[i] += d
        out.append({"nome": nome, "mais": round(d, 4), "muda": round(copy.deepcopy(c.modelo).predict(q).value - c.prev[-1], 4), "valor": round(float(agora[i]), 4)})
    return out


def explicar(s: dict[str, Any], volta: float) -> dict[str, Any]:
    """O estado dela em números e palavras: o que aceitou, o que testou e com quanta evidência."""
    c, nomes, xs = s["lebre"]
    m = c.modelo
    eventos = [
        {
            "t": e.t, "aceito": e.outcome == "accepted", "trocado": e.outcome == "superseded", "o_que": e.change, "nome": "" if e.change == "gate" else _nome(e.added or e.removed, nomes),
            "sai": _nome(e.removed, nomes) if e.change == "swap" else "", "para": e.added if e.change == "gate" else "", "evidencia": e.log_evidence, "casos": e.samples,
        }
        for e in m.events
    ]
    base, pesos = float(m._reference()), m.layer_weights or {}
    parte = float(pesos.get("s", 0)) * float(pesos.get("w", [1, 0])[1]) + (1 - float(pesos.get("s", 0))) * float(pesos.get("h", [1, 0])[1])
    return {
        "colunas": nomes, "estrutura": [_nome(u, nomes) for u in m.structure], "eventos": eventos, "influencia_colunas": _influencia(c, nomes, xs),
        "referencia": round(base + volta, 4) if np.isfinite(base) else None, "peso": round(parte, 4), "faixa": [round(q + volta, 4) if np.isfinite(q) else None for q in (c.baixo[-1], c.alto[-1])],
        "cobertura": round(float(m.coverage), 4) if np.isfinite(m.coverage) else None, "custo": round(float(m.cost_per_step)) if np.isfinite(m.cost_per_step) else None, "ciclo": m.season or 0,
    }
