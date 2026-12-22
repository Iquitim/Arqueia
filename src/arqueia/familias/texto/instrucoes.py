"""O prompt de sistema de um SLM: a coluna instrução vira o começo de cada linha estudada, e o prompt entra no mesmo lugar na hora de usar.

Um modelo pequeno só segue o que estudou. Por isso este módulo também diz o que há de estranho em um prompt.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.dominio.entradas import COLUNAS_INSTRUCAO
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.texto.amostragem import softmax
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.pedacos import Dicionario

MARCA = "Instrução:"
MAX_GUARDADAS = 60
_NEGA = re.compile(r"\b(não|nao|nunca|sem|jamais|nem|evite|evitar)\b", re.I)
Linha = tuple[str, str, str]


def _so_uma(t: Any) -> str:
    return " ".join(str(t).split())


def abrir(instrucao: str) -> str:
    """Como a instrução aparece para o modelo, no treino e no uso."""
    i = _so_uma(instrucao).rstrip(". ")
    return f"{MARCA} {i}. " if i else ""


def compor(instrucao: str, texto: str) -> str:
    return abrir(instrucao) + texto


def linhas(t: Tabela) -> list[Linha]:
    if falta := next((c for c in COLUNAS_INSTRUCAO if c not in t.nomes), None):
        raise ErroArqueia(f"Os textos com instrução precisam das colunas {', '.join(COLUNAS_INSTRUCAO[:2])} e {COLUNAS_INSTRUCAO[2]}. Falta {falta}.")
    q = [tuple(map(_so_uma, l)) for l in zip(*(t.col[c].tolist() for c in COLUNAS_INSTRUCAO), strict=True)]
    return [l for l in q if l[1] or l[2]]  # type: ignore[misc]


def em_texto(l: Linha) -> str:
    return compor(l[0], " ".join(p for p in l[1:] if p))


def ler(arq: Path) -> tuple[str, list[Linha]]:
    """(texto para o treino, linhas com instrução). Um dado de texto puro não tem linhas."""
    if arq.suffix != ".npz":
        return arq.read_text(encoding="utf-8"), []
    ls = linhas(Tabela.ler(arq))
    return "\n".join(map(em_texto, ls)) + "\n", ls


def resumir(ls: list[Linha]) -> dict[str, Any] | None:
    """O que o modelo precisa lembrar sobre as instruções que estudou."""
    if not ls:
        return None
    conta: dict[str, int] = {}
    for i, _, _ in ls:
        conta[i.rstrip(". ")] = conta.get(i.rstrip(". "), 0) + 1
    sem = conta.pop("", 0)
    return {"lista": sorted(([k, n] for k, n in conta.items()), key=lambda q: (-q[1], q[0]))[:MAX_GUARDADAS], "sem": sem, "total": len(ls)}


def analisar(prompt: str, estudou: dict[str, Any] | None, dic: Dicionario, contexto: int, texto: str = "") -> dict[str, Any]:
    """O que a tela avisa sobre um prompt, antes de usar."""
    p = _so_uma(prompt).rstrip(". ")
    conhece = {str(i).lower(): str(i) for i, _ in (estudou or {}).get("lista", [])}
    igual = p.lower() in conhece
    dentro = [i for i in conhece if re.search(rf"(?<!\w){re.escape(i)}(?!\w)", p.lower())]
    # Uma instrução que faz parte de outra maior não conta duas vezes: “curto” dentro de “bem curto”.
    dentro = [i for i in dentro if not any(i != j and i in j for j in dentro)]
    n = len(dic.codificar(abrir(prompt)))
    avisos = []
    if p and not estudou:
        avisos.append("Este SLM não estudou instruções. O prompt entra como começo do texto, e ele não sabe obedecer.")
    elif p and not igual:
        novas = list(dict.fromkeys(q for q in dic.cortar(p) if q.strip() and q not in dic.indice))[:6]
        if novas:
            avisos.append(f"Ele nunca viu {'a palavra' if len(novas) == 1 else 'as palavras'} {', '.join(f'“{q}”' for q in novas)}, e vai ignorar esse pedaço.")
        if len(dentro) > 1:
            avisos.append("Há duas instruções juntas. Ele estudou uma de cada vez e tende a seguir só uma.")
        if _NEGA.search(p):
            avisos.append("Há uma negação. Ele costuma fazer justamente o que foi negado. Peça o que quer, e não o que não quer.")
        if not dentro and not novas:
            avisos.append("Esta instrução não está entre as que ele estudou. O resultado pode não mudar.")
    usa = n + len(dic.codificar(texto))
    if usa >= contexto:
        avisos.append(f"O prompt e o texto somam {usa} tokens, e a janela tem {contexto}. O começo, onde está a instrução, fica de fora.")
    return {"tokens": n, "contexto": contexto, "sobram": max(0, contexto - usa), "estudou": bool(estudou), "conhecida": igual, "avisos": avisos if p else []}


def _custo(m: ModeloTexto, dic: Dicionario, comeco: str, resposta: str) -> float:
    a = dic.codificar(comeco)
    b = dic.codificar(f"{comeco} {resposta}")[len(a) :]
    ids = (a + b)[-m.contexto - 1 :]
    n = min(len(b), len(ids) - 1)
    p = softmax(m.ida(np.array([ids[:-1]], np.int64))[0])
    return float(-np.log(np.maximum(p[-n:][np.arange(n), ids[-n:]], 1e-12)).mean())


def prova(m: ModeloTexto, dic: Dicionario, ls: list[Linha], maximo: int = 40) -> dict[str, Any] | None:
    """Em textos que ele não estudou: a resposta certa fica mais provável com a instrução certa do que com todas as outras?"""
    todas = list(dict.fromkeys(l[0] for l in ls if l[0]))[:6]
    casos = [l for l in ls if l[0] in todas and l[1] and l[2]][:maximo]
    if len(todas) < 2 or len(casos) < 5:
        return None
    certos = sum(all(_custo(m, dic, compor(i, e), r) < _custo(m, dic, compor(j, e), r) for j in todas if j != i) for i, e, r in casos)
    return {"certos": certos, "total": len(casos), "outras": len(todas) - 1}


__all__ = ["abrir", "analisar", "compor", "em_texto", "ler", "linhas", "prova", "resumir"]
