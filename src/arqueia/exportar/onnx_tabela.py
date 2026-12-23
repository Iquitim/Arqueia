"""Um modelo de tabela inteiro em ONNX, com o preparo das colunas dentro (RF-1011).

Cada coluna é uma entrada, com o nome dela: número em precisão dupla (vazio é NaN) ou texto (vazio é ""). As contas são
as de ``familias/tabela/prever.py``, na mesma precisão, e ``conferir.py`` compara as duas antes de entregar.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
from onnx import TensorProto as T
from onnx import numpy_helper as nh

from arqueia.exportar.onnx_base import Conta, entrada
from arqueia.familias.tabela.prever import passo_vizinhos

Estado = dict[str, Any]


def _curva(g: Conta, z: str, saidas: int) -> str:
    """Notas → chances. Com duas respostas há uma nota só, a da segunda."""
    if saidas > 1:
        return g.op("Softmax", z, axis=1)
    s = g.op("Sigmoid", z)
    return g.op("Concat", g.op("Sub", g.c(1.0), s), s, axis=1)


def _folhas(g: Conta, x: str, e: Estado) -> str:
    """Em que ponta cada caso cai, em cada árvore: matriz (casos, árvores) de posições em ``valor``."""
    ini, a, folhas, donas = e["ini"], {k: [] for k in ("fe", "sp", "tn", "tl", "fn", "fl", "roots")}, [], []
    for t, (de, ate) in enumerate(zip(ini[:-1], ini[1:], strict=True)):
        esq, dr, col, corte = (e[k][de:ate] for k in ("esq", "dir", "col", "corte"))
        dentro = [i for i in range(ate - de) if esq[i] >= 0]
        base = len(a["fe"])
        pos = {i: base + j for j, i in enumerate(dentro)}

        def alvo(i: int, pos: dict[int, int] = pos, de: int = int(de), t: int = t) -> tuple[int, int]:
            if i in pos:
                return pos[i], 0
            donas.append(t)
            folhas.append(float(de + i))
            return len(folhas) - 1, 1

        a["roots"].append(base)
        # Uma árvore sem nenhuma pergunta ganha uma de mentira, com a mesma ponta dos dois lados.
        for c, s, q1, q2 in [(int(col[i]), float(corte[i]), int(esq[i]), int(dr[i])) for i in dentro] or [(0, 0.0, 0, 0)]:
            a["fe"].append(c)
            a["sp"].append(s)
            for lado, folha, q in (("tn", "tl", q1), ("fn", "fl", q2)):
                n, f = alvo(q)
                a[lado].append(n)
                a[folha].append(f)
    o = g.op(
        "TreeEnsemble", x, dom="ai.onnx.ml", n_targets=len(ini) - 1, aggregate_function=1, post_transform=0, tree_roots=a["roots"],
        nodes_featureids=a["fe"], nodes_splits=nh.from_array(np.array(a["sp"], np.float64)), nodes_modes=nh.from_array(np.zeros(len(a["fe"]), np.uint8)),
        nodes_truenodeids=a["tn"], nodes_trueleafs=a["tl"], nodes_falsenodeids=a["fn"], nodes_falseleafs=a["fl"],
        leaf_targetids=donas, leaf_weights=nh.from_array(np.array(folhas, np.float64)),
    )  # fmt: skip
    return g.op("Cast", o, to=T.INT64)


def _arvores(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    o = g.op("ReduceMean", g.op("Gather", g.c(e["valor"]), _folhas(g, x, e), axis=0), g.i(1), keepdims=0)
    return o if m["tarefa"] == "classificar" else g.op("Gather", o, g.i(0), axis=1)


def _boosting(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    inicio = np.atleast_1d(e["inicio"]).astype(float)
    k, n = len(inicio), len(e["ini"]) - 1
    soma = np.zeros((n, k))
    soma[np.arange(n), np.arange(n) % k] = float(e["passo"])
    z = g.op("Add", g.op("MatMul", g.op("Gather", g.c(e["valor"][:, 0]), _folhas(g, x, e), axis=0), g.c(soma)), g.c(inicio[None]))
    return _curva(g, z, k) if m["tarefa"] == "classificar" else z


def _bayes(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    d = g.op("Sub", g.op("Unsqueeze", x, g.i(1)), g.c(e["media"][None]))
    s = g.op("ReduceSum", g.op("Div", g.op("Mul", d, d), g.c(e["var"][None])), g.i(2), keepdims=0)
    fixo = e["prior"] - 0.5 * np.log(2 * np.pi * e["var"]).sum(1)
    return g.op("Softmax", g.op("Sub", g.c(fixo[None]), g.op("Mul", g.c(0.5), s)), axis=1)


def _linear(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    b = np.atleast_1d(e["b"])
    z = g.op("Add", g.op("MatMul", x, g.c(e["w"])), g.c(b[None]))
    return _curva(g, z, b.size) if m["tarefa"] == "classificar" else z


def _rede(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    n = int(e["camadas"])
    for i in range(n):
        x = g.op("Add", g.op("MatMul", x, g.c(e[f"w{i}"])), g.c(e[f"b{i}"]))
        if i < n - 1:
            x = g.op("Relu", x)
    if m["tarefa"] == "classificar":
        return _curva(g, x, np.size(e[f"b{n - 1}"]))
    return g.op("Add", g.op("Mul", x, g.c(float(e["desvio_y"]))), g.c(float(e["media_y"])))


def _vizinhos(g: Conta, x: str, e: Estado, m: dict[str, Any]) -> str:
    """O arquivo leva as linhas de treino: são elas o modelo. A tela avisa (RF-1032)."""
    linhas = e["x"].astype(float)
    soma = g.op("Add", g.op("ReduceSum", g.op("Mul", x, x), g.i(1), keepdims=1), g.c((linhas**2).sum(1)[None]))
    d = g.op("Max", g.op("Sub", soma, g.op("Mul", g.c(2.0), g.op("MatMul", x, g.c(linhas.T)))), g.c(0.0))
    # O TopK desempata pela posição menor, igual à ordenação estável de ``mais_perto``.
    d = g.op("Round", g.op("Div", d, g.c(passo_vizinhos(e))))
    quais = g.ops("TopK", d, g.i(int(e["k"])), saidas=2, axis=1, largest=0, sorted=1)[1]
    y = np.eye(len(m["classes"]))[e["y"].astype(int)] if m["tarefa"] == "classificar" else e["y"].astype(float)[:, None]
    return g.op("ReduceMean", g.op("Gather", g.c(y), quais, axis=0), g.i(1), keepdims=0)


METODOS: dict[str, Callable[[Conta, str, Estado, dict[str, Any]], str]] = {
    "arvore": _arvores, "floresta": _arvores, "boosting": _boosting, "bayes": _bayes, "linear": _linear, "rede": _rede, "vizinhos": _vizinhos,
}  # fmt: skip


def _colunas(g: Conta, preparo: list[dict[str, Any]]) -> tuple[list[Any], str]:
    entradas, partes = [], []
    for p in preparo:
        n = p["coluna"]
        numero = p["tipo"] == "numero"
        entradas.append(entrada(n, T.DOUBLE if numero else T.STRING, ["casos", 1]))
        if numero:
            partes.append(g.op("Where", g.op("IsNaN", n), g.c([[p["meio"]]]), n))
        else:  # valor nunca visto vira tudo zero, como na Arqueia
            o = g.op("OneHotEncoder", n, dom="ai.onnx.ml", cats_strings=[str(q) for q in p["valores"]], zeros=1)
            partes.append(g.op("Cast", g.op("Reshape", o, g.i(-1, len(p["valores"]))), to=T.DOUBLE))
    return entradas, g.op("Concat", *partes, axis=1)


def saidas(m: dict[str, Any]) -> tuple[str, str]:
    """Os nomes do que sai. Se uma coluna da pessoa já se chama assim, a saída muda de nome."""
    colunas = {p["coluna"] for p in m["preparo"]}
    return tuple(f"{n}_do_modelo" if n in colunas else n for n in ("resposta", "chances"))  # type: ignore[return-value]


def _saida(g: Conta, m: dict[str, Any], s: str) -> list[Any]:
    resposta, chances = saidas(m)
    if m["tarefa"] != "classificar":
        g.op("Reshape", s, g.i(-1), saida=resposta)
        return [entrada(resposta, T.DOUBLE, ["casos"])]
    n, foco = len(m["classes"]), m["foco"]
    if n == 2:
        sim = g.op("GreaterOrEqual", g.op("Gather", s, g.um(foco), axis=1), g.c(float(m["corte"])))
        qual = g.op("Where", sim, g.um(foco), g.um(1 - foco))
    else:
        qual = g.op("ArgMax", s, axis=1, keepdims=0)
    g.op("Gather", g.textos("classes", [str(c) for c in m["classes"]]), qual, saida=resposta)
    g.op("Identity", s, saida=chances)
    return [entrada(resposta, T.STRING, ["casos"]), entrada(chances, T.DOUBLE, ["casos", n])]


def montar(m: dict[str, Any], estados: dict[str, Estado], notas: dict[str, str]) -> bytes:
    g, v = Conta(), {}
    entradas, colunas = _colunas(g, m["preparo"])
    for p in m["pecas"]:
        de, t = [v[q] for q in p["de"]], p["tipo"]
        if t == "colunas":
            v[p["id"]] = colunas
        elif t == "escala":
            e = estados[p["id"]]
            v[p["id"]] = g.op("Div", g.op("Sub", de[0], g.c(e["media"])), g.c(e["desvio"]))
        elif t == "votacao":
            v[p["id"]] = g.op("Div", g.op("Sum", *de), g.c(float(len(de))))
        elif t == "decisao":
            v[p["id"]] = de[0]
        else:
            v[p["id"]] = METODOS[t](g, de[0], estados[p["id"]], m)
    return g.fechar("arqueia_tabela", entradas, _saida(g, m, v[m["pecas"][-1]["id"]]), notas)
