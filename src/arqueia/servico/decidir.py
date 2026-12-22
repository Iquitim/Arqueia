"""Blocos de decisão. Cada um diz se a resposta é a melhor possível e compara com um jeito simples."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.decisao import otimizar as ot
from arqueia.dominio import contas
from arqueia.dominio.grafo import No
from arqueia.dominio.tabela import Tabela, valor
from arqueia.erros import ErroArqueia
from arqueia.servico.leitura import num
from arqueia.servico.modelos import Pronto
from arqueia.servico.saida import MAX_TELA, Saida, coluna, modelos, numero, plural, tabela

MAX_PARES = 20_000


def regras(no: No, e: list[Any]) -> Saida:
    """De cima para baixo, a primeira regra que valer decide."""
    t, p = tabela(e, no), no.params
    if not p["regras"]:
        raise ErroArqueia("Acrescente ao menos uma regra, em Detalhes.")
    nome, senao = str(p["nome"]).strip() or "decisão", str(p["senao"]).strip()
    out, livre = np.array([senao] * t.n, dtype=object), np.ones(t.n, bool)
    respostas = []
    for r in p["regras"]:
        resposta = str(r.get("resposta") or "").strip()
        if not resposta:
            raise ErroArqueia("Há uma regra sem resposta. Escreva o que fazer quando ela valer.")
        q = contas.vale(t, r) & livre
        out[q], livre = resposta, livre & ~q
        respostas.append(resposta)
    if senao:
        respostas.append(senao)
    contagem = [[r, int((out == r).sum())] for r in dict.fromkeys(respostas)]
    sem = 0 if senao else int(livre.sum())
    t = t.com(nome, out.astype(str) if t.n else np.zeros(0, str))
    maior = max(contagem, key=lambda c: c[1])
    return Saida(f"{maior[0]}: {maior[1]} de {t.n}", {"tipo": "regras", "coluna": nome, "contagem": contagem, "sem": sem}, t)


def escolher(no: No, e: list[Any]) -> Saida:
    t, p = tabela(e, no), no.params
    v, c = coluna(t, p["valor"], "O que vale a pena"), coluna(t, p["custo"], "Quanto cada um ocupa")
    if (c < 0).any():
        raise ErroArqueia(f"A coluna {p['custo']} tem valores negativos, e nada pode ocupar menos que zero.")
    grupo = None
    if p["grupo"]:
        if p["grupo"] not in t.tipos:
            raise ErroArqueia(f"A tabela não tem a coluna {p['grupo']}. Escolha outra em Limitar por grupo.")
        grupo = t.col[p["grupo"]].astype(str)
    regra: dict[str, Any] = {"maximo": max(0, int(numero(p["maximo"], "No máximo quantos"))) or None, "grupo": grupo, "por_grupo": max(1, int(numero(p["por_grupo"], "Quantos por grupo")))}
    corpo = {"tipo": "escolher", "total": t.n, "por_valor": p["valor"], "por_custo": p["custo"], "objetivo": p["objetivo"], "maximo": regra["maximo"], "grupo": p["grupo"], "por_grupo": regra["por_grupo"]}
    if p["objetivo"] == "min":
        return _gastar_menos(t, v, c, numero(p["minimo"], "Meta"), regra, corpo)
    lim = numero(p["limite"], "Limite total")
    s = ot.escolher(v, c, lim, **regra)
    corpo |= {
        "quais": s.quais, "valor": round(s.valor, 4), "simples": round(s.simples, 4), "otima": s.otima, "usado": round(float(c[s.quais].sum()), 4), "limite": lim,
        "todos": [[round(float(a), 4), round(float(b), 4)] for a, b in zip(v[:MAX_TELA], c[:MAX_TELA], strict=True)],
    }
    return Saida(f"{len(s.quais)} de {t.n} cabem no limite", corpo, t.pegar(np.array(s.quais, int)))


def _gastar_menos(t: Tabela, v: np.ndarray, c: np.ndarray, meta: float, regra: dict[str, Any], corpo: dict[str, Any]) -> Saida:
    if meta <= 0:
        raise ErroArqueia("Diga a meta: quanto a soma precisa alcançar. Ela precisa ser maior que zero.")
    if (v < 0).any():
        raise ErroArqueia(f"A coluna {corpo['por_valor']} tem valores negativos, e a soma até a meta não aceita isso.")
    s = ot.cobrir(v, c, meta, **regra)
    if s is None:
        raise ErroArqueia(f"Nem a melhor combinação chega a {num(meta)}. Diminua a meta, afrouxe os limites ou traga mais linhas.")
    corpo |= {"quais": s.quais, "valor": round(s.valor, 4), "usado": round(s.custo, 4), "simples": None if s.simples is None else round(s.simples, 4), "otima": s.otima, "limite": meta}
    return Saida(f"{plural(len(s.quais), 'escolhido', 'escolhidos')}, custo {num(s.custo)}", corpo, t.pegar(np.array(s.quais, int)))


def pares(no: No, e: list[Any]) -> Saida:
    t, p = tabela(e, no), no.params
    for k, rot in (("a", "De um lado"), ("b", "Do outro lado")):
        if not p[k]:
            raise ErroArqueia(f"Escolha a coluna em {rot}.")
        if p[k] not in t.tipos:
            raise ErroArqueia(f"A tabela não tem a coluna {p[k]}. Escolha outra em {rot}.")
    if p["a"] == p["b"]:
        raise ErroArqueia("Os dois lados usam a mesma coluna. Escolha colunas diferentes.")
    if t.n > MAX_PARES:
        raise ErroArqueia(f"São {num(t.n, 0)} combinações. O limite é {num(MAX_PARES, 0)}. Filtre antes as que não servem.")
    if t.n == 0:
        return Saida("nenhum par", {"tipo": "pares", "pares": [], "otima": True}, t)
    v = coluna(t, p["valor"], "Nota de cada par")
    a, b = t.col[p["a"]].astype(str), t.col[p["b"]].astype(str)
    maior = p["objetivo"] != "min"
    s = ot.pares(a, b, v, maior, max(1, int(p["por_a"])), max(1, int(p["por_b"])))
    ganho = None if np.isnan(s.simples) else round(s.simples, 4)
    fora = {"a": len(set(a) - set(a[s.quais])), "b": len(set(b) - set(b[s.quais]))}
    corpo = {"tipo": "pares", "pares": [[valor(a[i]), valor(b[i]), valor(v[i])] for i in s.quais[:MAX_TELA]], "soma": round(s.valor, 4), "simples": ganho, "otima": s.otima, "por": p["valor"], "lados": [p["a"], p["b"]], "fora": fora, "maior": maior}
    return Saida(plural(len(s.quais), "par formado", "pares formados"), corpo, t.pegar(np.array(s.quais, int)))


def dimensionar(no: No, e: list[Any]) -> Saida:
    """Quantidade necessária: de uma previsão, por período, ou de uma coluna, por linha."""
    cada, nome = numero(no.params["cada"], "Quanto cada um atende"), str(no.params["recurso"]).strip() or "pessoas"
    if cada <= 0:
        raise ErroArqueia("Diga quanto cada um atende. Precisa ser mais que zero.")
    corpo: dict[str, Any] = {"tipo": "dimensionar", "cada": cada, "recurso": nome}
    if e and isinstance(e[0], Tabela):
        t, c = e[0], no.params["coluna"]
        if not c:
            raise ErroArqueia("Escolha a coluna com a demanda de cada linha.")
        ps = np.ceil(np.maximum(0, t.numeros(c, "Demanda")) / cada - 1e-9)
        return Saida(f"{nome}: {num(float(ps.sum()), 0)} ao todo", {**corpo, "coluna": c, "total": float(ps.sum()), "rotulo": next((q for q in t.nomes if t.tipos[q] != "numero"), t.nomes[0])}, t.com(nome, ps))
    m: Pronto = modelos(e, no, "serie")[0]
    if nome in ("período", "previsão", "até"):
        raise ErroArqueia(f"“{nome}” já é o nome de outra coluna do resultado. Escreva outro nome.")
    f, faixa = np.array(m.modelo["frente"]), np.array(m.modelo["faixas"])
    alta = f + faixa
    base = np.maximum(0, alta if no.params["folga"] else f)
    ps = np.ceil(base / cada - 1e-9)
    t = Tabela(["período", "previsão", "até", nome], {"período": "tipo", "previsão": "numero", "até": "numero", nome: "numero"}, {"período": np.array(m.modelo["nomes_frente"]), "previsão": np.round(f, 2), "até": np.round(alta, 2), nome: ps})
    return Saida(f"{nome}: {num(float(ps[0]), 0)} no próximo período", {**corpo, "folga": no.params["folga"], "modelo": m.nome, "medida": m.modelo["faixa_medida"]}, t)


def distribuir(no: No, e: list[Any]) -> Saida:
    t, quem = tabela(e, no), str(no.params["quem"]).strip() or "Pessoa"
    if t.n == 0:
        return Saida("nada para dividir", {"tipo": "distribuir", "cargas": [], "tarefas": [], "maior": 0, "simples": 0, "otima": True, "por": None, "quem": quem}, t.com(quem.lower(), np.zeros(0, str)))
    tempo, n = coluna(t, no.params["tempo"], "Tamanho de cada item"), int(no.params["pessoas"])
    if (tempo < 0).any():
        raise ErroArqueia(f"A coluna {no.params['tempo']} tem valores negativos. Corrija os dados.")
    dono, alta, rodizio, otima = ot.distribuir(tempo, n)
    cargas = np.bincount(dono, weights=tempo, minlength=n)
    ordem = np.argsort(dono, kind="stable")
    t2 = t.com(quem.lower(), [f"{quem} {i + 1}" for i in dono]).pegar(ordem)
    corpo = {"tipo": "distribuir", "cargas": np.round(cargas, 3).tolist(), "tarefas": [np.round(tempo[dono == i], 3).tolist()[:60] for i in range(n)], "maior": round(alta, 3), "simples": round(rodizio, 3), "otima": otima, "por": no.params["tempo"], "quem": quem}
    return Saida(f"a maior parte soma {num(alta)}", corpo, t2)


def _achar(t: Tabela, pedida: str | None, nomes: tuple[str, ...]) -> str | None:
    if pedida:
        return pedida
    return next((c for c in t.nomes if t.tipos[c] == "numero" and c.lower() in nomes), None)


def rota(no: No, e: list[Any]) -> Saida:
    t = tabela(e, no)
    cx, cy = _achar(t, no.params["x"], ("x", "longitude", "lon", "lng", "long")), _achar(t, no.params["y"], ("y", "latitude", "lat"))
    if not cx or not cy:
        raise ErroArqueia("Escolha as duas colunas de posição: x e y, ou longitude e latitude.")
    if t.n > 400:
        raise ErroArqueia(f"São {t.n} paradas. O limite é 400. Escolha antes quais visitar.")
    x, y = t.numeros(cx, "Posição horizontal"), t.numeros(cy, "Posição vertical")
    graus = cy.lower().startswith("lat")
    if t.n < 2:
        return Saida(plural(t.n, "parada", "paradas"), {"tipo": "rota", "pontos": [[valor(a), valor(b)] for a, b in zip(x, y, strict=True)], "ordem": list(range(t.n)), "distancia": 0, "simples": 0, "otima": True, "km": graus}, t.com("ordem", np.arange(t.n) + 1))
    ordem, d, simples, otima = ot.rota(ot.distancias(x, y, graus))
    t2 = t.pegar(np.array(ordem)).com("ordem", np.arange(t.n) + 1)
    return Saida(f"{num(d)}{' km' if graus else ''} para {t.n} paradas", {"tipo": "rota", "pontos": [[float(a), float(b)] for a, b in zip(x, y, strict=True)], "ordem": ordem, "distancia": round(d, 3), "simples": round(simples, 3), "otima": otima, "km": graus}, t2)
