"""O SLM que decide: lê um pedido e escolhe uma opção. É a mesma ideia do *function calling* dos modelos grandes.

Cada opção é um token especial do vocabulário. A sequência é ``pedido → [opção]``, e a única posição que conta no erro
é a da opção. Por isso o softmax sobre esses tokens já é a chance de cada escolha.

Quem decide é um comitê: três redes de mesmo desenho, com sementes diferentes, e vale a média das chances. Uma rede só
oscila muito com o sorteio. Os modelos de uma rede, feitos antes da 0.2.3, continuam valendo.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from typing import Any

import numpy as np

from arqueia.dominio.entradas import COLUNAS_DECISAO, MIN_EXEMPLOS, MIN_JEITOS
from arqueia.dominio.receita import OMITE_DECISOES
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import assunto
from arqueia.familias.texto.amostragem import softmax
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.pedacos import Dicionario
from arqueia.familias.texto.treino import Corpus

SEPARA = "→"
CONVERSAR = "Conversar"
FORA = assunto.FORA
SEM_BLOCO = (CONVERSAR, FORA)  # opções que não usam bloco nenhum
COMITE = 3  # redes com sementes diferentes, que decidem pela média (specs/008, pesquisa)
CORRECAO = "correção"
COLUNAS = COLUNAS_DECISAO
ACERTO = "acerto"  # a pessoa gostou da escolha
PROVA = "reservado"  # avaliação guardada para a prova: nunca é estudada
PESOS = {CORRECAO: 6, ACERTO: 3}  # quantos exemplos vale cada avaliação; o 3 foi medido (specs/006, pesquisa)

Linha = tuple[str, str, str]


def linhas(t: Tabela) -> list[Linha]:
    """As linhas da tabela de exemplos. ``origem`` é opcional: diz se a frase veio de um molde ou de uma correção."""
    falta = next((c for c in COLUNAS[:2] if c not in t.nomes), None)
    if falta:
        raise ErroArqueia(f"Os exemplos de decisão precisam das colunas pedido e usar. Falta {falta}.")
    vazio = np.full(t.n, "")
    return [(str(a), " ".join(str(b).split()), str(c)) for a, b, c in zip(t.col["pedido"], t.col["usar"], t.col.get("origem", vazio), strict=True)]


def limpar(texto: str) -> str:
    """Minúsculas e sem acentos: “Quais vão atrasar?” e “quais vao atrasar” são o mesmo pedido."""
    return assunto.simples(texto).replace("?", " ").replace("!", " ").strip()


def _grupo(l: Linha) -> str:
    """Frases do mesmo molde ficam na mesma parte. Senão, a prova repetiria o estudo com outro nome no meio."""
    return l[2] if l[2].startswith("molde") else limpar(l[0])


def dividir(linhas: list[Linha]) -> tuple[list[Linha], list[Linha], list[Linha]]:
    """80% estudo, 10% ajuste e 10% prova final, em cada opção. As avaliações da pessoa vão sempre para o estudo, menos as reservadas, que não entram em parte nenhuma."""
    unicas: dict[str, Linha] = {}
    reservados = {limpar(l[0]) for l in linhas if l[2] == PROVA}
    for l in linhas:
        k = limpar(l[0])
        if k and k not in reservados and l[1].strip() and not (k in unicas and PESOS.get(unicas[k][2], 0) > PESOS.get(l[2], 0)):
            unicas[k] = l
    partes: tuple[list[Linha], list[Linha], list[Linha]] = ([], [], [])
    for r in sorted({l[1] for l in unicas.values()}):
        minhas = [l for l in unicas.values() if l[1] == r]
        partes[0].extend(l for l in minhas for _ in range(PESOS.get(l[2], 0)))
        livres = [l for l in minhas if l[2] not in PESOS]
        grupos = sorted({_grupo(l) for l in livres}, key=lambda g: hashlib.sha256(g.encode()).digest())
        n = max(1, round(len(grupos) / 10)) if len(grupos) >= MIN_JEITOS else 0
        onde = {g: 1 if i < n else 2 if i < 2 * n else 0 for i, g in enumerate(grupos)}
        for l in livres:
            partes[onde[_grupo(l)]].append(l)
    return partes


def dicionario(linhas: list[Linha], rotulos: list[str], modo: str, vocabulario: int) -> Dicionario:
    d = Dicionario.aprender("\n".join(limpar(l[0]) for l in linhas), modo, vocabulario)
    return Dicionario(modo, [*d.lista, SEPARA, *(f"[{r}]" for r in rotulos)], d.juncoes)  # type: ignore[arg-type]


def codificar(dic: Dicionario, texto: str, contexto: int, sep: int) -> list[int]:
    return [i if i < sep else 0 for i in dic.codificar(limpar(texto))][: contexto - 1] + [sep]


def corpus(linhas: list[Linha], modo: str, vocabulario: int, contexto: int, base: dict[str, Any] | None = None) -> tuple[Corpus, dict[str, Any], tuple[list[Linha], ...]]:
    """(tokens, descrição guardada com o modelo, linhas de cada parte). ``base``: o modelo de onde o fine-tuning continua."""
    partes = dividir(linhas)
    rotulos = sorted({l[1] for p in partes for l in p})
    if len(rotulos) < 2 or sum(map(len, partes)) < MIN_EXEMPLOS or not (partes[1] and partes[2]):
        raise ErroArqueia(f"São poucos exemplos de decisão. Traga ao menos duas opções e {MIN_EXEMPLOS} pedidos, com quatro ou mais jeitos de pedir cada uma.")
    if base:
        rotulos, novos = base["decisoes"]["rotulos"], [r for r in rotulos if r not in base["decisoes"]["rotulos"]]
        if novos:
            raise ErroArqueia(f"O modelo de partida não conhece a opção {novos[0]}. Opções novas mudam o vocabulário: treine do zero.")
        dic = Dicionario.ler(base["dicionario"])
    else:
        dic = dicionario(partes[0], rotulos, modo, vocabulario)
    sep = len(dic.lista) - len(rotulos) - 1

    def fileiras(p: list[Linha]) -> np.ndarray:
        out = np.full((len(p), contexto + 1), -1, np.int64)
        for q, l in zip(out, p, strict=True):
            ids = [*codificar(dic, l[0], contexto, sep), sep + 1 + rotulos.index(l[1])]
            q[: len(ids)] = ids
        return out

    a, b, c = (fileiras(p) for p in partes)
    return Corpus(a, b, c, vocab=len(dic.lista), fileiras=True, dic=dic, rotulo0=sep + 1, omite=OMITE_DECISOES / 100), {"rotulos": rotulos, "sep": sep, "exemplos": [len(p) for p in partes], "assunto": sorted(assunto.raizes(l[0] for p in partes for l in p if l[1] != FORA))}, partes


def chances(redes: ModeloTexto | Sequence[ModeloTexto], dic: Dicionario, d: dict[str, Any], texto: str, vale: set[str] | None = None) -> dict[str, Any]:
    """A chance de cada opção. ``vale``: só as que existem agora; as outras saem antes do softmax. Com várias redes, vale a média."""
    redes = [redes] if isinstance(redes, ModeloTexto) else redes
    m = redes[0]
    ids = codificar(dic, texto, m.contexto, d["sep"])
    z = np.stack([q.ida(np.array([ids], np.int64))[0, -1, d["sep"] + 1 :] for q in redes]).astype(np.float64)
    fora = [i for i, r in enumerate(d["rotulos"]) if vale is not None and r not in vale]
    if len(fora) == z.shape[1]:
        return {"opcoes": [], "desconhecidas": [], "sabe": 0.0}
    z[:, fora] = -np.inf
    p = softmax(z).mean(0)
    ordem = [i for i in np.argsort(-p, kind="stable") if i not in fora]
    ps = dic.cortar(limpar(texto))[: m.contexto - 1]
    novas = [q for q, i in zip(ps, ids, strict=False) if i == 0]
    return {"opcoes": [[d["rotulos"][i], round(float(p[i]), 4)] for i in ordem], "desconhecidas": list(dict.fromkeys(novas))[:8], "sabe": 1 - len(novas) / max(1, len(ps))}


def conhecidas(dic: Dicionario, d: dict[str, Any]) -> set[str]:
    """As palavras do assunto que o modelo estudou. Os de antes da 0.2.3 não guardavam a lista: vale o vocabulário deles."""
    return set(d["assunto"]) if "assunto" in d else assunto.raizes(dic.lista[1 : d["sep"]])


def prova(redes: ModeloTexto | Sequence[ModeloTexto], dic: Dicionario, d: dict[str, Any], linhas: list[Linha]) -> dict[str, Any]:
    """Pedidos que ele nunca estudou, um por um. ``d["prova"]`` guarda todas as respostas, para comparar versões pedido a pedido."""
    casos, d["prova"] = [], []
    for p, r, _ in linhas:
        o = chances(redes, dic, d, p)["opcoes"][0]
        casos.append({"comeco": p, "escreveu": f"{o[0]}, {100 * o[1]:.0f}%", "certo": o[0] == r, "era": r})
        d["prova"].append([p, r, o[0]])
    casos.sort(key=lambda q: q["certo"])
    return {"certos": sum(q["certo"] for q in casos), "total": len(casos), "casos": casos[:12]}


__all__ = ["ACERTO", "COLUNAS", "COMITE", "CONVERSAR", "CORRECAO", "FORA", "PROVA", "SEM_BLOCO", "chances", "codificar", "conhecidas", "corpus", "limpar", "linhas", "prova"]
