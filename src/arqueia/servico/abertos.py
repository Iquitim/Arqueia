"""Leva o que vem dos catálogos para dentro de um projeto: bases abertas viram blocos, e blocos viram pares para o fine-tuning."""

from __future__ import annotations

from typing import Any

from arqueia.abertos.dados import Trazido, fonte
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio.entradas import MAX_CELULA_TEXTO
from arqueia.dominio.grafo import Grafo
from arqueia.dominio.tabela import Tabela, importar
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import instrucoes as it
from arqueia.servico.avaliacoes import Avaliacoes
from arqueia.servico.entrada import com_instrucao, guardar_midia, guardar_tabela, previa

Pares = list[tuple[str, str]]


def guardar(dep: Deposito, pid: str, t: Trazido) -> dict[str, Any]:
    """Grava a amostra no projeto e devolve tudo o que o bloco precisa, com a licença e a citação."""
    b = t.base
    if isinstance(t.dado, str):
        nome = dep.guardar_dado(pid, t.dado.encode(), "txt")
    elif isinstance(t.dado, Tabela):
        nome = guardar_tabela(dep, pid, t.dado)
    else:
        nome = guardar_midia(dep, pid, *t.dado)
    params: dict[str, Any] = {"arquivo": nome, "fonte": fonte(b, t.usou, t.total)}
    if b.bloco == "serie":
        params |= {"valor": b.alvo, "data": "data"}
    if b.quer:
        params["quer"] = b.quer
    return {"tipo": b.bloco, "nome": b.nome[:40], "params": params, "previa": previa(dep, pid, b.bloco, nome), "usou": t.usou, "total": t.total, "un": b.un, "alvo": b.alvo if b.bloco == "tabela" else ""}


def _de_instrucao(t: Tabela) -> Pares:
    return [("\n\n".join(q for q in (i, e) if q), r) for i, e, r in it.linhas(t)]


def do_bloco(dep: Deposito, pid: str, g: Grafo, no: str) -> tuple[Pares, dict[str, Any] | None, str]:
    n = g.no(no)
    if n.tipo != "textos" or not str(n.params.get("arquivo") or "").endswith(".npz"):
        raise ErroArqueia("Para o fine-tuning, o bloco Textos precisa ter pedidos e respostas, no formato com instrução.")
    return _de_instrucao(Tabela.ler(dep.dado(pid, n.params["arquivo"]))), n.params.get("fonte"), n.rotulo


def das_avaliacoes(aval: Avaliacoes, pid: str, g: Grafo, cap: str) -> Pares:
    """O que a pessoa aprovou, e o que ela escreveu no lugar de uma resposta ruim."""
    g.no(cap)
    return [(a["pedido"], r) for a in aval.lista(pid, cap) if (r := a.get("resposta") if a["gostou"] else a.get("certa_resposta"))]


def do_arquivo(nome: str, bruto: bytes) -> Pares:
    """Uma planilha com pedido e resposta: pelos títulos ou, na falta deles, pelas duas primeiras colunas."""
    t = importar(nome, bruto, MAX_CELULA_TEXTO)
    por = {c.lower().strip(): c for c in t.nomes}
    if ("instrução" in por or "instrucao" in por) and (q := com_instrucao(t)):
        return _de_instrucao(q)
    if len(t.nomes) < 2:
        raise ErroArqueia("Traga uma planilha com duas colunas: o pedido e a resposta.")
    r = next((por[c] for c in ("resposta", "saída", "saida", "response", "output") if c in por), None)
    p = next((por[c] for c in ("pedido", "pergunta", "entrada", "prompt", "input") if c in por and por[c] != r), None)
    if not (p and r):
        p, r = t.nomes[:2]
    return [(str(a), str(b)) for a, b in zip(t.col[p].tolist(), t.col[r].tolist(), strict=True)]


def origens(dep: Deposito, aval: Avaliacoes, pid: str, g: Grafo) -> list[dict[str, Any]]:
    """O que neste projeto já serve para um fine-tuning."""
    out: list[dict[str, Any]] = []
    for n in g.nos:
        if n.tipo == "textos" and str(n.params.get("arquivo") or "").endswith(".npz"):
            out.append({"de": "bloco", "no": n.id, "nome": n.rotulo, "pares": Tabela.ler(dep.dado(pid, n.params["arquivo"])).n})
        elif n.bloco.familia == "agente" and (q := len(das_avaliacoes(aval, pid, g, n.id))):
            out.append({"de": "avaliacoes", "no": n.id, "nome": f"Avaliações de {n.rotulo}", "pares": q})
    return out
