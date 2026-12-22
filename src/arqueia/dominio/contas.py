"""Contas e condições escritas pela pessoa. A fórmula tem um leitor próprio: só sabe fazer contas, e nada vira código."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from functools import reduce
from typing import Any

import numpy as np

from arqueia.dominio.tabela import Tabela, ler_data, ler_numero
from arqueia.erros import ErroArqueia

MAX_LETRAS, MAX_FUNDO = 500, 30
_PEDACO = re.compile(r"\s*(?:(\{[^{}]*\})|(\d+(?:[.,]\d+)?)|([A-Za-zÀ-ÿ]+)|([-+*/^();×÷−]))")
_TROCA = {"×": "*", "÷": "/", "−": "-"}
FUNCOES: dict[str, tuple[int | None, Callable[..., np.ndarray]]] = {
    "min": (None, lambda *a: reduce(np.minimum, a)),
    "max": (None, lambda *a: reduce(np.maximum, a)),
    "raiz": (1, np.sqrt),
    "abs": (1, np.abs),
    "arredondar": (1, np.round),
    "log": (1, np.log),
}


def simples(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c)).strip()


class _Leitor:
    """Soma, produto, potência, sinal, parênteses, funções e colunas, nessa ordem de força."""

    def __init__(self, formula: str, t: Tabela) -> None:
        self.t, self.i, self.fundo, self.ps = t, 0, 0, self._cortar(formula)

    @staticmethod
    def _cortar(f: str) -> list[tuple[str, str]]:
        if len(f) > MAX_LETRAS:
            raise ErroArqueia(f"A fórmula passa de {MAX_LETRAS} letras. Divida em dois blocos.")
        out, i, f = [], 0, f.rstrip()
        while i < len(f):
            m = _PEDACO.match(f, i)
            if not m:
                raise ErroArqueia(f"Não entendi “{f[i:].strip()[:12]}” na fórmula. Use colunas entre chaves, números e + - * / ^ ( ).")
            tipo = ("coluna", "numero", "nome", "sinal")[m.lastindex - 1]  # type: ignore[operator]
            v = m[m.lastindex]  # type: ignore[index]
            out.append((tipo, _TROCA.get(v, v)))
            i = m.end()
        return out

    def _ve(self) -> str:
        return self.ps[self.i][1] if self.i < len(self.ps) and self.ps[self.i][0] == "sinal" else ""

    def _pede(self, s: str) -> None:
        if self._ve() != s:
            raise ErroArqueia(f"Faltou “{s}” na fórmula.")
        self.i += 1

    def ler(self) -> np.ndarray:
        if not self.ps:
            raise ErroArqueia("Escreva a fórmula. Por exemplo: {preço} * {quantidade}.")
        v = self.soma()
        if self.i < len(self.ps):
            raise ErroArqueia(f"Falta um sinal antes de “{self.ps[self.i][1]}” na fórmula.")
        return np.broadcast_to(np.asarray(v, float), (self.t.n,)).copy()

    def soma(self) -> Any:
        self.fundo += 1
        if self.fundo > MAX_FUNDO:
            raise ErroArqueia("A fórmula tem parênteses demais, um dentro do outro. Divida em dois blocos.")
        v = self.produto()
        while (s := self._ve()) in ("+", "-") and s:
            self.i += 1
            q = self.produto()
            v = v + q if s == "+" else v - q
        self.fundo -= 1
        return v

    def produto(self) -> Any:
        v = self.sinal()
        while (s := self._ve()) in ("*", "/") and s:
            self.i += 1
            q = self.sinal()
            v = v * q if s == "*" else np.divide(v, q)
        return v

    def sinal(self) -> Any:
        menos = False
        while self._ve() in ("-", "+") and self._ve():
            menos ^= self._ve() == "-"
            self.i += 1
        v = self.atomo()
        if self._ve() == "^":
            self.i += 1
            self.fundo += 1
            if self.fundo > MAX_FUNDO:
                raise ErroArqueia("A fórmula tem potências demais, uma dentro da outra.")
            v = np.power(np.asarray(v, float), self.sinal())
            self.fundo -= 1
        return -v if menos else v

    def atomo(self) -> Any:
        if self.i >= len(self.ps):
            raise ErroArqueia("A fórmula acabou antes da hora. Complete a conta.")
        tipo, v = self.ps[self.i]
        self.i += 1
        if tipo == "numero":
            return np.float64(v.replace(",", "."))
        if tipo == "coluna":
            c = v[1:-1].strip()
            if c not in self.t.tipos:
                raise ErroArqueia(f"A fórmula usa {{{c}}}, mas a tabela não tem essa coluna. Ela tem: {', '.join(self.t.nomes[:12])}.")
            if self.t.tipos[c] != "numero":
                raise ErroArqueia(f"A coluna {c} não é de números e não pode entrar na conta.")
            return self.t.col[c]
        if tipo == "nome":
            return self.funcao(v)
        if v != "(":
            raise ErroArqueia(f"“{v}” está fora do lugar na fórmula.")
        q = self.soma()
        self._pede(")")
        return q

    def funcao(self, nome: str) -> Any:
        if (k := simples(nome)) not in FUNCOES:
            raise ErroArqueia(f"Não conheço “{nome}”. Colunas vão entre chaves, como {{preço}}, e as funções são {', '.join(FUNCOES)}.")
        self._pede("(")
        args = [self.soma()]
        while self._ve() == ";":
            self.i += 1
            args.append(self.soma())
        self._pede(")")
        n, f = FUNCOES[k]
        if n and len(args) != n:
            raise ErroArqueia(f"{k} recebe um valor só.")
        return f(*args)


def calcular(formula: str, t: Tabela) -> np.ndarray:
    """Uma coluna nova. Onde a conta não existe, como dividir por zero, o valor fica vazio."""
    with np.errstate(all="ignore"):
        v = _Leitor(formula, t).ler()
    return np.where(np.isfinite(v), v, np.nan)


# ---------------------------------------------------------------- condições
OPS = (">=", "<=", "=", "!=", "contem", "vazio")


def vale(t: Tabela, c: dict[str, Any]) -> np.ndarray:
    """Quais linhas cumprem uma condição: {coluna, op, valor}. Texto não liga para acento nem maiúscula."""
    nome, op, v = c.get("coluna"), str(c.get("op") or "="), str(c.get("valor") if c.get("valor") is not None else "").strip()
    if not nome:
        raise ErroArqueia("Há uma condição sem coluna. Escolha a coluna ou remova a condição.")
    if nome not in t.tipos:
        raise ErroArqueia(f"A tabela não tem a coluna {nome}, usada em uma condição.")
    if op not in OPS:
        raise ErroArqueia("Há uma condição que esta versão não conhece.")
    col, numero = t.col[nome], t.tipos[nome] == "numero"
    if op == "vazio":
        return np.isnan(col) if numero else col == ""
    if not v:
        raise ErroArqueia(f"Falta o valor da condição em {nome}.")
    if numero and op != "contem":
        q = ler_numero(v)
        if q is None:
            raise ErroArqueia(f"{nome} é uma coluna de números, e “{v}” não é um número.")
        q = q * 100 if v.endswith("%") else q
        return {">=": col >= q, "<=": col <= q, "=": np.isclose(col, q), "!=": ~np.isclose(col, q)}[op]
    if op in (">=", "<="):
        if t.tipos[nome] != "data":
            raise ErroArqueia(f"{nome} é uma coluna de textos. Compare com “é”, “não é” ou “contém”.")
        d = ler_data(v)
        if d is None:
            raise ErroArqueia(f"“{v}” não é uma data. Escreva como 31/12/2026.")
        return (col != "") & ((col >= d.isoformat()) if op == ">=" else (col <= d.isoformat()))
    alvo, textos = simples(v), np.array([simples(x) for x in _escritos(col, numero)], dtype=str)
    if t.tipos[nome] == "data" and op != "contem":
        alvo = d.isoformat() if (d := ler_data(v)) else alvo
    if op == "contem":
        return np.array([alvo in x for x in textos], dtype=bool)
    return (textos == alvo) if op == "=" else (textos != alvo)


def _escritos(col: np.ndarray, numero: bool) -> list[str]:
    return [("" if np.isnan(x) else f"{x:g}") for x in col] if numero else [str(x) for x in col]


__all__ = ["FUNCOES", "OPS", "calcular", "simples", "vale"]
