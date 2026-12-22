"""Pesquisa operacional: a melhor decisão dentro dos limites. As contas grandes são do HiGHS, pelo SciPy."""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_array

LIMITE_S = 4.0


@dataclass
class Solucao:
    quais: list[int]
    valor: float
    simples: float  # quanto daria o jeito simples, para comparar
    otima: bool


@dataclass
class Cobertura:
    quais: list[int]
    custo: float
    valor: float
    simples: float | None  # quanto custaria pegar os mais vantajosos em ordem; None se assim não se chega à meta
    otima: bool


def _limites(n: int, maximo: int | None, grupo: np.ndarray | None, por_grupo: int) -> list[LinearConstraint]:
    """Quantidade total e quantidade por grupo, quando pedidas."""
    out = []
    if maximo:
        out.append(LinearConstraint(np.ones((1, n)), -np.inf, maximo))
    if grupo is not None:
        nomes, qual = np.unique(grupo, return_inverse=True)
        m = np.zeros((len(nomes), n))
        m[qual, np.arange(n)] = 1
        out.append(LinearConstraint(m, -np.inf, por_grupo))
    return out


def _em_ordem(ordem: np.ndarray, cabe: Any, maximo: int | None, grupo: np.ndarray | None, por_grupo: int) -> list[int]:
    """O jeito simples: vai pegando na ordem dada enquanto as regras deixam."""
    fila, tem = [], Counter()
    for i in ordem:
        if (maximo and len(fila) >= maximo) or (grupo is not None and tem[grupo[i]] >= por_grupo) or not cabe(i, fila):
            continue
        fila.append(int(i))
        if grupo is not None:
            tem[grupo[i]] += 1
    return fila


def escolher(valor: np.ndarray, custo: np.ndarray, limite: float, maximo: int | None = None, grupo: np.ndarray | None = None, por_grupo: int = 1) -> Solucao:
    """Mochila: a combinação de maior valor que cabe no limite. Empate de valor prefere ocupar menos."""
    usado = [0.0]

    def cabe(i: int, _: list[int]) -> bool:
        if usado[0] + custo[i] > limite + 1e-9:
            return False
        usado[0] += custo[i]
        return True

    fila = _em_ordem(np.arange(len(custo)), cabe, maximo, grupo, por_grupo)
    simples = float(valor[fila].sum())
    bom = np.nonzero((valor > 0) & (custo <= limite + 1e-9))[0]
    if len(bom) == 0:
        return Solucao([], 0.0, simples, True)
    escala = max(float(valor[bom].max()), 1e-9)
    alvo = -valor[bom] / escala + 1e-7 * custo[bom] / max(float(custo[bom].max()), 1e-9)
    regras = [LinearConstraint(custo[bom][None], -np.inf, limite), *_limites(len(bom), maximo, None if grupo is None else grupo[bom], por_grupo)]
    r = milp(alvo, constraints=regras, integrality=np.ones(len(bom)), bounds=Bounds(0, 1), options={"time_limit": LIMITE_S, "mip_rel_gap": 1e-7})
    if r.x is None:
        return Solucao(fila, simples, simples, False)
    quais = bom[r.x > 0.5].tolist()
    return Solucao(quais, float(valor[quais].sum()), simples, r.status == 0)


def cobrir(valor: np.ndarray, custo: np.ndarray, meta: float, maximo: int | None = None, grupo: np.ndarray | None = None, por_grupo: int = 1) -> Cobertura | None:
    """O contrário da mochila: gastar o mínimo e ainda chegar à meta. ``None`` se nem com tudo se chega."""
    n = len(valor)
    if meta <= 0:
        return Cobertura([], 0.0, 0.0, 0.0, True)
    regras = [LinearConstraint(valor[None], meta, np.inf), *_limites(n, maximo, grupo, por_grupo)]
    r = milp(custo / max(float(custo.max()), 1e-9), constraints=regras, integrality=np.ones(n), bounds=Bounds(0, 1), options={"time_limit": LIMITE_S, "mip_rel_gap": 1e-7})
    fila = _em_ordem(np.argsort(custo / np.maximum(valor, 1e-12), kind="stable"), lambda i, f: valor[i] > 0 and valor[f].sum() < meta, maximo, grupo, por_grupo)
    simples = float(custo[fila].sum()) if valor[fila].sum() >= meta - 1e-9 else None
    if r.x is None:
        if r.status == 2 or simples is None:
            return None
        return Cobertura(sorted(fila), simples, float(valor[fila].sum()), simples, False)
    quais = np.nonzero(r.x > 0.5)[0].tolist()
    return Cobertura(quais, float(custo[quais].sum()), float(valor[quais].sum()), simples, r.status == 0)


def pares(a: np.ndarray, b: np.ndarray, valor: np.ndarray, maior: bool = True, por_a: int = 1, por_b: int = 1) -> Solucao:
    """Forma o maior número de pares e, entre as formas possíveis, a de melhor soma. Cada linha é um par permitido."""
    n = len(valor)
    linhas = []
    for lado, teto in ((a, por_a), (b, por_b)):
        nomes, qual = np.unique(lado, return_inverse=True)
        linhas.append((csr_array((np.ones(n), (qual, np.arange(n))), shape=(len(nomes), n)), teto))
    regras = [LinearConstraint(m, -np.inf, t) for m, t in linhas]
    ajuda = {"integrality": np.ones(n), "bounds": Bounds(0, 1), "options": {"time_limit": LIMITE_S}}
    tem_a, tem_b = Counter(), Counter()
    fila = []
    for i in np.argsort(-valor if maior else valor, kind="stable"):
        if tem_a[a[i]] < por_a and tem_b[b[i]] < por_b:
            fila.append(int(i))
            tem_a[a[i]] += 1
            tem_b[b[i]] += 1
    simples = float(valor[fila].sum())
    r = milp(-np.ones(n), constraints=regras, **ajuda)
    if r.x is None:
        return Solucao(sorted(fila), simples, simples, False)
    quantos = round(float(r.x.sum()))
    escala = max(float(np.abs(valor).max()), 1e-9)
    s = milp((-valor if maior else valor) / escala, constraints=[*regras, LinearConstraint(csr_array(np.ones((1, n))), quantos, quantos)], **ajuda)
    if s.x is None:
        return Solucao(sorted(fila), simples, simples, False)
    quais = np.nonzero(s.x > 0.5)[0].tolist()
    return Solucao(quais, float(valor[quais].sum()), simples if len(fila) == len(quais) else float("nan"), r.status == 0 and s.status == 0)


def distribuir(tempo: np.ndarray, pessoas: int) -> tuple[np.ndarray, float, float, bool]:
    """(de quem é cada tarefa, maior carga, maior carga dividindo em rodízio, se é comprovadamente a melhor)."""
    n = len(tempo)
    rodizio = float(np.bincount(np.arange(n) % pessoas, weights=tempo, minlength=pessoas).max())
    dono, carga = np.zeros(n, int), np.zeros(pessoas)
    for i in np.argsort(-tempo, kind="stable"):  # as maiores primeiro, sempre para quem está mais livre
        dono[i] = carga.argmin()
        carga[dono[i]] += tempo[i]
    melhor, piso = float(carga.max()), max(float(tempo.sum()) / pessoas, float(tempo.max(initial=0)))
    if melhor <= piso + 1e-6 or n * pessoas > 1500:
        return dono, melhor, rodizio, melhor <= piso + 1e-6
    m = n * pessoas
    c = np.append(np.zeros(m), 1.0)
    um = np.zeros((n, m + 1))
    cabe = np.zeros((pessoas, m + 1))
    for i in range(n):
        um[i, i * pessoas : (i + 1) * pessoas] = 1
        cabe[np.arange(pessoas), i * pessoas + np.arange(pessoas)] = tempo[i]
    cabe[:, -1] = -1
    teto = np.append(np.ones(m), melhor)
    for i in range(min(n, pessoas)):  # pessoas são iguais: a tarefa i só pode ir para as primeiras i+1
        teto[i * pessoas + i + 1 : (i + 1) * pessoas] = 0
    r = milp(c, constraints=[LinearConstraint(um, 1, 1), LinearConstraint(cabe, -np.inf, 0)], integrality=np.append(np.ones(m), 0), bounds=Bounds(np.append(np.zeros(m), piso), teto), options={"time_limit": LIMITE_S})
    if r.x is not None:
        d = r.x[:m].reshape(n, pessoas).argmax(1)
        alta = float(np.bincount(d, weights=tempo, minlength=pessoas).max())
        if alta < melhor - 1e-9:
            dono, melhor = d, alta
    return dono, melhor, rodizio, r.status == 0


def distancias(x: np.ndarray, y: np.ndarray, graus: bool) -> np.ndarray:
    """Em linha reta. Com latitude e longitude, em quilômetros sobre a Terra."""
    if not graus:
        return np.hypot(x[:, None] - x[None], y[:, None] - y[None])
    la, lo = np.radians(y), np.radians(x)
    h = np.sin((la[:, None] - la[None]) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la[None]) * np.sin((lo[:, None] - lo[None]) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def _volta(d: np.ndarray, o: list[int]) -> float:
    return float(d[o, np.roll(o, -1)].sum())


def _melhorar(d: np.ndarray, o: list[int]) -> list[int]:
    """2-opt: desfaz cruzamentos até não haver mais ganho."""
    n, mudou = len(o), True
    while mudou:
        mudou = False
        for i in range(n - 1):
            a, b = o[i], o[i + 1]
            cs = np.array(o[i + 2 : n - (i == 0)], int)
            if not len(cs):
                continue
            ds = np.array([*o[i + 3 : n], *([o[0]] if i else [])][: len(cs)], int)
            g = d[a, b] + d[cs, ds] - d[a, cs] - d[b, ds]
            j = int(g.argmax())
            if g[j] > 1e-9:
                o[i + 1 : i + 3 + j] = o[i + 1 : i + 3 + j][::-1]
                mudou = True
    return o


def rota(d: np.ndarray) -> tuple[list[int], float, float, bool]:
    """(ordem, distância, distância na ordem da tabela, se é comprovadamente a menor)."""
    n = len(d)
    ordem = list(range(n))
    simples = _volta(d, ordem)
    if n <= 3:
        return ordem, simples, simples, True
    melhor = ordem
    for ini in range(min(n, 12)):
        o, resta = [ini], set(range(n)) - {ini}
        while resta:
            o.append(min(resta, key=lambda j: d[o[-1], j]))
            resta.remove(o[-1])
        o = _melhorar(d, o)
        if _volta(d, o) < _volta(d, melhor) - 1e-9:
            melhor = o
    otima = False
    if n <= 60:
        provada = _provar_rota(d, _volta(d, melhor))
        if provada is not None:
            otima = True
            if _volta(d, provada) < _volta(d, melhor) - 1e-9:
                melhor = provada
    k = melhor.index(0)
    melhor = melhor[k:] + melhor[:k]
    return melhor, _volta(d, melhor), simples, otima


def _provar_rota(d: np.ndarray, teto: float) -> list[int] | None:
    """Resolve sem se importar com voltas separadas e as proíbe uma a uma, até sobrar um caminho só."""
    n, fim = len(d), time.monotonic() + LIMITE_S
    i, j = np.triu_indices(n, 1)
    c = d[i, j]
    grau = np.zeros((n, len(c)))
    grau[i, np.arange(len(c))] = 1
    grau[j, np.arange(len(c))] = 1
    regras = [LinearConstraint(grau, 2, 2)]
    while (sobra := fim - time.monotonic()) > 0.1:
        r = milp(c, constraints=regras, integrality=np.ones(len(c)), bounds=Bounds(0, 1), options={"time_limit": sobra})
        if r.x is None or r.status != 0:
            return None
        viz: dict[int, list[int]] = {k: [] for k in range(n)}
        for a, b in zip(i[r.x > 0.5].tolist(), j[r.x > 0.5].tolist(), strict=True):
            viz[a].append(b)
            viz[b].append(a)
        grupos, vistos = [], set()
        for k in range(n):
            if k not in vistos:
                g, antes, aqui = [k], -1, k
                vistos.add(k)
                while True:
                    seg = next((v for v in viz[aqui] if v != antes and v not in vistos), None)
                    if seg is None:
                        break
                    antes, aqui = aqui, seg
                    g.append(seg)
                    vistos.add(seg)
                grupos.append(g)
        if len(grupos) == 1:
            return grupos[0]
        novas = []
        for g in grupos:
            m = np.isin(i, g) != np.isin(j, g)
            novas.append(m.astype(float))
        regras.append(LinearConstraint(np.array(novas), 2, np.inf))
    return None


__all__ = ["Cobertura", "Solucao", "cobrir", "distancias", "distribuir", "escolher", "pares", "rota"]
