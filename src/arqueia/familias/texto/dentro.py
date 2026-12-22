"""Por dentro do modelo de texto: o que cada peça recebeu, calculou e entregou para uma frase."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia
from arqueia.familias.texto.amostragem import Amostragem, cortar, softmax
from arqueia.familias.texto.modelo import COM_CORPO, ModeloTexto

MAX_COLUNAS = 64  # números por token mostrados na tela
MAX_PEDACOS = 48
SEM_CORTE = Amostragem(1.0)


def lista(a: np.ndarray, casas: int = 3) -> list[Any]:
    return np.round(a.astype(np.float64), casas).tolist()


def _melhores(p: np.ndarray, fica: np.ndarray, nomes: list[str], n: int = 8) -> list[list[Any]]:
    """[token, chance depois dos cortes, número dele, chance antes dos cortes]. A última nunca é zero para quem foi cortado, e é assim que a tela o reconhece."""
    ordem = np.argsort(-p, kind="stable")[:n]
    return [[nomes[i], round(float(fica[i]), 5), int(i), max(round(float(p[i]), 5), 0 if fica[i] else 1e-5)] for i in ordem]


def _palpite(m: ModeloTexto, x: np.ndarray, nomes: list[str]) -> list[Any]:
    """O que o modelo diria se parasse nesta peça: aplica a normalização final e a saída ao que há aqui."""
    norma = next((m.corpo[p["id"]] for p in m.pecas if p["tipo"] == "norma" and p["id"] in m.fim["de"]), None)
    h = norma.ida(x) if norma else x
    p = softmax((h @ m.tabela_saida() + m.w[f"{m.fim['id']}.vies"])[0])
    return [[nomes[int(q.argmax())], round(float(q.max()), 4)] for q in p]


def olhar(m: ModeloTexto, ids: list[int], nomes: list[str], fora: list[str], a: Amostragem = SEM_CORTE) -> dict[str, Any]:
    """Resumo da frase inteira: uma faixa por peça, os olhares da atenção e o palpite em cada altura."""
    if not ids:
        raise ErroArqueia("Escreva ao menos uma palavra.")
    ids = ids[-min(m.contexto, MAX_PEDACOS) :]
    ver: dict[str, dict[str, Any]] = {}
    z = m.ida(np.array([ids]), frozenset(fora), ver)[0]
    faixas = []
    for p in m.pecas:
        v = ver.get(p["id"], {})
        if p["tipo"] in ("tokenizador", "proxima"):
            continue
        x = v["sai"]
        f: dict[str, Any] = {"id": p["id"], "tipo": p["tipo"], "de": p["de"], "sai": lista(x[0, :, :MAX_COLUNAS], 2), "ligada": p["id"] not in fora}
        if "atencao" in v:
            f["atencao"] = lista(v["atencao"][0])
        faixas.append((f, x))
    for f, x in faixas:  # depois da ida, porque a normalização final guarda a própria conta
        f["palpites"] = _palpite(m, x, nomes)
    p = softmax(z, a.temperatura)
    fica = cortar(p, a)
    return {
        "ids": ids, "pedacos": [nomes[i] for i in ids], "d": m.d, "faixas": [f for f, _ in faixas],
        "proximos": [_melhores(q, f, nomes) for q, f in zip(p, fica, strict=True)], "ficaram": [int(n) for n in (fica > 0).sum(-1)], "diz": [nomes[int(q.argmax())] for q in p],
    }


def conta(m: ModeloTexto, ids: list[int], nomes: list[str], fora: list[str], peca: str, pos: int, cabeca: int, a: Amostragem) -> dict[str, Any]:
    """Os números de uma peça para um token da frase, prontos para mostrar a fórmula preenchida."""
    ids = ids[-min(m.contexto, MAX_PEDACOS) :]
    p = next((q for q in m.pecas if q["id"] == peca), None)
    if p is None:
        raise ErroArqueia("Esta peça não faz parte do modelo treinado.")
    pos = max(0, min(pos, len(ids) - 1))
    ver: dict[str, dict[str, Any]] = {}
    z = m.ida(np.array([ids]), frozenset(fora) - {peca}, ver)[0]
    v, t = ver.get(peca, {}), p["tipo"]
    out: dict[str, Any] = {"tipo": t, "pedacos": [nomes[i] for i in ids], "pos": pos, "d": m.d, "ids": ids}
    if t == "tokenizador":
        out["vocabulario"] = m.vocab
    elif t == "embedding":
        tab = m.w[f"{peca}.tabela"]
        out |= {"forma": list(tab.shape), "linha": lista(tab[ids[pos]]), "posicao": lista(m.w[f"{peca}.posicao"][pos]) if p["params"]["posicao"] == "aprendida" else None, "soma": lista(v["sai"][0, pos]), "parecidos": _parecidos(tab, ids[pos], nomes)}
    elif t == "somar":
        out |= {"partes": [lista(ver[q]["sai"][0, pos]) for q in p["de"]], "soma": lista(v["sai"][0, pos])}
    elif t == "proxima":
        x, pr = v["sai"][0, pos], softmax(z[pos], a.temperatura)
        fica, y = cortar(pr, a), z[pos].astype(np.float64)
        out |= {"entra": lista(x), "forma": list(m.tabela_saida().T.shape), "temperatura": 0 if a.certa else a.temperatura, "top_k": a.top_k, "top_p": a.top_p, "corta": a.corta, "ficaram": int((fica > 0).sum()),
                "soma_exp": 1.0 if a.certa else float(np.exp((y - y.max()) / a.temperatura).sum()),
                "maior": float(z[pos].max()), "itens": [[n, c, round(float(z[pos][i]), 3), antes] for n, c, i, antes in _melhores(pr, fica, nomes, 10)]}
    else:
        out |= _conta_corpo(m, p, v, pos, cabeca, ver[p["de"][0]]["sai"])
    return out


def _conta_corpo(m: ModeloTexto, p: dict[str, Any], v: dict[str, Any], pos: int, cabeca: int, antes: np.ndarray) -> dict[str, Any]:
    i, t = p["id"], p["tipo"]
    out: dict[str, Any] = {"antes": lista(antes[0, pos]), "sai": lista(v["sai"][0, pos])}
    if "norma_rms" in v:
        out["norma"] = {"entra": lista(v["norma_entra"][0, pos]), "rms": round(float(v["norma_rms"][0, pos, 0]), 4), "ganho": lista(v["norma_ganho"]), "quando": p["params"].get("norma", "")}
    if t in COM_CORPO:
        out |= {"entra": lista(v["entra"][0, pos]), "ramo": lista(v["ramo"][0, pos]), "atalho": p["params"]["atalho"]}
    if t == "atencao":
        h = max(0, min(cabeca, v["q"].shape[1] - 1))
        a = v["atencao"][0, h]
        s = np.where(np.isfinite(v["notas"][0, h]), v["notas"][0, h], 0)
        out |= {
            "cabeca": h, "cabecas": int(v["q"].shape[1]), "dh": int(v["q"].shape[-1]), "q": lista(v["q"][0, h]), "k": lista(v["k"][0, h]), "v": lista(v["v"][0, h]),
            "notas": lista(s), "pesos": lista(a, 4), "saida": lista(a @ v["v"][0, h]), "rotativa": m.rotativa,
        }
    elif t == "densa":
        out |= {"largura": int(v["antes_curva"].shape[-1]), "ativacao": p["params"]["ativacao"], "antes_curva": lista(v["antes_curva"][0, pos]), "depois_curva": lista(v["depois_curva"][0, pos]), "pesos_a": lista(m.w[f"{i}.a"][:, :MAX_COLUNAS * 2].T), "vies": lista(m.w[f"{i}.ab"])}
        if "porta" in v:
            out["porta"] = lista(v["porta"][0, pos])
    elif t == "vizinhanca":
        j = int(p["params"]["janela"])
        x = v["entra"][0]
        partes = [float(np.linalg.norm(x[pos - q] @ m.w[f"{i}.m{q}"])) if pos >= q else 0.0 for q in range(j)]
        out |= {"janela": j, "partes": [round(q, 3) for q in partes], "antes_curva": lista(v["antes_curva"][0, pos]), "depois_curva": lista(v["depois_curva"][0, pos])}
    return out


def _parecidos(tab: np.ndarray, i: int, nomes: list[str]) -> list[list[Any]]:
    """Tokens com a lista de números mais parecida, pelo cosseno do ângulo."""
    n = tab / (np.linalg.norm(tab, axis=1, keepdims=True) + 1e-9)
    c = n @ n[i]
    return [[nomes[j], round(float(c[j]), 3)] for j in np.argsort(-c) if j != i][:6]
