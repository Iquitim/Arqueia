"""Compara a versão nova de um SLM que decide com a que está em uso, pedido a pedido, antes de trocar uma pela outra.

Duas notas soltas enganam: parte da diferença é sorteio. Aqui as duas respondem aos mesmos pedidos, que nenhuma estudou,
e o que conta é onde uma acertou e a outra errou.
"""

from __future__ import annotations

from math import comb
from typing import Any

from arqueia.dominio.grafo import Grafo
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import decidir as dc
from arqueia.servico.avaliacoes import Avaliacoes
from arqueia.servico.modelos import Modelos, Pronto

MOSTRA = 20
ACASO = 0.05  # acima disto, a diferença é compatível com sorteio


def _guardadas(m: Pronto) -> dict[str, tuple[str, str, bool]]:
    """As respostas da prova, dadas antes de o modelo estudar também a prova: pedido → (pedido, certo, acertou)."""
    return {dc.limpar(p): (p, era, era == disse) for p, era, disse in (m.decisoes or {}).get("prova", [])}


def _reais(m: Pronto, casos: list[tuple[str, str]], vale: set[str]) -> dict[str, tuple[str, str, bool]]:
    if m.dic is None or not m.decisoes:
        return {}
    with m.trava:
        rs = [dc.chances(m.redes, m.dic, m.decisoes, p, vale)["opcoes"] for p, _ in casos]
    return {dc.limpar(p): (p, u, bool(r) and r[0][0] == u) for (p, u), r in zip(casos, rs, strict=True)}


def sorteio(a: int, b: int) -> float:
    """A chance de uma divisão tão desigual entre melhoras e pioras sair de uma moeda (teste do sinal, dois lados)."""
    n = a + b
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2**n) if n else 1.0


def comparar(velha: Pronto, nova: Pronto, reais: list[tuple[str, str]], opcoes: set[str]) -> dict[str, Any]:
    vale = opcoes | set(dc.SEM_BLOCO)
    a, b = ({**_guardadas(m), **_reais(m, reais, vale)} for m in (velha, nova))
    comuns = [k for k in a if k in b and a[k][1] == b[k][1]]
    melhorou = [a[k][:2] for k in comuns if b[k][2] and not a[k][2]]
    piorou = [a[k][:2] for k in comuns if a[k][2] and not b[k][2]]
    sabia, sabe = (set(m.decisoes["rotulos"]) if m.decisoes else set() for m in (velha, nova))
    return {
        "de": velha.ficha["n"], "para": nova.ficha["n"], "total": len(comuns), "reais": sum(dc.limpar(p) in comuns for p, _ in reais),
        "antes": sum(a[k][2] for k in comuns), "depois": sum(b[k][2] for k in comuns),
        "melhorou": melhorou[:MOSTRA], "piorou": piorou[:MOSTRA], "acaso": sorteio(len(melhorou), len(piorou)) > ACASO,
        "novas": sorted((sabe - sabia) & opcoes), "pior": len(piorou) > len(melhorou),
    }


def _entre(ms: Modelos, aval: Avaliacoes, pid: str, g: Grafo, cap: str, slm: str, uso: int, n: int) -> dict[str, Any]:
    casos = [(a["pedido"], a["certo"]) for a in aval.lista(pid, cap) if a["prova"] and a["certo"]]
    return comparar(ms.versao(pid, slm, uso), ms.versao(pid, slm, n), casos, set(g.opcoes(cap)))


def _nucleo(g: Grafo, cap: str) -> str | None:
    n = g.nucleo(cap)
    return n.id if n is not None and n.tipo != "llm" else None


def esperando(ms: Modelos, aval: Avaliacoes, pid: str, g: Grafo, cap: str) -> dict[str, Any] | None:
    """Há uma versão mais nova que a atual, ainda sem uso? Então mostra o que muda com ela."""
    slm = _nucleo(g, cap)
    uso, ns = (ms.dep.ler(pid)["usos"].get(slm), ms.dep.numeros(pid, slm)) if slm else (None, [])
    if slm is None or uso not in ns or ns[-1] <= uso:
        return None
    return _entre(ms, aval, pid, g, cap, slm, uso, ns[-1])


def trocar(ms: Modelos, aval: Avaliacoes, pid: str, g: Grafo, cap: str, n: int) -> dict[str, Any]:
    """Põe a versão ``n`` em uso se ela não for pior. A que aprendeu blocos que a atual não conhece entra de qualquer jeito, e a tela conta."""
    slm = _nucleo(g, cap)
    if slm is None:
        raise ErroArqueia("O núcleo deste agente não é um SLM treinado aqui.")
    uso = ms.dep.ler(pid)["usos"].get(slm)
    r = _entre(ms, aval, pid, g, cap, slm, uso, n) if uso in ms.dep.numeros(pid, slm) and uso != n else None
    entra = r is None or bool(r["novas"]) or bool(r["total"]) and not r["pior"]
    if entra:
        ms.dep.usar(pid, slm, n)
    return {"usou": entra, "contra": r}


__all__ = ["comparar", "esperando", "sorteio", "trocar"]
