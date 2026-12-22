"""Corta texto em pedaços numerados: por letra, por palavra ou por parte (BPE)."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any

DESCONHECIDO = "�"
QUEBRA = "\n"
_PALAVRA = re.compile(r"\n|\w+|[^\w\s]", re.UNICODE)
_PARTE = re.compile(r"\n| ?\w+| ?[^\w\s]+| +", re.UNICODE)
_COLA_ANTES = set(".,;:!?)]}”»%")
_COLA_DEPOIS = set("([{“«\n")


class Dicionario:
    """Lista de pedaços conhecidos. O número de cada pedaço é a posição dele na lista."""

    def __init__(self, modo: str, lista: list[str], juncoes: list[tuple[str, str]] | None = None) -> None:
        self.modo = modo
        self.lista = lista
        self.juncoes = [tuple(j) for j in (juncoes or [])]
        self.indice = {p: i for i, p in enumerate(lista)}
        self._ordem = {j: i for i, j in enumerate(self.juncoes)}
        self._feitas: dict[str, list[str]] = {}

    @classmethod
    def aprender(cls, texto: str, modo: str, maximo: int) -> Dicionario:
        if modo == "letra":
            conta = Counter(texto)
            conta.pop(QUEBRA, None)
            return cls(modo, [DESCONHECIDO, QUEBRA, *sorted(c for c, _ in conta.most_common(maximo - 2))])
        if modo == "palavra":
            conta = Counter(_PALAVRA.findall(texto))
            conta.pop(QUEBRA, None)
            return cls(modo, [DESCONHECIDO, QUEBRA, *(p for p, _ in conta.most_common(maximo - 2))])
        letras, juncoes = _aprender_juncoes(Counter(_PARTE.findall(texto)), maximo - 2)
        return cls(modo, [DESCONHECIDO, QUEBRA, *letras, *(a + b for a, b in juncoes)], juncoes)

    # ------------------------------------------------------------ ida e volta
    def cortar(self, texto: str) -> list[str]:
        if self.modo == "letra":
            return list(texto)
        if self.modo == "palavra":
            return _PALAVRA.findall(texto)
        return [p for w in _PARTE.findall(texto) for p in self._partes(w)]

    def _partes(self, palavra: str) -> list[str]:
        if palavra in self._feitas:
            return self._feitas[palavra]
        ps = list(palavra)
        while len(ps) > 1:
            pos, melhor = -1, len(self._ordem)
            for i in range(len(ps) - 1):
                o = self._ordem.get((ps[i], ps[i + 1]), melhor)
                if o < melhor:
                    pos, melhor = i, o
            if pos < 0:
                break
            ps[pos : pos + 2] = [ps[pos] + ps[pos + 1]]
        if len(self._feitas) < 50_000:
            self._feitas[palavra] = ps
        return ps

    def codificar(self, texto: str) -> list[int]:
        return [self.indice.get(p, 0) for p in self.cortar(texto)]

    def juntar(self, ids: list[int]) -> str:
        ps = [self.lista[i] for i in ids]
        if self.modo != "palavra":
            return "".join(ps)
        out = ""
        for p in ps:
            cola = not out or out[-1] in _COLA_DEPOIS or p in _COLA_ANTES or p == QUEBRA
            out += p if cola else f" {p}"
        return out

    # ------------------------------------------------------------ guardar
    def guardar(self) -> dict[str, Any]:
        return {"modo": self.modo, "lista": self.lista, "juncoes": self.juncoes}

    @classmethod
    def ler(cls, d: dict[str, Any]) -> Dicionario:
        return cls(d["modo"], list(d["lista"]), [(a, b) for a, b in d.get("juncoes", [])])


def _aprender_juncoes(conta: Counter[str], maximo: int) -> tuple[list[str], list[tuple[str, str]]]:
    """BPE: junta, repetidas vezes, os dois pedaços vizinhos que mais aparecem juntos."""
    conta.pop(QUEBRA, None)
    letras = Counter()
    for w, n in conta.items():
        for c in w:
            letras[c] += n
    base = sorted(c for c, _ in letras.most_common(max(1, maximo * 3 // 4)))
    palavras = [(list(w), n) for w, n in conta.items() if len(w) > 1]
    pares: Counter[tuple[str, str]] = Counter()
    onde: dict[tuple[str, str], set[int]] = defaultdict(set)
    for i, (ps, n) in enumerate(palavras):
        for par in zip(ps, ps[1:], strict=False):
            pares[par] += n
            onde[par].add(i)
    juncoes: list[tuple[str, str]] = []
    prontos = set(base)
    while len(base) + len(juncoes) < maximo and pares:
        par = max(pares, key=lambda p: (pares[p], p))
        if pares[par] < 2:
            break
        junto = par[0] + par[1]
        for i in onde.pop(par):
            ps, n = palavras[i]
            for v in zip(ps, ps[1:], strict=False):
                pares[v] -= n
                if pares[v] <= 0:
                    del pares[v]
            j = 0
            while j < len(ps) - 1:
                if ps[j] == par[0] and ps[j + 1] == par[1]:
                    ps[j : j + 2] = [junto]
                j += 1
            for v in zip(ps, ps[1:], strict=False):
                pares[v] += n
                onde[v].add(i)
        pares.pop(par, None)
        if junto not in prontos:
            prontos.add(junto)
            juncoes.append(par)
    return base, juncoes
