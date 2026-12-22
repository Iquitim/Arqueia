"""Estudo do modelo de texto: divisão dos dados, passos, medidas e ponto de retomada."""

from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from threadpoolctl import threadpool_limits

from arqueia.erros import ErroArqueia
from arqueia.familias.texto.camadas import F
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.pedacos import QUEBRA, Dicionario

JANELAS = 64
MAX_DECISOES = 600  # decisões são curtas: a prova usa quase todas

# A receita do treino. A tela mostra estes mesmos números.
AQUECE = 1 / 20  # parte dos passos em que a taxa de aprendizado ainda sobe
PISO = 0.05  # a que fração do topo ela desce no fim
DECAI = 0.01  # weight decay
LIMITE = 1.0  # tamanho máximo do gradiente
RECEITA = {"aquece": AQUECE, "piso": PISO, "decai": DECAI, "limite": LIMITE}

MAX_TEXTO = 20_000_000


@dataclass
class Corpus:
    """Tokens numerados, em três partes. ``fileiras``: cada linha é uma sequência completa (mídia)."""

    estudo: np.ndarray
    ajuste: np.ndarray
    final: np.ndarray
    vocab: int
    fileiras: bool = False
    dic: Dicionario | None = None
    aviso: str = ""
    rotulo0: int = 0  # quando há decisões, o primeiro token de opção: só ele e os seguintes contam no erro
    omite: float = 0.0  # parte das palavras escondida em cada lote

    def alvos(self, y: np.ndarray) -> np.ndarray:
        return np.where(y >= self.rotulo0, y, -1) if self.rotulo0 else y


def dividir_texto(texto: str) -> tuple[str, str, str]:
    """80% estudo, 10% ajuste, 10% prova final. Linhas iguais caem sempre na mesma parte, para não vazar resposta."""
    linhas = [l.strip() for l in texto.replace("\r\n", "\n").split("\n") if l.strip()]
    if len(set(linhas)) < 40:
        frases = [f.strip() for l in linhas for f in l.replace("! ", "!\n").replace("? ", "?\n").replace(". ", ".\n").split("\n")]
        linhas = [f for f in frases if f]
    partes: tuple[list[str], list[str], list[str]] = ([], [], [])
    for l in linhas:
        h = hashlib.sha256(l.encode()).digest()[0] % 10
        partes[0 if h < 8 else h - 7].append(l)
    if any(len(p) < 2 for p in partes):  # poucas frases diferentes: corta em ordem
        t = "\n".join(linhas)
        a, b = int(len(t) * 0.8), int(len(t) * 0.9)
        return t[:a], t[a:b], t[b:]
    a, b, c = ("\n".join(p) + "\n" for p in partes)
    return a, b, c


def corpus_de_texto(texto: str, modo: str, vocabulario: int, contexto: int, dic: Dicionario | None = None) -> Corpus:
    """``dic``: o vocabulário do modelo de partida, no fine-tuning."""
    aviso = ""
    if len(texto) > MAX_TEXTO:
        texto, aviso = texto[:MAX_TEXTO], "O texto é muito grande. Foram usados os primeiros 20 milhões de letras."
    partes = dividir_texto(texto)
    dic = dic or Dicionario.aprender(partes[0], modo, vocabulario)
    ids = [np.array(dic.codificar(p), np.int64) for p in partes]
    if min(len(i) for i in ids) < contexto + 2:
        raise ErroArqueia(f"O texto é curto demais para um contexto de {contexto} tokens. Traga mais texto ou diminua o contexto na peça Tokens.")
    return Corpus(*ids, vocab=len(dic.lista), dic=dic, aviso=aviso)


@dataclass
class Medida:
    erro: float
    acerto: float
    por_trecho: np.ndarray


def janelas(parte: np.ndarray, contexto: int, fileiras: bool, maximo: int = JANELAS) -> tuple[np.ndarray, np.ndarray]:
    """Trechos fixos, espalhados pela parte inteira, sempre os mesmos: assim duas versões fazem a mesma prova."""
    if fileiras:
        q = parte[:maximo]
        return np.maximum(q[:, :-1], 0), q[:, 1:]
    n = min(JANELAS, max(1, (len(parte) - 1) // contexto))
    ini = np.linspace(0, len(parte) - contexto - 1, n).astype(int)
    x = np.stack([parte[i : i + contexto + 1] for i in ini])
    return x[:, :-1], x[:, 1:]


def medir(m: ModeloTexto, parte: np.ndarray, c: Corpus | None = None) -> Medida:
    x, y = janelas(parte, m.contexto, bool(c and c.fileiras), MAX_DECISOES if c and c.rotulo0 else JANELAS)
    y = c.alvos(y) if c else y
    erros, certos = [], []
    for i in range(0, len(x), 16):
        z, a = m.ida(x[i : i + 16]), y[i : i + 16]
        z = z - z.max(-1, keepdims=True)
        lp = z - np.log(np.exp(z).sum(-1, keepdims=True))
        vale = a >= 0
        conta = np.maximum(vale.sum(1), 1)
        nl = -np.take_along_axis(lp, np.maximum(a, 0)[..., None], -1)[..., 0]
        erros.append((nl * vale).sum(1) / conta)
        certos.append(((z.argmax(-1) == a) & vale).sum(1) / conta)
    e, c = np.concatenate(erros), np.concatenate(certos)
    return Medida(float(e.mean()), float(c.mean()), 1 - c)


def referencia(c: Corpus, contexto: int) -> tuple[float, float]:
    """O básico: olhar só o token anterior e dizer o que mais costuma vir depois."""
    if c.fileiras:
        a, b = np.maximum(c.estudo[:, :-1], 0).ravel(), c.alvos(c.estudo[:, 1:]).ravel()
        a, b = a[b >= 0], b[b >= 0]
    else:
        a, b = c.estudo[:-1], c.estudo[1:]
    v = c.vocab
    chaves, n = np.unique(a * v + b, return_counts=True)
    total = np.bincount(a, minlength=v)
    uni = (np.bincount(b, minlength=v) + 1) / (len(b) + v)
    ordem = np.lexsort((-n, chaves // v))
    antes, depois = chaves[ordem] // v, chaves[ordem] % v
    favorito = np.full(v, int(uni.argmax()))
    prim = np.unique(antes, return_index=True)[1]
    favorito[antes[prim]] = depois[prim]
    x, y = janelas(c.ajuste, contexto, c.fileiras, MAX_DECISOES if c.rotulo0 else JANELAS)
    y = c.alvos(y)
    vale = y >= 0
    x, y = x[vale], y[vale]
    pos = np.searchsorted(chaves, x * v + y)
    achou = (pos < len(chaves)) & (chaves[np.minimum(pos, len(chaves) - 1)] == x * v + y)
    nx = np.where(achou, n[np.minimum(pos, len(n) - 1)], 0)
    p = (nx + 2 * uni[y]) / (total[x] + 2)
    return float(-np.log(p).mean()), float((favorito[x] == y).mean())


@dataclass
class Estado:
    """Tudo o que é preciso para continuar exatamente de onde parou."""

    passo: int = 0
    m1: dict[str, np.ndarray] = field(default_factory=dict)
    m2: dict[str, np.ndarray] = field(default_factory=dict)
    melhor: dict[str, np.ndarray] = field(default_factory=dict)
    melhor_erro: float = float("inf")
    melhor_passo: int = 0
    segundos: float = 0.0
    curva_estudo: list[list[float]] = field(default_factory=list)
    curva_prova: list[list[float]] = field(default_factory=list)
    escritos: list[list[Any]] = field(default_factory=list)


def nucleos() -> int:
    """Núcleos para treinar: deixa um livre para a interface."""
    n = os.cpu_count() or 2
    return max(1, min(8, n // 2 if n > 4 else n - 1))


class Equipe:
    """Divide o lote entre núcleos. O NumPy solta a trava do Python nas contas, então as partes andam juntas."""

    def __init__(self, m: ModeloTexto, lote: int, quantos: int | None = None) -> None:
        self.m = m
        n = min(quantos or nucleos(), lote)
        if m.parametros * m.contexto * lote < 100_000_000:  # modelo mínimo: dividir custaria mais que a conta
            n = 1
        self.reps = [m, *(m.replica() for _ in range(n - 1))]
        self.fila = ThreadPoolExecutor(n) if n > 1 else None

    def aprender(self, x: np.ndarray, y: np.ndarray) -> float:
        if not self.fila:
            return self.m.aprender(x, y)
        n = len(self.reps)
        pesos = [int((q >= 0).sum()) for q in np.array_split(y, n)]
        erros = list(self.fila.map(lambda a: a[0].aprender(a[1], a[2]), zip(self.reps, np.array_split(x, n), np.array_split(y, n), strict=True)))
        total = max(1, sum(pesos))

        def juntar(k: str) -> None:
            g = self.m.g[k]
            g *= F(pesos[0] / total)
            for r, p in zip(self.reps[1:], pesos[1:], strict=True):
                g += F(p / total) * r.g[k]

        list(self.fila.map(juntar, list(self.m.g)))
        return sum(e * p for e, p in zip(erros, pesos, strict=True)) / total

    def fechar(self) -> None:
        if self.fila:
            self.fila.shutdown()


def _corrigir(m: ModeloTexto, e: Estado, taxa: float) -> None:
    """AdamW com limite no tamanho da correção."""
    norma = float(np.sqrt(sum(float((g * g).sum()) for g in m.g.values())))
    if not np.isfinite(norma):
        raise ErroArqueia("O treino disparou e os números ficaram infinitos. Diminua o tamanho da correção no modelo.")
    corta = F(min(1.0, LIMITE / (norma + 1e-6)))
    t = e.passo + 1
    c1, c2 = F(1 - 0.9**t), F(1 - 0.99**t)
    for k, g in m.g.items():
        g *= corta
        a = e.m1.setdefault(k, np.zeros_like(g))
        b = e.m2.setdefault(k, np.zeros_like(g))
        a += F(0.1) * (g - a)
        b += F(0.01) * (g * g - b)
        w = m.w[k]
        if w.ndim > 1:
            w *= F(1 - taxa * DECAI)
        w -= F(taxa) * (a / c1) / (np.sqrt(b / c2) + F(1e-8))


def _taxa(passo: int, total: int, topo: float) -> float:
    sobe = max(10, int(total * AQUECE))
    if passo < sobe:
        return topo * (passo + 1) / sobe
    q = (passo - sobe) / max(1, total - sobe)
    return topo * (PISO + (1 - PISO) * 0.5 * (1 + np.cos(np.pi * min(1.0, q))))


def _lote(c: Corpus, contexto: int, lote: int, semente: int, passo: int) -> tuple[np.ndarray, np.ndarray]:
    r = np.random.default_rng([semente, passo])  # o sorteio depende só do passo: continuar dá o mesmo resultado
    if c.fileiras:
        q = c.estudo[r.integers(0, len(c.estudo), lote)]
        x = np.maximum(q[:, :-1], 0)
        if c.omite:  # 0 é o token desconhecido; o separador e as opções nunca somem
            x[(x > 0) & (x < c.rotulo0 - 1) & (r.random(x.shape) < c.omite)] = 0
        return x, c.alvos(q[:, 1:])
    ini = r.integers(0, len(c.estudo) - contexto - 1, lote)
    x = np.stack([c.estudo[i : i + contexto + 1] for i in ini])
    return x[:, :-1], x[:, 1:]


def treinar(m: ModeloTexto, c: Corpus, passos: int, lote: int, taxa: float, semente: int, e: Estado, parar: Callable[[], bool] = lambda: False, amostra: Callable[[ModeloTexto], Any] | None = None) -> Iterator[tuple[str, Any]]:
    """Avança o treino e avisa a cada passo. Quem chama decide quando guardar e quando parar."""
    cada = max(5, passos // 24)

    def prova() -> tuple[str, Any]:
        q = medir(m, c.ajuste, c)
        e.curva_prova.append([e.passo, q.erro, q.acerto])
        if q.erro < e.melhor_erro:
            e.melhor_erro, e.melhor_passo = q.erro, e.passo
            e.melhor = {k: v.copy() for k, v in m.w.items()}
        if amostra:
            e.escritos.append([e.passo, amostra(m)])
        return "prova", {"passo": e.passo, "erro": q.erro, "acerto": q.acerto, "escrito": e.escritos[-1][1] if e.escritos else None}

    equipe = Equipe(m, lote)
    try:
        with threadpool_limits(1 if equipe.fila else None):
            yield from _voltas(m, c, passos, lote, taxa, semente, e, parar, prova, equipe, cada)
    finally:
        equipe.fechar()


def _voltas(m: ModeloTexto, c: Corpus, passos: int, lote: int, taxa: float, semente: int, e: Estado, parar: Callable[[], bool], prova: Callable[[], tuple[str, Any]], equipe: Equipe, cada: int) -> Iterator[tuple[str, Any]]:
    if not e.curva_prova:
        yield prova()
    while e.passo < passos:
        if parar():
            yield "parou", e.passo
            return
        t0 = time.perf_counter()
        erro = equipe.aprender(*_lote(c, m.contexto, lote, semente, e.passo))
        _corrigir(m, e, _taxa(e.passo, passos, taxa))
        e.passo += 1
        e.segundos += time.perf_counter() - t0
        e.curva_estudo.append([e.passo, erro])
        yield "passo", {"passo": e.passo, "erro": erro}
        if e.passo % cada == 0 or e.passo == passos:
            yield prova()
    yield "fim", e.passo


__all__ = ["QUEBRA", "RECEITA", "Corpus", "Estado", "corpus_de_texto", "medir", "referencia", "treinar"]
