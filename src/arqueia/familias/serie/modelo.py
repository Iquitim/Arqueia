"""Do canvas à previsão: aprende com o começo da série, confere no meio e guarda o fim para a prova final."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import numpy as np

from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.serie import metodos as mt
from arqueia.familias.serie.metodos import futuro
from arqueia.familias.serie.metodos import rodar as _rodar

MAX_PONTOS = 5000


@dataclass
class Resultado:
    modelo: dict[str, Any]
    estados: dict[str, dict[str, np.ndarray]]
    medidas: dict[str, Any]
    erros: np.ndarray


def extrair(t: Tabela, params: dict[str, Any]) -> tuple[np.ndarray, list[str], list[str]]:
    """Valores em ordem, nome de cada período e avisos."""
    avisos: list[str] = []
    data = params.get("data") or next((c for c in t.nomes if t.tipos[c] == "data"), None)
    col = params.get("valor") or next((c for c in reversed(t.nomes) if t.tipos[c] == "numero"), None)
    if not col or col not in t.nomes or t.tipos[col] != "numero":
        raise ErroArqueia("Escolha, no bloco Série, uma coluna de números para prever.")
    v = t.col[col]
    ok = np.nonzero(~np.isnan(v))[0]
    if len(ok) < len(v):
        avisos.append(f"{len(v) - len(ok)} períodos sem valor foram ignorados.")
    if data and data in t.nomes:
        ok = ok[np.argsort(t.col[data][ok], kind="stable")]
        nomes = [str(q) for q in t.col[data][ok]]
        if len(set(nomes)) < len(nomes):
            us, inv = np.unique(t.col[data][ok], return_inverse=True)
            avisos.append("Havia mais de um valor na mesma data. Eles foram somados.")
            y = np.bincount(inv, weights=v[ok])
            nomes = [str(u) for u in us]
        else:
            y = v[ok]
    else:
        y, nomes = v[ok], [str(i + 1) for i in range(len(ok))]
    if len(y) > MAX_PONTOS:
        avisos.append(f"A série é longa. Foram usados os últimos {MAX_PONTOS} períodos.")
        y, nomes = y[-MAX_PONTOS:], nomes[-MAX_PONTOS:]
    if len(y) < 24:
        raise ErroArqueia(f"A série tem só {len(y)} períodos com valor. São precisos ao menos 24.")
    return y.astype(float), nomes, avisos


def nomes_futuros(nomes: list[str], h: int) -> list[str]:
    try:
        ds = [date.fromisoformat(n) for n in nomes[-8:]]
    except ValueError:
        try:
            return [str(int(nomes[-1]) + i + 1) for i in range(h)]
        except ValueError:
            return [f"+{i + 1}" for i in range(h)]
    passos = [(b - a).days for a, b in zip(ds, ds[1:], strict=False)]
    p = int(np.median(passos)) if passos else 1
    if 28 <= p <= 31:
        u = ds[-1]
        meses = [u.year * 12 + u.month - 1 + i + 1 for i in range(h)]
        return [date(m // 12, m % 12 + 1, 1).isoformat() for m in meses]
    return [(ds[-1] + timedelta(days=max(1, p) * (i + 1))).isoformat() for i in range(h)]


def _faixas(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], h: int, ini: int, fim: int, um: float) -> tuple[list[float], bool]:
    """Erro que cobre 8 de cada 10 casos, a cada distância. Medido refazendo previsões antigas, quando cabe no tempo."""
    pesado = any(p["tipo"] == "floresta_serie" for p in pecas)
    origens = np.unique(np.linspace(ini, max(ini, fim - h), 14).astype(int))
    if pesado or len(origens) < 8 or len(y) * h * len(origens) > 900_000:
        return [um * float(np.sqrt(1 + 0.25 * i)) for i in range(h)], False
    e = np.array([np.abs(futuro(pecas, y[:o], estados, h) - y[o : o + h]) for o in origens])
    q = np.quantile(e, 0.8, axis=0)
    return np.maximum.accumulate(np.maximum(q, um)).tolist(), True


def treinar(t: Tabela, fonte: dict[str, Any], pecas: list[dict[str, Any]], params: dict[str, Any]) -> Resultado:
    y, nomes, avisos = extrair(t, fonte)
    n, h = len(y), int(params["horizonte"])
    a, b = int(n * 0.6), int(n * 0.8)
    olha = max((int(p["params"].get("atras", 0)) for p in pecas), default=0)
    if a < olha + 12:
        raise ErroArqueia("A série é curta para olhar tantos períodos para trás. Diminua esse ajuste.")
    estados: dict[str, Any] = {}
    _rodar(pecas, y[:a], estados, ensinar=True)
    s = _rodar(pecas, y, estados)
    prev = s[pecas[-1]["id"]]["prev"]
    erro = np.abs(y - prev[:-1])
    basico = np.abs(np.diff(y, prepend=y[0]))
    um = float(np.quantile(erro[a:b], 0.8))
    faixas, medida = _faixas(pecas, y, estados, h, a, b, um)
    # Para o futuro, o método reaprende com a série inteira.
    finais: dict[str, Any] = {}
    s = _rodar(pecas, y, finais, ensinar=True)
    frente = futuro(pecas, y, finais, h)
    escala = float(np.abs(y[a:b]).mean()) or 1.0
    modelo = {
        "y": y.tolist(), "nomes": nomes, "prev": prev[:-1].tolist(), "corta": [a, b], "horizonte": h, "frente": frente.tolist(), "nomes_frente": nomes_futuros(nomes, h),
        "faixas": faixas, "faixa_medida": medida, "pecas": [{k: p[k] for k in ("id", "tipo", "params", "de")} for p in pecas],
    }
    medidas = {"erro": float(erro[a:b].mean()), "erro_estudo": float(erro[min(14, a // 2) : a].mean()), "final": float(erro[b:].mean()), "basico": float(basico[a:b].mean()), "relativo": 100 * float(erro[a:b].mean()) / escala, "avisos": avisos, "linhas": n}
    return Resultado(modelo, finais, medidas, erro[a:b])


def conta(modelo: dict[str, Any], estados: dict[str, Any], peca: str) -> dict[str, Any]:
    """A conta da próxima previsão e o peso que o método dá a cada período recente."""
    y, pecas = np.array(modelo["y"]), modelo["pecas"]
    v = _rodar(pecas, y, estados)
    p = next(q for q in pecas if q["id"] == peca)
    s = v[peca]
    out: dict[str, Any] = {"tipo": p["tipo"], "params": p["params"]}
    if p["tipo"] == "ciclo":
        d = int(p["params"]["dias"])
        longe = mt.ciclo(np.array(y), d, d)
        out |= {"parte": np.round(s["parte"], 4).tolist()[-4 * d :], "proximo": round(float(s["parte"][-1]), 4), "volta": np.round(longe[len(y) :], 4).tolist()}
    elif p["tipo"] in mt.FAZER:
        out |= {"conta": s["conta"], "ciclo": round(float(s["volta"][-1]), 4), "sai": round(float(s["prev"][-1] - s["volta"][-1]), 4), "prev": np.round(s["prev"][:-1], 3).tolist(), "copos": s.get("copos"), "trocas": s.get("trocas"), "influencia": _influencia(pecas, y, estados, peca, float(s["prev"][-1]))}
    elif p["tipo"] == "votacao_serie":
        out |= {"partes": [round(float(v[q]["prev"][-1]), 4) for q in p["de"]], "sai": round(float(s["prev"][-1]), 4)}
    return out


def _influencia(pecas: list[dict[str, Any]], y: np.ndarray, estados: dict[str, Any], peca: str, base: float) -> list[float]:
    """Quanto a próxima previsão muda se cada período recente tivesse sido um pouco maior. Medido mexendo em um por vez."""
    n, d = min(30, len(y)), float(y.std()) or 1.0
    out = []
    for i in range(1, n + 1):
        q = y.copy()
        q[-i] += d
        out.append(round((float(_rodar(pecas, q, estados)[peca]["prev"][-1]) - base) / d, 4))
    return out
