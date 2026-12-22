"""Blocos que usam modelos prontos: prever casos, escrever textos e comparar."""

from __future__ import annotations

import re
from typing import Any

import numpy as np

from arqueia.dominio.grafo import No
from arqueia.erros import ErroArqueia
from arqueia.familias.tabela import prever as pv
from arqueia.familias.tabela.modelo import _percorrer_matriz, matriz
from arqueia.familias.texto.amostragem import Amostragem
from arqueia.servico import leitura
from arqueia.servico.leitura import num
from arqueia.servico.modelos import Pronto
from arqueia.servico.saida import Saida, modelos, plural, tabela

MAX_TEXTOS = 100


def aplicar(no: No, e: list[Any]) -> Saida:
    t, linhas, corpo = tabela(e, no), [], []
    ms = modelos(e, no, "tabela")
    for m in ms:
        falta = [p["coluna"] for p in m.modelo["preparo"] if p["coluna"] not in t.nomes]
        if falta:
            raise ErroArqueia(f"{m.nome} precisa da coluna {falta[0]}, que não está na tabela. Confira os títulos.")
        torta = next((p["coluna"] for p in m.modelo["preparo"] if p["tipo"] == "numero" and t.tipos[p["coluna"]] != "numero"), None)
        if torta:
            raise ErroArqueia(f"A coluna {torta} deveria ter números nesta tabela, como na que ensinou {m.nome}.")
        s = _percorrer_matriz(m.modelo, m.estados, matriz(m.modelo["preparo"], t, np.arange(t.n)))
        alvo, fim = m.modelo["alvo"], f" ({m.nome})" if len(ms) > 1 else ""
        if m.modelo["tarefa"] != "classificar":
            t = t.com(f"{alvo} previsto{fim}", np.round(s, 4))
            linhas.append(f"{num(float(s.mean()))} de {alvo} em média")
            corpo.append({"modelo": m.nome, "coluna": f"{alvo} previsto{fim}", "tarefa": "estimar"})
            continue
        cl, r = m.modelo["classes"], pv.responder(m.modelo, s)
        pedido = str(no.params["foco"]).strip()
        if pedido and pedido not in cl:
            raise ErroArqueia(f"{m.nome} não conhece a resposta “{pedido}”. Ele responde: {', '.join(cl)}.")
        foco = cl.index(pedido) if pedido else m.modelo["foco"] if len(cl) == 2 else int(np.bincount([cl.index(q) for q in r], minlength=len(cl)).argmax())
        t = t.com(f"{alvo} previsto{fim}", r).com(f"{alvo}: chance de {cl[foco]}{fim}", np.round(100 * s[:, foco], 1))
        n = int((r == cl[foco]).sum())
        linhas.append(f"{n} de {t.n} com {alvo} = {cl[foco]}")
        corpo.append({"modelo": m.nome, "coluna": f"{alvo}: chance de {cl[foco]}{fim}", "tarefa": "classificar", "foco": cl[foco], "quantos": n})
    return Saida("; ".join(linhas), {"tipo": "aplicar", "modelos": corpo}, t)


_CHAVE = re.compile(r"\{([^{}]+)\}")


def preencher(molde: str, linha: dict[str, Any]) -> str:
    def troca(m: re.Match[str]) -> str:
        c = m[1].strip()
        if c not in linha:
            raise ErroArqueia(f"O começo do texto usa {{{c}}}, mas a tabela não tem essa coluna.")
        v = linha[c]
        return "" if v is None else str(v).replace(".", ",") if isinstance(v, float) else str(v)

    return _CHAVE.sub(troca, molde)


def continuar(m: Pronto, comeco: str, tamanho: int, temperatura: float = 0.0, semente: int | None = None) -> str:
    """Continuação de um texto até o fim da linha."""
    if m.dic is None:
        raise ErroArqueia(f"{m.nome} aprendeu com imagens ou sons, e não escreve textos.")
    if m.decisoes:
        raise ErroArqueia(f"{m.nome} aprendeu a decidir, e não escreve textos.")
    if not comeco.strip():
        raise ErroArqueia("Escreva ao menos uma palavra para o modelo continuar.")
    ids = m.dic.codificar(m.entrada(comeco))
    with m.trava:
        saiu = m.rede.escrever(ids, tamanho, Amostragem(temperatura), semente, parar=m.dic.indice.get("\n"))
    return m.dic.juntar(ids[-1:] + saiu)[len(m.dic.juntar(ids[-1:])) :].strip()


def escrever(no: No, e: list[Any]) -> Saida:
    t, p, m = tabela(e, no), no.params, modelos(e, no, "texto")[0]
    if not p["comeco"].strip():
        raise ErroArqueia("Diga como o texto começa, no ajuste Começo do texto. Use {coluna} para trazer um valor da linha.")
    if p["filtro"]:
        t = t.pegar(np.nonzero(t.numeros(p["filtro"], "Só para as linhas com") >= p["corte"])[0])
    confere = [c.strip() for c in p["confere"].split(",") if c.strip()]
    if ruim := next((c for c in confere if c not in t.nomes), None):
        raise ErroArqueia(f"A tabela não tem a coluna {ruim}, pedida em Deve aparecer no texto.")
    cortou, t = t.n > MAX_TEXTOS, t.pegar(np.arange(min(t.n, MAX_TEXTOS)))
    textos, oks = [], []
    for q in t.linhas():
        s = continuar(m, preencher(p["comeco"], q), int(p["tamanho"]))
        textos.append(s)
        oks.append(all(re.search(rf"(?<!\w){re.escape(preencher(f'{{{c}}}', q))}(?!\w)", s) for c in confere))
    t = t.com("texto", np.array(textos, dtype=str) if textos else np.zeros(0, str))
    corpo: dict[str, Any] = {"tipo": "escrever", "modelo": m.nome, "cortou": cortou, "limite": MAX_TEXTOS, "conferidos": sum(oks) if confere else None}
    linha = plural(t.n, "texto escrito", "textos escritos")
    if confere:
        t = t.com("conferido", np.array(["sim" if o else "não" for o in oks], dtype=str))
        linha = f"{sum(oks)} de {plural(t.n, 'texto certo', 'textos certos')}"
    return Saida(linha, corpo, t)


def comparar(no: No, e: list[Any]) -> Saida:
    ms = [q for q in e if isinstance(q, Pronto)]
    if len(ms) < 2:
        raise ErroArqueia("Ligue ao menos dois modelos do mesmo tipo para comparar.")
    if len({m.fam for m in ms}) > 1:
        raise ErroArqueia("Só dá para comparar modelos do mesmo tipo.")
    ms.sort(key=lambda m: float(m.erros.mean()))
    topo, itens = ms[0], []
    for m in ms:
        x = {"quem": "topo", "texto": "Menor erro"} if m is topo else leitura.comparar(m.ficha, m.erros, topo.ficha, topo.erros)
        itens.append({"modelo": m.nome, "placar": m.ficha["leitura"]["placar"], "nivel": m.ficha["leitura"]["nivel"], "erro": float(m.erros.mean()), "contra": x, "ms": m.ficha["ms"]})
    if any(i["contra"]["quem"] == "outro" for i in itens):
        return Saida("dados diferentes, sem comparação", {"tipo": "comparar", "itens": itens, "familia": topo.fam})
    juntos = sum(i["contra"]["quem"] in ("topo", "empate") for i in itens)
    linha = f"{topo.nome} foi melhor" if juntos == 1 else f"{juntos} empatados na frente"
    return Saida(linha, {"tipo": "comparar", "itens": itens, "familia": topo.fam})
