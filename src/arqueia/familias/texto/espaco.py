"""O espaço vetorial: os embeddings do modelo, vistos de um ângulo que cabe na tela."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia
from arqueia.familias.texto.modelo import ModeloTexto

MAX_PONTOS = 1500
EIXOS = 3


def eixos(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(centro, direções, parte da variação em cada uma). São as direções em que os pontos mais se espalham."""
    centro = x.mean(0)
    _, s, v = np.linalg.svd(x - centro, full_matrices=False)
    v = v[:EIXOS]
    # O sinal de cada direção é arbitrário. Fixá-lo faz o desenho sair igual toda vez.
    v = v * np.where(v[np.arange(len(v)), np.abs(v).argmax(1)] < 0, -1, 1)[:, None]
    return centro, v, (s**2 / max(float((s**2).sum()), 1e-12))[:EIXOS]


def _tabela(m: ModeloTexto) -> tuple[str, np.ndarray]:
    p = next((q for q in m.pecas if q["tipo"] == "embedding"), None)
    if p is None:
        raise ErroArqueia("Este modelo não tem a peça Embedding, então não há espaço para mostrar.")
    return p["id"], m.w[f"{p['id']}.tabela"].astype(np.float64)


def _em_tres(q: np.ndarray) -> list[Any]:
    """Modelos com menos de três direções ficam com zero nas que faltam."""
    return np.round(np.pad(q, ((0, 0), (0, EIXOS - q.shape[1]))), 4).tolist()


def mapa(m: ModeloTexto, nomes: list[str], semente: int = 1, inicio: np.ndarray | None = None) -> dict[str, Any]:
    """Todos os tokens do vocabulário como pontos. A posição guarda o máximo de variação possível em três números.

    ``inicio``: os vetores de partida, quando não foram sorteados (fine-tuning). Na resposta, são os mesmos tokens antes do treino, vistos pelas mesmas direções: assim dá para comparar um com o outro.
    """
    peca, tab = _tabela(m)
    n = min(len(tab), MAX_PONTOS)  # o vocabulário vai do mais ao menos usado
    centro, v, parte = eixos(tab[:n])
    antes = (m.tabela_inicial(semente) if inicio is None else inicio)[:n].astype(np.float64)
    solto = antes - antes.mean(0)
    q = solto @ v.T
    return {
        "peca": peca, "pontos": _em_tres((tab[:n] - centro) @ v.T), "inicio": _em_tres(q), "nomes": nomes[:n], "comeco": _comeco(tab[:n], nomes[:n]), "total": len(tab), "d": tab.shape[1],
        "variacao": np.round(parte, 4).tolist(), "variacao_inicio": np.round((q**2).sum(0) / max(float((solto**2).sum()), 1e-12), 4).tolist(),
        "tamanho": [round(float(np.linalg.norm(x, axis=1).mean()), 3) for x in (antes, tab[:n])],
    }


def _comeco(tab: np.ndarray, nomes: list[str]) -> int:
    """Por onde começar a olhar: a palavra com os três vizinhos mais parecidos, que é onde o mapa mais diz alguma coisa."""
    ps = [i for i, n in enumerate(nomes) if len(n) > 2 and n.isalpha()]
    if len(ps) < 4:
        return 0
    u = tab[ps] / (np.linalg.norm(tab[ps], axis=1, keepdims=True) + 1e-9)
    c = u @ u.T
    np.fill_diagonal(c, -2)
    return ps[int(np.sort(c, axis=1)[:, -3:].mean(1).argmax())]


def _vizinhos(tab: np.ndarray, nomes: list[str], i: int, quantos: int) -> dict[str, Any]:
    u = tab / (np.linalg.norm(tab, axis=1, keepdims=True) + 1e-9)
    c = u @ u[i]
    ordem = [int(j) for j in np.argsort(-c, kind="stable") if j != i]
    return {"vizinhos": [[j, nomes[j], round(float(c[j]), 4)] for j in ordem[: min(quantos, max(1, len(ordem) // 2))]], "longe": [[j, nomes[j], round(float(c[j]), 4)] for j in ordem[::-1][:3]]}


def perto(m: ModeloTexto, nomes: list[str], i: int, semente: int = 1, quantos: int = 12, inicio: np.ndarray | None = None) -> dict[str, Any]:
    """Os mais próximos pela similaridade de cosseno entre as listas inteiras, e não pela distância no desenho. Agora e antes do treino."""
    _, tab = _tabela(m)
    if not 0 <= i < len(tab):
        raise ErroArqueia("O modelo não conhece este token.")
    return {"i": i, "nome": nomes[i], **_vizinhos(tab, nomes, i, quantos), "antes": _vizinhos((m.tabela_inicial(semente) if inicio is None else inicio).astype(np.float64), nomes, i, quantos)}


def frase(m: ModeloTexto, ids: list[int], nomes: list[str], fora: list[str], maximo: int = 48) -> dict[str, Any]:
    """O caminho de cada token da frase, de peça em peça, sempre nas mesmas direções.

    Cada altura é posta na mesma escala antes de desenhar, porque os números crescem de peça em peça e o que importa é a direção.
    """
    if not ids:
        raise ErroArqueia("Escreva ao menos uma palavra.")
    ids = ids[-min(m.contexto, maximo) :]
    ver: dict[str, dict[str, Any]] = {}
    m.ida(np.array([ids]), frozenset(fora), ver)
    alturas = [(p["id"], ver[p["id"]]["sai"][0].astype(np.float64)) for p in m.pecas if p["tipo"] not in ("tokenizador", "proxima")]
    alturas = [(i, x / (float(np.sqrt((x**2).mean())) + 1e-9)) for i, x in alturas]
    centro, v, parte = eixos(np.concatenate([x for _, x in alturas]))
    return {
        "ids": ids, "pedacos": [nomes[i] for i in ids], "variacao": np.round(parte, 4).tolist(), "d": m.d,
        "alturas": [{"id": i, "pontos": _em_tres((x - centro) @ v.T), "parecidos": _proximo(x)} for i, x in alturas],
    }


def _proximo(x: np.ndarray) -> list[list[Any]]:
    """Para cada token, qual outro da frase está mais parecido com ele naquela altura."""
    if len(x) < 2:
        return [[0, 1.0]]
    u = x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9)
    c = u @ u.T
    np.fill_diagonal(c, -2)
    return [[int(q.argmax()), round(float(q.max()), 3)] for q in c]
