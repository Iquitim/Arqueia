"""Previsão de um modelo de tabela a partir do arquivo aberto da Arqueia. Só depende do NumPy.

Este arquivo acompanha todo modelo exportado. Ele não carrega código: só lê números.
"""

from __future__ import annotations

import json

import numpy as np


def preparar(preparo, casos):
    """Lista de casos (dicionários) → matriz de números. Vazio vira o valor do meio; tipo vira colunas de 0 e 1."""
    cols = []
    for p in preparo:
        vs = [c.get(p["coluna"]) for c in casos]
        if p["tipo"] == "numero":
            x = np.array([np.nan if v in (None, "") else float(v) for v in vs], float)
            cols.append(np.where(np.isnan(x), p["meio"], x))
        else:
            cols += [np.array([float(str(v) == q) for v in vs]) for q in p["valores"]]
    return np.column_stack(cols) if cols else np.zeros((len(casos), 0))


def folhas(a, x):
    """Desce uma árvore com todos os casos ao mesmo tempo e devolve a ponta em que cada um caiu."""
    no = np.zeros(len(x), int)
    while True:
        dentro = a["esq"][no] >= 0
        if not dentro.any():
            return no
        i = np.nonzero(dentro)[0]
        vai = x[i, a["col"][no[i]]] <= a["corte"][no[i]]
        no[i] = np.where(vai, a["esq"][no[i]], a["dir"][no[i]])


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def sigmoide(z):
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))


def duas(p):
    return np.column_stack([1 - p, p])


def separar(e):
    """As árvores ficam guardadas em sequência, com o começo de cada uma em ``ini``."""
    ini = e["ini"]
    return [{k: e[k][a:b] for k in ("esq", "dir", "col", "corte", "valor", "n")} for a, b in zip(ini[:-1], ini[1:], strict=False)]


def bruto_boosting(e, x):
    z = np.tile(np.asarray(e["inicio"], float), (len(x), 1))
    k = z.shape[1]
    for i, a in enumerate(separar(e)):
        z[:, i % k] += float(e["passo"]) * a["valor"][folhas(a, x), 0]
    return z


def notas_bayes(e, x):
    return np.stack([e["prior"][c] - 0.5 * np.sum(np.log(2 * np.pi * e["var"][c]) + (x - e["media"][c]) ** 2 / e["var"][c], 1) for c in range(len(e["prior"]))], 1)


def distancias(e, x):
    return np.sqrt(np.maximum((x**2).sum(1)[:, None] + (e["x"] ** 2).sum(1)[None] - 2 * x @ e["x"].T, 0))


def mais_perto(e, x):
    """Os ``k`` vizinhos de cada caso, do mais perto ao mais longe.

    A distância é arredondada em uma fração ínfima do maior caso do treino, e o empate fica com a linha que vem antes.
    Sem isso, o último algarismo da conta escolheria entre dois vizinhos iguais, e outro programa escolheria diferente.
    """
    passo = passo_vizinhos(e)
    d = np.maximum((x**2).sum(1)[:, None] + (e["x"] ** 2).sum(1)[None] - 2 * x @ e["x"].T, 0)
    return np.argsort(np.round(d / passo), 1, kind="stable")[:, : int(e["k"])]


def passo_vizinhos(e):
    return max(float((e["x"] ** 2).sum(1).max()), 1e-9) * 1e-12


def camadas_rede(e, x):
    """Os números que saem de cada camada, da entrada à saída, antes da curva final."""
    out = [x]
    n = int(e["camadas"])
    for i in range(n):
        z = out[-1] @ e[f"w{i}"] + e[f"b{i}"]
        out.append(np.maximum(z, 0) if i < n - 1 else z)
    return out


def metodo(tipo, e, x, tarefa, classes):
    """Uma peça que aprende: classificação devolve chances (casos, classes); estimativa, um número por caso."""
    c = tarefa == "classificar"
    if tipo in ("arvore", "floresta"):
        v = np.mean([a["valor"][folhas(a, x)] for a in separar(e)], 0)
        return v if c else v[:, 0]
    if tipo == "boosting":
        z = bruto_boosting(e, x)
        return z[:, 0] if not c else duas(sigmoide(z[:, 0])) if z.shape[1] == 1 else softmax(z)
    if tipo == "bayes":
        return softmax(notas_bayes(e, x))
    if tipo == "vizinhos":
        out = []
        for i in range(0, len(x), 512):
            y = e["y"][mais_perto(e, x[i : i + 512])]
            out.append(np.stack([(y == q).mean(1) for q in range(classes)], 1) if c else y.mean(1))
        return np.concatenate(out)
    if tipo == "linear":
        z = x @ e["w"] + e["b"]
        return z[:, 0] if not c else duas(sigmoide(z[:, 0])) if z.shape[1] == 1 else softmax(z)
    if tipo == "rede":
        z = camadas_rede(e, x)[-1]
        return z[:, 0] * float(e["desvio_y"]) + float(e["media_y"]) if not c else duas(sigmoide(z[:, 0])) if z.shape[1] == 1 else softmax(z)
    raise ValueError(f"Peça desconhecida: {tipo}")


def percorrer(modelo, estados, casos):
    """O que sai de cada peça, na ordem. A última entrada é a resposta do modelo."""
    v = {}
    for p in modelo["pecas"]:
        de = [v[q] for q in p["de"]]
        if p["tipo"] == "colunas":
            v[p["id"]] = preparar(modelo["preparo"], casos)
        elif p["tipo"] == "escala":
            v[p["id"]] = (de[0] - estados[p["id"]]["media"]) / estados[p["id"]]["desvio"]
        elif p["tipo"] == "votacao":
            v[p["id"]] = np.mean(de, 0)
        elif p["tipo"] == "decisao":
            v[p["id"]] = de[0]
        else:
            v[p["id"]] = metodo(p["tipo"], estados[p["id"]], de[0], modelo["tarefa"], len(modelo["classes"]))
    return v


def prever(modelo, estados, casos):
    """(resposta, chances). Para estimativas, as chances são ``None``."""
    s = percorrer(modelo, estados, casos)[modelo["pecas"][-1]["id"]]
    if modelo["tarefa"] != "classificar":
        return s, None
    return responder(modelo, s), s


def responder(modelo, chances):
    cl = np.array(modelo["classes"])
    if len(cl) == 2:
        f = modelo["foco"]
        return np.where(chances[:, f] >= modelo["corte"], cl[f], cl[1 - f])
    return cl[chances.argmax(1)]


def carregar(pasta):
    """Lê ``modelo.json`` e ``pesos.npz`` de uma pasta exportada."""
    with open(f"{pasta}/modelo.json", encoding="utf-8") as f:  # noqa: PTH123 (arquivo levado para fora da Arqueia)
        modelo = json.load(f)["modelo"]
    estados = {}
    with np.load(f"{pasta}/pesos.npz", allow_pickle=False) as z:
        for k in z.files:
            i, nome = k.split("/", 1)
            estados.setdefault(i, {})[nome] = z[k]
    return modelo, estados
