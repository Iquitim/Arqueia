"""As contas de um modelo de tabela para um caso, e os desenhos de cada método."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.dominio.tabela import valor
from arqueia.familias.tabela import prever as pv
from arqueia.familias.tabela.modelo import nomes_entradas

MAX_NOS_DESENHO = 600


def l3(a: Any, casas: int = 4) -> Any:
    return np.round(np.asarray(a, float), casas).tolist()


def tipico(preparo: list[dict[str, Any]]) -> dict[str, Any]:
    """O caso do meio: a mediana de cada número e o valor mais comum de cada tipo."""
    return {p["coluna"]: p["meio"] if p["tipo"] == "numero" else p["valores"][0] for p in preparo}


def completar(modelo: dict[str, Any], caso: dict[str, Any]) -> dict[str, Any]:
    out = tipico(modelo["preparo"])
    for p in modelo["preparo"]:
        v = caso.get(p["coluna"])
        if v in (None, ""):
            continue
        if p["tipo"] == "numero":
            try:
                out[p["coluna"]] = float(str(v).replace(",", ".")) if isinstance(v, str) else float(v)
            except ValueError:
                continue
        else:
            out[p["coluna"]] = str(v)
    return out


def _medida(modelo: dict[str, Any], s: np.ndarray, foco: int) -> np.ndarray:
    return s[:, foco] if modelo["tarefa"] == "classificar" else s


def _escala_de(modelo: dict[str, Any], estados: dict[str, Any], peca: dict[str, Any]) -> tuple[np.ndarray, np.ndarray] | None:
    """Média e desvio que a peça recebeu, para mostrar os cortes na medida original."""
    antes = next(p for p in modelo["pecas"] if p["id"] == peca["de"][0])
    m = d = None
    while antes["tipo"] == "escala":
        e = estados[antes["id"]]
        m, d = (e["media"], e["desvio"]) if m is None else (e["media"] + m * e["desvio"], d * e["desvio"])
        antes = next(p for p in modelo["pecas"] if p["id"] == antes["de"][0])
    return None if m is None else (m, d)


def arvore_desenho(a: dict[str, np.ndarray], escala: tuple[np.ndarray, np.ndarray] | None, mistura: np.ndarray | None) -> dict[str, Any]:
    n = min(len(a["esq"]), MAX_NOS_DESENHO)
    corte = a["corte"].copy()
    if escala is not None:
        dentro = a["esq"] >= 0
        c = a["col"][dentro]
        corte[dentro] = corte[dentro] * escala[1][c] + escala[0][c]
    return {"esq": a["esq"][:n].tolist(), "dir": a["dir"][:n].tolist(), "col": a["col"][:n].tolist(), "corte": l3(corte[:n]), "valor": l3(a["valor"][:n]), "n": a["n"][:n].tolist(), "mistura": l3(mistura[:n]) if mistura is not None else None, "cortada": len(a["esq"]) > n}


def desenho(modelo: dict[str, Any], estados: dict[str, Any], peca: str, qual: int = 0) -> dict[str, Any]:
    """O que não depende do caso: a árvore, os pesos, as curvas."""
    p = next(q for q in modelo["pecas"] if q["id"] == peca)
    e, t = estados.get(peca, {}), p["tipo"]
    out: dict[str, Any] = {"tipo": t, "entradas": nomes_entradas(modelo["preparo"]), "classes": modelo["classes"], "tarefa": modelo["tarefa"], "foco": modelo["foco"], "alvo": modelo["alvo"], "corte": modelo["corte"]}
    if t in ("arvore", "floresta", "boosting"):
        ini = e["ini"]
        qual = max(0, min(qual, len(ini) - 2))
        a = pv.separar(e)[qual]
        out |= {"quantas": len(ini) - 1, "qual": qual, "arvore": arvore_desenho(a, _escala_de(modelo, estados, p), e["mistura"][ini[qual] : ini[qual + 1]]), "nos": np.diff(ini).tolist(), "raizes": [int(c) for c in e["col"][ini[:-1]]]}
        if t == "boosting":
            out |= {"inicio": l3(e["inicio"]), "passo": float(e["passo"])}
    elif t == "linear":
        out |= {"w": l3(e["w"], 6), "b": l3(e["b"], 6), "media": l3(e["media"]), "desvio": l3(e["desvio"])}
    elif t == "bayes":
        esc = _escala_de(modelo, estados, p)
        m, dp = e["media"], np.sqrt(e["var"])
        if esc:
            m, dp = m * esc[1] + esc[0], dp * esc[1]
        out |= {"media": l3(m), "dp": l3(dp, 6), "prior": l3(np.exp(e["prior"]))}
    elif t == "rede":
        out |= {"camadas": [l3(e[f"w{i}"], 3) for i in range(int(e["camadas"]))], "vieses": [l3(e[f"b{i}"], 3) for i in range(int(e["camadas"]))]}
    elif t == "vizinhos":
        out |= {"k": int(e["k"]), "guardados": len(e["x"])}
    return out


def _vizinhos(modelo: dict[str, Any], estados: dict[str, Any], p: dict[str, Any], x: np.ndarray) -> dict[str, Any]:
    e = estados[p["id"]]
    d = pv.distancias(e, x)[0]
    perto = np.argsort(d, kind="stable")[: int(e["k"])]
    esc = _escala_de(modelo, estados, p)
    orig = e["x"] * esc[1] + esc[0] if esc else e["x"]
    nomes = nomes_entradas(modelo["preparo"])

    def caso(i: int) -> dict[str, Any]:
        c: dict[str, Any] = {}
        for j, q in enumerate(nomes):
            if q["valor"] is None:
                c[q["coluna"]] = valor(round(float(orig[i, j]), 4))
            elif orig[i, j] > 0.5:
                c[q["coluna"]] = q["valor"]
        return c

    y = e["y"]
    resp = (lambda i: modelo["classes"][int(y[i])]) if modelo["classes"] else (lambda i: valor(float(y[i])))
    amostra = np.linspace(0, len(d) - 1, min(400, len(d))).astype(int)
    return {
        "perto": [{"distancia": round(float(d[i]), 4), "resposta": resp(i), "caso": caso(i), "partes": l3((e["x"][i] - x[0]) ** 2)} for i in perto],
        "raio": round(float(d[perto[-1]]), 4), "nuvem": [[round(float(d[i]), 4), resp(i)] for i in amostra],
    }


def conta(modelo: dict[str, Any], estados: dict[str, Any], caso: dict[str, Any], peca: str) -> dict[str, Any]:
    """Os números de uma peça para um caso."""
    caso = completar(modelo, caso)
    s = pv.percorrer(modelo, estados, [caso])
    p = next(q for q in modelo["pecas"] if q["id"] == peca)
    t, e = p["tipo"], estados.get(peca, {})
    x = s[p["de"][0]] if p["de"] else s[peca]
    out: dict[str, Any] = {"tipo": t, "caso": caso, "entra": l3(np.atleast_2d(x)[0]), "original": l3(pv.preparar(modelo["preparo"], [caso])[0]), "sai": l3(np.atleast_2d(s[peca])[0], 5)}
    if t in ("arvore", "floresta", "boosting"):
        arvs = pv.separar(e)
        pontas = [int(pv.folhas(a, x)[0]) for a in arvs]
        out |= {"pontas": pontas, "votos": [l3(a["valor"][f]) for a, f in zip(arvs, pontas, strict=True)]}
        if t == "boosting":
            k = len(e["inicio"])
            soma = [np.asarray(e["inicio"], float).copy()]
            for i, a in enumerate(arvs):
                z = soma[-1].copy()
                z[i % k] += float(e["passo"]) * a["valor"][pontas[i], 0]
                soma.append(z)
            out["soma"] = l3(np.array(soma)[::k] if k > 1 else np.array(soma), 4)
    elif t == "linear":
        out |= {"parcelas": l3(x[0][:, None] * e["w"], 5), "z": l3(x[0] @ e["w"] + e["b"], 5)}
    elif t == "bayes":
        partes = -0.5 * (np.log(2 * np.pi * e["var"]) + (x[0] - e["media"]) ** 2 / e["var"])
        out |= {"prior": l3(e["prior"]), "partes": l3(partes), "notas": l3(pv.notas_bayes(e, x)[0])}
    elif t == "rede":
        out["camadas"] = [l3(c[0]) for c in pv.camadas_rede(e, x)]
        if modelo["tarefa"] != "classificar":
            out |= {"media_y": float(e["media_y"]), "desvio_y": float(e["desvio_y"])}
    elif t == "vizinhos":
        out |= _vizinhos(modelo, estados, p, x)
    elif t == "escala":
        out |= {"media": l3(e["media"]), "desvio": l3(e["desvio"])}
    elif t == "votacao":
        out["partes"] = [l3(np.atleast_2d(s[q])[0], 5) for q in p["de"]]
    return out


def prever_caso(modelo: dict[str, Any], estados: dict[str, Any], caso: dict[str, Any]) -> dict[str, Any]:
    """Resposta, chances e o quanto cada coluna mudou a resposta em relação ao caso típico."""
    caso, tip, foco = completar(modelo, caso), tipico(modelo["preparo"]), modelo["foco"]
    varios = [caso, *({**caso, c: tip[c]} for c in caso)]
    r, ch = pv.prever(modelo, estados, varios)
    m = _medida(modelo, ch if ch is not None else r, foco if len(modelo["classes"]) == 2 else int(ch[0].argmax()) if ch is not None else 0)
    pesa = [{"coluna": c, "tipico": valor(tip[c]) if not isinstance(tip[c], str) else tip[c], "efeito": round(float(m[0] - m[i + 1]), 5)} for i, c in enumerate(caso)]
    pesa.sort(key=lambda q: -abs(q["efeito"]))
    return {"caso": caso, "resposta": str(r[0]) if ch is not None else round(float(r[0]), 4), "chances": l3(ch[0], 5) if ch is not None else None, "medida": round(float(m[0]), 5), "pesa": pesa}


def mapa(modelo: dict[str, Any], estados: dict[str, Any], a: str, b: str | None, caso: dict[str, Any], lado: int = 36, peca: str | None = None) -> dict[str, Any]:
    """A resposta do modelo ao variar uma ou duas colunas, com as outras no valor do caso."""
    base, pr = completar(modelo, caso), {p["coluna"]: p for p in modelo["preparo"]}

    def eixo(c: str) -> list[Any]:
        p = pr[c]
        return l3(np.linspace(p["min"], p["max"], lado if b else 80)) if p["tipo"] == "numero" else p["valores"]

    xs = eixo(a)
    ys = eixo(b) if b else [None]
    casos = [{**base, a: x, **({b: y} if b else {})} for y in ys for x in xs]
    s = pv.percorrer(modelo, estados, casos)[peca or modelo["pecas"][-1]["id"]]
    foco = modelo["foco"]
    if modelo["tarefa"] == "classificar" and len(modelo["classes"]) > 2:
        z = s.argmax(1).tolist()
    else:
        z = l3(_medida(modelo, s, foco))
    return {"x": xs, "y": ys if b else None, "z": z, "classes": modelo["classes"], "foco": foco, "tarefa": modelo["tarefa"]}
