"""Blocos que trabalham a tabela antes ou depois de decidir: filtrar, calcular e resumir."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.dominio import contas
from arqueia.dominio.grafo import No
from arqueia.dominio.tabela import Tabela, valor
from arqueia.erros import ErroArqueia
from arqueia.servico.leitura import num
from arqueia.servico.saida import MAX_TELA, Saida, numero, plural, tabela


def filtrar(no: No, e: list[Any]) -> Saida:
    t, p = tabela(e, no), no.params
    antes, cs = t.n, [contas.vale(t, c) for c in p["condicoes"]]
    if cs:
        quais = np.logical_and.reduce(cs) if p["juntar"] == "todas" else np.logical_or.reduce(cs)
        t = t.pegar(np.nonzero(quais)[0])
    passou = t.n
    if c := p["ordenar"]:
        if c not in t.tipos:
            raise ErroArqueia(f"A tabela não tem a coluna {c}. Escolha outra em Ordenar por.")
        t = t.pegar(_ordem(t, c, p["ordem"] != "menor"))
    if (n := int(numero(p["quantos"], "Ficar com os primeiros"))) > 0:
        t = t.pegar(np.arange(min(n, t.n)))
    return Saida(f"{num(t.n, 0)} de {plural(antes, 'linha', 'linhas')}", {"tipo": "filtrar", "antes": antes, "passou": passou, "ordenar": c, "ordem": p["ordem"], "usadas": [q["coluna"] for q in p["condicoes"]]}, t)


def _ordem(t: Tabela, c: str, maior: bool) -> np.ndarray:
    """Estável, e com os vazios sempre no fim."""
    v = t.col[c]
    if t.tipos[c] == "numero":
        return np.argsort(np.where(np.isnan(v), np.inf, -v if maior else v), kind="stable")
    ordem = sorted(range(t.n), key=lambda i: contas.simples(v[i]), reverse=maior)
    return np.array([i for i in ordem if v[i] != ""] + [i for i in ordem if v[i] == ""], int)


def calcular(no: No, e: list[Any]) -> Saida:
    t, p = tabela(e, no), no.params
    nome = str(p["nome"]).strip()[:80]
    if not nome:
        raise ErroArqueia("Dê um nome à coluna nova.")
    v = np.round(contas.calcular(str(p["formula"]), t), 6)
    ok = v[~np.isnan(v)]
    corpo = {"tipo": "calcular", "coluna": nome, "formula": p["formula"], "vazios": int(t.n - len(ok))}
    if len(ok):
        corpo |= {"soma": valor(ok.sum()), "media": valor(ok.mean()), "menor": valor(ok.min()), "maior": valor(ok.max())}
    return Saida(f"{nome}: {num(float(ok.sum()))} ao todo" if len(ok) else f"{nome}: sem valores", corpo, t.com(nome, v))


CONTAS = {"contar": ("quantos", len), "somar": ("soma de", np.sum), "media": ("média de", np.mean), "maior": ("maior", np.max), "menor": ("menor", np.min)}


def resumir(no: No, e: list[Any]) -> Saida:
    t, p = tabela(e, no), no.params
    g, c, conta = p["grupo"], p["coluna"], p["conta"] if p["conta"] in CONTAS else "contar"
    if g and g not in t.tipos:
        raise ErroArqueia(f"A tabela não tem a coluna {g}. Escolha outra em Um grupo para cada.")
    if conta != "contar" and not c:
        raise ErroArqueia("Escolha a coluna da conta.")
    nomes = t.col[g] if g else np.array(["tudo"] * t.n)
    if g and t.tipos[g] == "numero":
        nomes = np.array(["vazio" if np.isnan(x) else num(float(x)) for x in nomes], dtype=str)
    elif g:
        nomes = np.where(nomes == "", "vazio", nomes)
    us, qual = np.unique(nomes, return_inverse=True)
    quantos = np.bincount(qual, minlength=len(us)).astype(float)
    cols: dict[str, np.ndarray] = {g or "grupo": us.astype(str), "quantos": quantos}
    mostra = "quantos"
    if conta != "contar":
        t.numeros(c, "Coluna da conta")
        v, mostra = t.col[c], f"{CONTAS[conta][0]} {c}"
        f = CONTAS[conta][1]
        partes = [v[(qual == i) & ~np.isnan(v)] for i in range(len(us))]
        cols[mostra] = np.array([round(float(f(q)), 6) if len(q) else np.nan for q in partes])
    if len(cols) < (2 if conta == "contar" else 3):
        raise ErroArqueia(f"A coluna {g} tem o mesmo nome de uma coluna do resumo. Escolha outra.")
    ordem = np.argsort(np.where(np.isnan(cols[mostra]), np.inf, -cols[mostra]), kind="stable")
    t2 = Tabela(list(cols), {k: "tipo" if k == (g or "grupo") else "numero" for k in cols}, cols).pegar(ordem)
    linha = plural(len(us), "grupo", "grupos") if g else f"{mostra}: {num(float(cols[mostra][0]))}" if t.n else "nenhuma linha"
    return Saida(linha, {"tipo": "resumir", "grupo": g, "mostra": mostra, "conta": conta, "barras": [[str(a), valor(b)] for a, b in zip(t2.col[g or "grupo"][:MAX_TELA], t2.col[mostra][:MAX_TELA], strict=True)]}, t2)
