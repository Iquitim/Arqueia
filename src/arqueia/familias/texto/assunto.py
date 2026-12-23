"""A trava de assunto: mede quanto de um pedido o SLM que decide já viu, antes de confiar na escolha dele.

O softmax sempre soma 100%, mesmo quando nenhuma opção serve. Por isso a chance sozinha não diz “não sei”.
Aqui só entram textos e saem motivos: nada depende do agente nem da tela.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

SEI, DUVIDA, NAO_SEI = "sei", "duvida", "nao_sei"
FORA = "Fora do assunto"
CORTE = 0.5  # parte das palavras com conteúdo que precisa ser conhecida (specs/008, pesquisa)
RAIZ = 5  # letras: atraso, atrasar e atrasado contam como a mesma palavra
MINIMO_CONHECIDO = 0.4  # dos tokens do pedido, quantos o vocabulário do modelo precisa ter
# Aparecem em qualquer assunto, então não provam nada.
COMUNS = frozenset(
    ["a", "o", "e", "as", "os", "um", "uma", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "que", "com", "para", "por", "pra", "pro", "qual", "quais", "quanto", "quantos", "quantas", "quanta", "quem", "como", "onde", "quando", "me", "te", "se", "eu", "voce", "ele", "ela", "isso", "esta", "este", "esse", "essa", "sao", "foi", "for", "ser", "estar", "tem", "ter", "ha", "mais", "menos", "muito", "ao", "aos", "sobre", "meu", "minha", "seu", "sua", "nosso", "diz", "diga", "fala", "conta", "mostra", "mostre", "quero", "ver", "saber", "agora", "hoje", "favor", "oi", "entao", "ai", "mim", "nao", "sim", "ou", "vai", "vou", "ir", "fazer", "faz", "faco", "pode", "posso", "devo", "dar", "preciso", "precisa", "ta", "estao", "tudo", "todo", "cada", "so", "ja", "la", "aqui", "ate", "entre", "depois", "antes"]
)


def simples(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texto).lower()) if not unicodedata.combining(c))


def conteudo(texto: str) -> list[str]:
    """As palavras que dizem do que o pedido trata."""
    return [p for p in re.findall(r"\w+", simples(texto)) if p not in COMUNS and len(p) > 1]


def raizes(textos: Iterable[str]) -> set[str]:
    return {p[:RAIZ] for t in textos for p in conteudo(t)}


def conhece(texto: str, assunto: set[str]) -> tuple[float, list[str]]:
    """(parte conhecida, palavras estranhas). Números não contam contra: eles são valores, e não assunto."""
    ps = conteudo(texto)
    estranhas = [p for p in ps if p[:RAIZ] not in assunto and not p.isdigit()]
    return (1 - len(estranhas) / len(ps) if ps else 1.0), list(dict.fromkeys(estranhas))


def situacao(escolha: str, chance: float, sabe: float, parte: float, confianca: float, livres: Iterable[str] = ()) -> str:
    """Sei, estou em dúvida ou não sei. ``confianca`` vai de 0 a 1. ``livres``: opções que valem com qualquer palavra, como guardar uma anotação ou conversar."""
    if escolha in livres:
        parte, sabe = 1.0, 1.0
    if parte == 0 or escolha == FORA and chance >= confianca:
        return NAO_SEI
    return DUVIDA if escolha == FORA or chance < confianca or sabe < MINIMO_CONHECIDO or parte < CORTE else SEI


__all__ = ["CORTE", "DUVIDA", "FORA", "MINIMO_CONHECIDO", "NAO_SEI", "SEI", "conhece", "conteudo", "raizes", "situacao"]
