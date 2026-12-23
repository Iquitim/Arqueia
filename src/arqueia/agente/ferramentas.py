"""O que o agente pode usar: só os blocos ligados a ele. Cada bloco vira uma ou mais ferramentas."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from arqueia.dominio.grafo import Grafo, No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.tabela import explicar
from arqueia.servico.fluxo import Fluxo, continuar
from arqueia.servico.leitura import num

MAX_LINHAS = 12
OPS = ("listar", "contar", "somar", "media", "maior", "menor")


@dataclass
class Ferramenta:
    nome: str
    no: str
    rotulo: str
    como: str
    esquema: dict[str, Any]
    usar: Callable[[dict[str, Any]], str]
    tipo: str
    fora: str = ""  # para onde o pedido vai, quando sai da Arqueia: exige permissão
    dado: Any = None
    extra: dict[str, Any] = field(default_factory=dict)


def simples(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c))


def nome_tecnico(*partes: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", simples(" ".join(partes))).strip("_")[:60] or "ferramenta"


def mostrar(v: Any) -> str:
    return "vazio" if v is None else num(v, 2) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def _esquema(props: dict[str, Any], precisa: tuple[str, ...] = ()) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(precisa)}


# ---------------------------------------------------------------- tabelas
def consultar(t: Tabela, a: dict[str, Any]) -> str:
    """Uma pergunta por vez à tabela: filtros por igualdade ou limite, e uma conta."""
    quais = np.ones(t.n, bool)
    for f in a.get("filtros") or []:
        c, op, v = str(f.get("coluna")), str(f.get("op", "=")), f.get("valor")
        if c not in t.nomes:
            raise ErroArqueia(f"A tabela não tem a coluna {c}. Colunas: {', '.join(t.nomes)}.")
        col = t.col[c]
        if t.tipos[c] == "numero":
            try:
                q = float(str(v).replace(",", "."))
            except ValueError as e:
                raise ErroArqueia(f"{c} é uma coluna de números, e “{v}” não é um número.") from e
            quais &= {"=": col == q, ">": col > q, "<": col < q, ">=": col >= q, "<=": col <= q}.get(op, col == q)
        else:
            quais &= np.array([simples(x) == simples(str(v)) for x in col])
    if not quais.any() and t.n and a.get("filtros"):
        cond = " e ".join(f"{f.get('coluna')} {f.get('op', '=')} {f.get('valor')}" for f in a["filtros"])
        return f"Nenhuma linha com {cond}. O que há na tabela: " + "; ".join(_coluna(t, c) for c in dict.fromkeys(str(f.get("coluna")) for f in a["filtros"])) + "."
    t = _em_ordem(t.pegar(np.nonzero(quais)[0]), a)
    op, c = str(a.get("conta") or "listar"), a.get("coluna")
    if op == "contar":
        return f"{num(t.n, 0)} {'linha' if t.n == 1 else 'linhas'}."
    if op == "valor" and c and t.n == 1:  # “quantos preciso amanhã”: o número pedido vem primeiro, e a linha dele depois
        resto = ", ".join(f"{k}: {mostrar(v)}" for k, v in t.linha(0).items() if k != c)
        return f"{c}: {mostrar(t.linha(0)[c])}" + (f" ({resto})." if resto else ".")
    if op != "listar" and t.n == 0:
        return "Nenhuma linha com essas condições."
    if op in ("somar", "media", "maior", "menor"):
        if not c:
            raise ErroArqueia("Diga de qual coluna fazer a conta.")
        v = t.numeros(str(c), "coluna")
        if op == "somar":
            return f"Soma de {c}: {num(float(v.sum()), 2)}, em {t.n} linhas."
        if op == "media":
            return f"Média de {c}: {num(float(v.mean()), 2)}, em {t.n} linhas."
        i = int(v.argmax() if op == "maior" else v.argmin())
        return f"{'Maior' if op == 'maior' else 'Menor'} {c}: {num(float(v[i]), 2)}. " + _linha(t, i)
    if t.n == 0:
        return "Nenhuma linha com essas condições."
    if t.n == 1:
        return _linha(t, 0)
    # Uma linha por caso, com barras: a interface desenha como tabela, e um modelo lê bem.
    corpo = [" | ".join(mostrar(v).replace("|", "/").replace("\n", " ") for v in t.linha(i).values()) for i in range(min(t.n, MAX_LINHAS))]
    return "\n".join([f"{num(t.n, 0)} linhas" + (f", aqui as primeiras {MAX_LINHAS}:" if t.n > MAX_LINHAS else ":"), " | ".join(c.replace("|", "/") for c in t.nomes), *corpo])


def _em_ordem(t: Tabela, a: dict[str, Any]) -> Tabela:
    c = a.get("ordenar_por")
    if not c or t.n < 2:
        return t
    if c not in t.nomes:
        raise ErroArqueia(f"A tabela não tem a coluna {c}. Colunas: {', '.join(t.nomes)}.")
    i = np.argsort(t.col[c] if t.tipos[c] == "numero" else np.array([simples(x) for x in t.col[c]]), kind="stable")
    return t.pegar(i[::-1] if a.get("do_maior") else i)


def _coluna(t: Tabela, c: str) -> str:
    """O que há em uma coluna, em poucas palavras, para o LLM não filtrar por algo que não existe."""
    if t.tipos[c] == "numero":
        v = t.col[c][~np.isnan(t.col[c].astype(float))]
        return f"{c} (número, de {mostrar(float(v.min()))} a {mostrar(float(v.max()))})" if len(v) else c
    vs = list(dict.fromkeys(str(x)[:30] for x in t.col[c] if x))
    if t.tipos[c] == "data" and len(vs) > 7:
        return f"{c} (data, de {min(vs)} a {max(vs)})"
    return f"{c} ({', '.join(vs[:7])}{', e outros' if len(vs) > 7 else ''})" if vs else c


def _linha(t: Tabela, i: int) -> str:
    return ", ".join(f"{c}: {mostrar(v)}" for c, v in t.linha(i).items())


def _de_tabela(n: No, t: Tabela) -> Ferramenta:
    esq = _esquema({
        "filtros": {"type": "array", "items": _esquema({"coluna": {"type": "string", "enum": t.nomes}, "op": {"type": "string", "enum": ["=", ">", "<", ">=", "<="]}, "valor": {"type": "string"}}, ("coluna", "op", "valor"))},
        "conta": {"type": "string", "enum": list(OPS), "description": "listar mostra os valores; contar diz só quantas linhas há"}, "coluna": {"type": "string", "enum": t.nomes, "description": "coluna da conta"},
        "ordenar_por": {"type": "string", "enum": t.nomes}, "do_maior": {"type": "boolean", "description": "true: do maior para o menor"},
    })
    return Ferramenta(nome_tecnico("consultar", n.rotulo), n.id, n.rotulo, f"Consulta a tabela {n.rotulo}, com {t.n} linhas. Sem argumentos, traz as linhas{f' (as primeiras {MAX_LINHAS})' if t.n > MAX_LINHAS else ''} já na ordem da tabela. Use filtros só para separar parte delas. Colunas: {'; '.join(_coluna(t, c) for c in t.nomes[:20])}.", esq, lambda a: consultar(t, a), "tabela", dado=t)


# ---------------------------------------------------------------- modelos
def _prever(m: Any, a: dict[str, Any]) -> str:
    r = explicar.prever_caso(m.modelo, m.estados, a)
    alvo = m.modelo["alvo"]
    if r["chances"]:
        i = m.modelo["classes"].index(r["resposta"])
        frase = f"{alvo}: {r['resposta']}, com {num(100 * r['chances'][i], 0)}% de chance."
    else:
        frase = f"{alvo}: {num(r['resposta'], 2)}."
    pesou = [p["coluna"] for p in r["pesa"] if abs(p["efeito"]) > 1e-6][:2]
    dado = {c for c, v in a.items() if v not in (None, "")}
    falta = [c for c in r["caso"] if c not in dado]
    return frase + (f" Pesou mais: {' e '.join(pesou)}." if pesou else "") + (f" Usei o valor típico de {', '.join(falta)}." if falta else "")


def _serie(m: Any, a: dict[str, Any]) -> str:
    nomes = [str(q) for q in m.modelo["nomes_frente"]]
    if (dia := a.get("dia")) and dia not in nomes:
        return f"A previsão vai de {nomes[0]} a {nomes[-1]}, e {dia} está fora dela."
    n = max(1, min(int(a.get("periodos") or 1), len(nomes)))
    ls = [f"{d}: {num(f)}, entre {num(f - x)} e {num(f + x)}" for d, f, x in zip(nomes, m.modelo["frente"], m.modelo["faixas"], strict=False)]
    ls = [ls[nomes.index(dia)]] if dia else ls[:n]
    return ls[0] + "." if len(ls) == 1 else "\n".join(f"• {l}" for l in ls)


def _de_modelo(n: No, m: Any) -> Ferramenta:
    if m.fam == "tabela":
        props = {p["coluna"]: {"type": "number"} if p["tipo"] == "numero" else {"type": "string", "enum": p["valores"]} for p in m.modelo["preparo"]}
        return Ferramenta(nome_tecnico("prever", n.rotulo), n.id, n.rotulo, f"Prevê {m.modelo['alvo']} para um caso novo, descrito no pedido, que não precisa estar em nenhuma tabela. Passe só o que o pedido disser: o que faltar recebe o valor típico.", _esquema(props), lambda a: _prever(m, a), "caso", dado=m)
    if m.fam == "serie":
        return Ferramenta(nome_tecnico("prever", n.rotulo), n.id, n.rotulo, f"Diz a previsão de {m.modelo['nomes_frente'][0]} a {m.modelo['nomes_frente'][-1]}, com a data de cada valor. Para um dia só, use a linha da data dele.", _esquema({"dia": {"type": "string", "enum": [str(q) for q in m.modelo["nomes_frente"]]}, "periodos": {"type": "integer", "minimum": 1, "maximum": len(m.modelo["frente"])}}), lambda a: _serie(m, a), "serie", dado=m)
    return Ferramenta(nome_tecnico("escrever", n.rotulo), n.id, n.rotulo, "Continua um texto com o modelo pequeno treinado aqui. Ele escreve no estilo do que estudou, e pode inventar.", _esquema({"comeco": {"type": "string"}}, ("comeco",)), lambda a: f"{a.get('comeco', '')} {continuar(m, str(a.get('comeco', '')), 60, 0.4, 7)}", "texto", dado=m)


def _de_comparacao(n: No, corpo: dict[str, Any]) -> Ferramenta:
    linhas = "\n".join(f"• {i['modelo']}: {i['placar']} ({i['contra']['texto'].lower()})" for i in corpo["itens"])
    return Ferramenta(nome_tecnico("comparacao", n.rotulo), n.id, n.rotulo, "Mostra a comparação entre os modelos ligados.", _esquema({}), lambda a: linhas, "comparar")


# ---------------------------------------------------------------- memória e conhecimento
def lembrar(itens: list[str], texto: str) -> str:
    t = texto.strip()[:300]
    if not t:
        raise ErroArqueia("Diga o que devo guardar.")
    if len(itens) >= 200:
        raise ErroArqueia("A memória chegou a 200 anotações. Apague algumas no bloco Memória.")
    if t not in itens:
        itens.append(t)
    return f"Guardei: {t}"


def perguntar_grafo(fatos: list[list[str]], quem: str) -> str:
    """Fatos sobre alguém e o que está a até dois passos dele."""
    q = simples(quem)
    nomes = {n for f in fatos for n in (f[0], f[2])}
    achou = [n for n in nomes if simples(n) in q or (len(q) > 2 and q in simples(n))]
    if not achou:
        return f"Não há fatos sobre {quem}."
    fronteira, vistos, out = set(achou), set(), []
    for passo in range(2):
        novos = set()
        for f in fatos:
            if (f[0] in fronteira or f[2] in fronteira) and tuple(f) not in vistos:
                vistos.add(tuple(f))
                out.append(f"• {'por ligação: ' if passo else ''}{f[0]} {f[1]} {f[2]}")
                novos |= {f[0], f[2]}
        fronteira = novos
    return "\n".join(out[:20])


def montar(pid: str, g: Grafo, cap: str, fluxo: Fluxo, mudar: Callable[[str, dict[str, Any]], None]) -> tuple[list[Ferramenta], list[str]]:
    """(ferramentas de dentro da Arqueia, avisos). As de fora são abertas depois, com permissão."""
    out, avisos = [], []
    for n in g.ligados(cap):
        if n.tipo in ("llm", "cap_agente") or g.decide(n):  # o núcleo e os colegas não são ferramentas daqui
            continue
        try:
            if n.bloco.familia:
                out.append(_de_modelo(n, fluxo.m.no_fluxo(pid, n.id).com_prompt(n.params.get("prompt"))))
                continue
            s = fluxo.saida(pid, g, n.id)
            if s.tabela is not None:
                out.append(f := _de_tabela(n, s.tabela))
                if s.corpo.get("tipo") == "dimensionar":  # “quantos” pergunta por esta coluna, e não pelo número de linhas
                    f.extra = {"quantos": s.corpo["recurso"], "soma": "total" in s.corpo}
            elif s.corpo.get("tipo") == "comparar":
                out.append(_de_comparacao(n, s.corpo))
        except ErroArqueia as e:
            avisos.append(f"{n.rotulo}: {e.mensagem}")
    usados = g.usados(cap)
    for n in g.filhos(cap):
        if n.id not in usados:
            continue
        if n.tipo == "memoria":
            itens = [str(i) for i in n.params["itens"]]

            def guardar(a: dict[str, Any], itens: list[str] = itens, nid: str = n.id) -> str:
                r = lembrar(itens, str(a.get("texto", "")))
                mudar(nid, {"itens": itens})
                return r

            out.append(Ferramenta(nome_tecnico("guardar", n.rotulo), n.id, n.rotulo, "Guarda uma informação que a pessoa pediu para lembrar.", _esquema({"texto": {"type": "string"}}, ("texto",)), guardar, "guardar", dado=itens))
            out.append(Ferramenta(nome_tecnico("ler", n.rotulo), n.id, n.rotulo, "Lê tudo o que foi guardado.", _esquema({}), lambda a, itens=itens: "\n".join(f"• {i}" for i in itens) or "Ainda não guardei nada.", "lembrar", dado=itens))
        elif n.tipo == "conhecimento":
            fatos = [[str(x) for x in f[:3]] for f in n.params["fatos"] if len(f) >= 3]
            nomes = sorted({x for f in fatos for x in (f[0], f[2])})[:60]
            out.append(Ferramenta(nome_tecnico("perguntar", n.rotulo), n.id, n.rotulo, f"Diz quem é quem e o que está ligado a quê: quem atende, quem usa, de quem é. Tem fatos sobre: {', '.join(nomes)}.", _esquema({"sobre": {"type": "string"}}, ("sobre",)), lambda a, fatos=fatos: perguntar_grafo(fatos, str(a.get("sobre", ""))), "grafo", dado=fatos))
    vistos: dict[str, int] = {}
    for f in out:
        k = vistos[f.nome] = vistos.get(f.nome, 0) + 1
        if k > 1:
            f.nome = f"{f.nome}_{k}"
    return out, avisos
