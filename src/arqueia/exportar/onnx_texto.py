"""Um SLM em ONNX (RF-1012). Entram os números dos tokens; saem as notas do próximo ou, no que decide, a chance de cada opção.

As contas são as de ``escrever.py``, em precisão simples. O dicionário e o laço que escreve vão ao lado do arquivo.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from onnx import TensorProto as T

from arqueia.exportar.onnx_base import Conta, entrada

Pesos = dict[str, np.ndarray]


class Rede:
    """Escreve uma rede no grafo. O comitê que decide tem três delas no mesmo arquivo."""

    def __init__(self, g: Conta, m: dict[str, Any], w: Pesos, pos: str) -> None:
        self.g, self.m, self.w, self.pos = g, m, w, pos
        self.prontos: dict[str, str] = {}
        self.emb, self.rotativa = "", False

    def f(self, v: Any) -> str:
        return self.g.c(v, np.float32)

    def peso(self, k: str) -> str:
        if k not in self.prontos:
            self.prontos[k] = self.f(self.w[k])
        return self.prontos[k]

    def norma(self, i: str, x: str) -> str:
        g = self.g
        media = g.op("ReduceMean", g.op("Mul", x, x), g.i(-1), keepdims=1)
        return g.op("Mul", g.op("Div", x, g.op("Sqrt", g.op("Add", media, self.f(1e-6)))), self.peso(f"{i}.ganho"))

    def girar(self, x: str, dh: int) -> str:
        g = self.g
        a = np.outer(np.arange(self.m["contexto"]), 1 / 10000 ** (np.arange(0, dh, 2) / dh))
        co, se = (g.op("Gather", self.f(q), self.pos, axis=0) for q in (np.cos(a), np.sin(a)))
        pares = g.op("Reshape", x, g.i(0, 0, -1, 2))
        p, q = (g.op("Gather", pares, g.um(i), axis=3) for i in (0, 1))
        y0 = g.op("Sub", g.op("Mul", p, co), g.op("Mul", q, se))
        y1 = g.op("Add", g.op("Mul", q, co), g.op("Mul", p, se))
        juntos = g.op("Concat", g.op("Unsqueeze", y0, g.i(3)), g.op("Unsqueeze", y1, g.i(3)), axis=3)
        return g.op("Reshape", juntos, g.i(0, 0, -1))

    def atencao(self, i: str, x: str, a: dict[str, Any]) -> str:
        g, h = self.g, int(a["cabecas"])
        d = self.w[f"{i}.q"].shape[1]
        dh = d // h
        q, k, v = (g.op("Transpose", g.op("Reshape", g.op("MatMul", x, self.peso(f"{i}.{c}")), g.i(-1, h, dh)), perm=[1, 0, 2]) for c in "qkv")
        if self.rotativa:
            q, k = self.girar(q, dh), self.girar(k, dh)
        s = g.op("Div", g.op("MatMul", q, g.op("Transpose", k, perm=[0, 2, 1])), self.f(np.sqrt(dh)))
        futuro = g.op("Less", g.op("Unsqueeze", self.pos, g.i(1)), g.op("Unsqueeze", self.pos, g.i(0)))
        s = g.op("Softmax", g.op("Where", futuro, self.f(-1e9), s), axis=-1)
        junto = g.op("Reshape", g.op("Transpose", g.op("MatMul", s, v), perm=[1, 0, 2]), g.i(-1, d))
        return g.op("MatMul", junto, self.peso(f"{i}.o"))

    def densa(self, i: str, x: str, a: dict[str, Any]) -> str:
        g = self.g
        z = g.op("Add", g.op("MatMul", x, self.peso(f"{i}.a")), self.peso(f"{i}.ab"))
        if a["ativacao"] == "swiglu":
            z = g.op("Mul", g.op("Mul", z, g.op("Sigmoid", z)), g.op("MatMul", x, self.peso(f"{i}.p")))
        else:
            z = g.op("Gelu", z, approximate="tanh") if a["ativacao"] == "gelu" else g.op("Relu", z)
        return g.op("Add", g.op("MatMul", z, self.peso(f"{i}.b")), self.peso(f"{i}.bb"))

    def vizinhanca(self, i: str, x: str, a: dict[str, Any]) -> str:
        g, d = self.g, len(self.w[f"{i}.b"])
        partes = [self.peso(f"{i}.b")]
        for n in range(int(a["janela"])):
            y = g.op("MatMul", x, self.peso(f"{i}.m{n}"))
            if n:  # desce n posições: zeros em cima, e o que passar do fim é cortado
                y = g.op("Gather", g.op("Concat", self.f(np.zeros((n, d))), y, axis=0), self.pos, axis=0)
            partes.append(y)
        return g.op("Gelu", g.op("Sum", *partes), approximate="tanh")

    def entrada(self, p: dict[str, Any], tokens: str) -> str:
        self.emb, self.rotativa = p["id"], p["params"]["posicao"] == "rotativa"
        x = self.g.op("Gather", self.peso(f"{self.emb}.tabela"), tokens, axis=0)
        if p["params"]["posicao"] == "aprendida":
            x = self.g.op("Add", x, self.g.op("Gather", self.peso(f"{self.emb}.posicao"), self.pos, axis=0))
        return x

    def saida(self, p: dict[str, Any], x: str) -> str:
        tabela = self.g.op("Transpose", self.peso(f"{self.emb}.tabela"), perm=[1, 0]) if p["params"]["divide"] else self.peso(f"{p['id']}.saida")
        return self.g.op("Add", self.g.op("MatMul", x, tabela), self.peso(f"{p['id']}.vies"))

    def bloco(self, p: dict[str, Any], antes: str) -> str:
        i, a = p["id"], p["params"]
        x = self.norma(f"{i}.n", antes) if a["norma"] == "antes" else antes
        x = {"atencao": self.atencao, "densa": self.densa, "vizinhanca": self.vizinhanca}[p["tipo"]](i, x, a)
        if a["atalho"]:
            x = self.g.op("Add", x, antes)
        return self.norma(f"{i}.n", x) if a["norma"] == "depois" else x

    def notas(self, tokens: str) -> str:
        s: dict[str, str] = {}
        for p in self.m["pecas"]:
            i, t = p["id"], p["tipo"]
            if t == "tokenizador":
                continue
            if t == "embedding":
                s[i] = self.entrada(p, tokens)
            elif t == "somar":
                s[i] = self.g.op("Sum", *[s[q] for q in p["de"]])
            elif t == "norma":
                s[i] = self.norma(i, s[p["de"][0]])
            elif t == "proxima":
                return self.saida(p, s[p["de"][0]])
            else:
                s[i] = self.bloco(p, s[p["de"][0]])
        raise ValueError("Modelo sem saída.")


def montar(m: dict[str, Any], redes: list[Pesos], notas: dict[str, str]) -> bytes:
    """``tokens`` tem até ``contexto`` números. Sai ``notas`` (tokens, vocabulário) ou ``chances`` (opções)."""
    g = Conta()
    n = g.op("Squeeze", g.op("Shape", "tokens"), g.i(0))
    pos = g.op("Range", g.um(0), n, g.um(1))
    entradas = [entrada("tokens", T.INT64, ["quantos"])]
    if not (d := m.get("decisoes")):
        g.op("Identity", Rede(g, m, redes[0], pos).notas("tokens"), saida="notas")
        return g.fechar("arqueia_slm", entradas, [entrada("notas", T.FLOAT, ["quantos", m["vocab"]])], notas)
    partes = []
    for w in redes:
        fim = g.op("Gather", Rede(g, m, w, pos).notas("tokens"), g.um(-1), axis=0)
        partes.append(g.op("Softmax", g.op("Slice", fim, g.i(d["sep"] + 1), g.i(m["vocab"]), g.i(0)), axis=0))
    g.op("Div", g.op("Sum", *partes), g.c(float(len(partes)), np.float32), saida="chances")
    return g.fechar("arqueia_decide", entradas, [entrada("chances", T.FLOAT, [len(d["rotulos"])])], notas)
