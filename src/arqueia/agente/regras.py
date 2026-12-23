"""Condutor por regras: entende pedidos diretos, sem modelo nenhum. Cada escolha dele pode ser explicada."""

from __future__ import annotations

import re
from itertools import pairwise
from typing import Any

from arqueia.agente import datas
from arqueia.agente.ferramentas import Ferramenta, simples

VAZIAS = set(["a", "o", "as", "os", "um", "uma", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "e", "que", "com", "para", "por", "qual", "quais", "quanto", "quantos", "quantas", "me", "mostre", "mostra", "diga", "ver", "tem", "sao", "foi", "ser", "esta", "estao", "os", "meu", "minha", "se", "eu", "voce", "vai", "mais", "menos"])
_CONTAS = (("contar", ("quantos", "quantas", "conte", "numero de")), ("somar", ("soma", "some", "total")), ("media", ("media", "em geral")), ("maior", ("maior", "mais alto", "maximo", "mais caro", "mais longe")), ("menor", ("menor", "mais baixo", "minimo", "mais barato", "mais perto")))
_NUM = r"(-?\d+(?:[.,]\d+)?)"


def palavras(t: str) -> set[str]:
    return {p[:-1] if len(p) > 4 and p.endswith("s") else p for p in re.findall(r"[a-z0-9]+", simples(t)) if p not in VAZIAS and len(p) > 1}


def _colunas(texto: str, nomes: list[str]) -> list[str]:
    ps = palavras(texto)
    return [c for c in nomes if palavras(c) and len(palavras(c) & ps) >= max(1, (len(palavras(c)) + 1) // 2)]


def _numero_de(texto: str, coluna: str) -> float | None:
    """O número escrito logo depois ou logo antes do nome da coluna: “distância 40” ou “40 de distância”."""
    t = simples(texto)
    for p in sorted(palavras(coluna), key=len, reverse=True):
        for m in (re.search(rf"\b{p}\w*\W+(?:de|e|igual a|=|:)?\s*{_NUM}", t), re.search(rf"{_NUM}\s*(?:de\s+)?{p}", t)):
            if m:
                return float(m[1].replace(",", "."))
    return None


def _caso(texto: str, f: Ferramenta) -> dict[str, Any]:
    caso: dict[str, Any] = {}
    t = simples(texto)
    for p in f.dado.modelo["preparo"]:
        c = p["coluna"]
        if p["tipo"] == "numero":
            v = _numero_de(texto, c)
            if v is not None:
                caso[c] = v
        else:
            v = next((q for q in p["valores"] if re.search(rf"\b{re.escape(simples(q))}\b", t)), None)
            if v is not None:
                caso[c] = v
    return caso


def _sim_ou_nao(t: str, coluna: str, valores: list[str]) -> str | None:
    """Numa coluna de sim ou não, “quais vão atrasar” pede o sim, e “quais não atrasaram”, o não."""
    por = {simples(v): v for v in valores}
    if not por or not set(por) <= {"sim", "nao"}:
        return None
    for p in palavras(coluna):
        if len(p) >= 5 and (m := re.search(rf"\b{p[:5]}\w*", t)):
            return por.get("nao" if re.search(r"\b(nao|sem)\b", t[: m.start()]) else "sim")
    return None


def _limite(t: str, c: str) -> dict[str, Any] | None:
    for p in sorted(palavras(c), key=len, reverse=True):
        if m := re.search(rf"\b{p}\w*\W+(acima de|abaixo de|maior que|menor que|mais de|menos de|=|igual a)\s*{_NUM}", t):
            return {"coluna": c, "op": "=" if m[1] in ("=", "igual a") else ">" if m[1] in ("acima de", "maior que", "mais de") else "<", "valor": m[2]}
    return None


def _consulta(texto: str, f: Ferramenta) -> tuple[float, dict[str, Any]]:
    t, tab = simples(texto), f.dado
    filtros, usadas = [], set()
    dia = datas.filtro(t.replace(simples(f.rotulo), " "), tab)  # em “Pedidos de hoje”, hoje é do nome
    for c in tab.nomes:
        if dia and c == dia["coluna"]:
            continue
        if tab.tipos[c] == "numero":
            if lim := _limite(t, c):
                filtros.append(lim)
                usadas.add(c)
            continue
        if (sn := _sim_ou_nao(t, c, tab.col[c].tolist())) and c not in usadas:
            filtros.append({"coluna": c, "op": "=", "valor": sn})
            usadas.add(c)
            continue
        for v in dict.fromkeys(tab.col[c].tolist()[:2000]):
            if len(str(v)) > 1 and re.search(rf"(?<!\w){re.escape(simples(v))}(?!\w)", t):
                filtros.append({"coluna": c, "op": "=", "valor": str(v)})
                usadas.add(c)
                break
    contas = [k for k, ps in _CONTAS if any(re.search(rf"\b{p}\b", t) for p in ps)]
    conta = contas[0] if contas else "listar"
    cols = [c for c in _colunas(texto, tab.nomes) if tab.tipos[c] == "numero" and c not in usadas]
    sinais = len(cols)
    if f.extra.get("quantos") and not re.search(r"\blinhas?\b", t):
        conta, cols = _quantidade(t, f, contas, cols, dia)
    elif conta == "contar" and cols and not filtros:  # “quantas pessoas” pede a coluna, e não o número de linhas
        conta = "listar" if not dia else "valor" if tab.col[dia["coluna"]].tolist().count(dia["valor"]) == 1 else "contar"
    elif conta == "contar" and cols and not dia and _pede_a_coluna(t, tab, cols[0]):  # “quantas caixas no Norte” pede o valor
        conta = "valor" if _linhas_com(tab, filtros) == 1 else "somar"
    if conta in ("somar", "media", "maior", "menor") and not cols:
        nums = [c for c in tab.nomes if tab.tipos[c] == "numero"]
        if len(nums) != 1:
            conta = "contar" if conta == "somar" else "listar"
        cols = nums[:1]
        sinais = len(cols)
    a: dict[str, Any] = {"conta": conta}
    if filtros or dia:
        a["filtros"] = filtros + ([dia] if dia else [])
    if conta in ("valor", "somar", "media", "maior", "menor"):
        a["coluna"] = cols[0]
    nota = 1.5 * len(filtros) + sinais + (0.5 if conta != "listar" else 0) + 0.5 * len(_colunas(texto, tab.nomes))
    return nota, a


def _pede_a_coluna(t: str, tab: Any, c: str) -> bool:
    """O nome da coluna vem logo depois de “quantos”. Uma coluna que só numera as linhas, como o código do pedido, não se soma."""
    v = [float(x) for x in tab.col[c].tolist()]
    numera = len(v) > 1 and all(b - a == 1 for a, b in pairwise(v))
    return not numera and any(re.search(rf"\bquant[oa]s\s+(?:\w+\s+)?{re.escape(p)}", t) for p in palavras(c))


def _linhas_com(tab: Any, filtros: list[dict[str, Any]]) -> int:
    if any(f["op"] != "=" or tab.tipos[f["coluna"]] == "numero" for f in filtros):
        return 0
    return sum(all(simples(str(tab.col[f["coluna"]][i])) == simples(f["valor"]) for f in filtros) for i in range(tab.n))


def _quantidade(t: str, f: Ferramenta, contas: list[str], cols: list[str], dia: Any) -> tuple[str, list[str]]:
    """Num bloco Calcular quantos, a resposta é a quantidade calculada, a não ser que o pedido diga outra coluna."""
    cols = cols or [f.extra["quantos"]]
    if outra := next((k for k in contas if k != "contar"), None):
        return outra, cols
    if dia:
        return "valor", cols
    pede = "contar" in contas or re.search(r"\b(quant[oa]|precis\w+)\b", t)
    return ("somar" if pede and f.extra["soma"] else "listar"), cols


def _nome(texto: str, f: Ferramenta) -> float:
    a = palavras(f.rotulo)
    return 3.0 * len(a & palavras(texto)) / max(1, len(a))


def _pontuar(texto: str, f: Ferramenta) -> tuple[float, dict[str, Any]]:
    t, base = simples(texto), _nome(texto, f)
    if f.tipo == "tabela":
        n, a = _consulta(texto, f)
        return base + n, a
    if f.tipo == "caso":
        a = _caso(texto, f)
        quer = bool(re.search(r"\b(prev\w*|chance|risco|vai|sera|estim\w*|se)\b", t))
        return base + 1.2 * len(a) + (1 if quer else 0) + (1 if palavras(f.dado.modelo["alvo"]) & palavras(texto) else 0) - (0 if a else 1.5), a
    if f.tipo == "serie":
        quer = bool(re.search(r"\b(previs\w*|prever|amanha|proxim\w*|semana|futuro)\b", t))
        m = re.search(r"\b(\d+)\s*(dias|periodos|semanas|meses)", t)
        n = int(m[1]) if m else 7 if "semana" in t else 1 if "amanha" in t else 3
        dia = None if m else datas.na_previsao(texto.replace(f.rotulo, " "), [str(q) for q in f.dado.modelo["nomes_frente"]])
        return base + (2.2 if quer else 0), {"dia": dia} if dia else {"periodos": n}
    if f.tipo == "texto":
        m = re.search(r"(?:escreva|continue|complete|crie|conte)\b(?:[^:]{0,40}:)?\s*(.+)", texto, re.I | re.S)
        return (base + 3 if m else base * 0.6), {"comeco": (m[1] if m else texto).strip(" .“”\"")}
    if f.tipo == "guardar":
        m = re.match(r"\s*(?:por favor,?\s*)?(?:lembre(?:-se)?|guarde|anote|memorize)\s*(?:que|de que|:|se de que)?\s*(.+)", texto, re.I | re.S)
        return (9 if m else 0), {"texto": m[1].strip() if m else ""}
    if f.tipo == "lembrar":
        return (8 if re.search(r"\b(o que (voce )?(lembra|sabe sobre mim|guardou|anotou)|sua memoria|suas anotacoes)\b", t) else _semelhante(texto, f.dado)), {}
    if f.tipo == "grafo":
        nomes = {x for q in f.dado for x in (q[0], q[2])}
        achou = [n for n in nomes if re.search(rf"(?<!\w){re.escape(simples(n))}(?!\w)", t)]
        relacao = bool({r for q in f.dado for r in palavras(q[1])} & palavras(texto))
        return base + (2.6 if achou else 0) + (1 if achou and relacao else 0), {"sobre": max(achou, key=len) if achou else texto}
    if f.tipo == "colega":  # vale o que ele sabe usar, e também o que a ficha diz dele
        sabe = max((_pontuar(texto, q)[0] for q in f.dado), default=0.0)
        return base + max(0.8 * sabe, 0.6 * _semelhante(texto, [f.como])), {"pergunta": texto}
    if f.tipo == "comparar":
        return base + (4 if re.search(r"\b(compar\w*|melhor modelo|qual modelo)\b", t) else 0), {}
    return base + _semelhante(texto, [f.como]) * 0.6 + (2 if simples(f.extra.get("nome", "")) in t and f.extra.get("nome") else 0), _args_fora(texto, f)


def _semelhante(texto: str, itens: list[str]) -> float:
    ps = palavras(texto)
    return max((1.2 * len(ps & palavras(i)) for i in itens), default=0.0)


def _args_fora(texto: str, f: Ferramenta) -> dict[str, Any]:
    """Para ferramentas de fora, só preenche o que é óbvio: um texto único ou números na ordem."""
    props = f.esquema.get("properties", {})
    precisa = f.esquema.get("required") or list(props)[:1]
    nums = [float(q.replace(",", ".")) for q in re.findall(_NUM, texto)]
    out: dict[str, Any] = {}
    for k in precisa:
        t = props.get(k, {}).get("type")
        if t in ("number", "integer") and nums:
            v = nums.pop(0)
            out[k] = int(v) if t == "integer" or v.is_integer() else v
        elif t == "string":
            out[k] = texto.split(":", 1)[1].strip() if ":" in texto else texto
    return out


def escolher(texto: str, fs: list[Ferramenta]) -> tuple[Ferramenta, dict[str, Any]] | None:
    """A ferramenta com mais sinais no pedido, se houver sinais suficientes."""
    notas = [(*_pontuar(texto, f), f) for f in fs]
    if not notas:
        return None
    nota, args, f = max(notas, key=lambda q: q[0])
    return (f, args) if nota >= 1.5 else None


def preencher(texto: str, fs: list[Ferramenta]) -> tuple[Ferramenta, dict[str, Any]]:
    """O bloco já foi escolhido. Falta tirar do pedido os nomes e números que ele usa."""
    _, args, f = max(((*_pontuar(texto, f), f) for f in fs), key=lambda q: q[0])
    return f, args


def sugestoes(fs: list[Ferramenta]) -> list[str]:
    """Pedidos que funcionam com o que está ligado."""
    out = []
    for f in fs:
        if f.tipo == "tabela":
            txt = next((c for c in f.dado.nomes if f.dado.tipos[c] == "tipo" and 1 < len(set(f.dado.col[c].tolist())) < 15), None)
            out.append(f"Mostre {f.rotulo}" + (f" com {f.dado.col[txt][0]}" if txt and f.dado.n else ""))
        elif f.tipo == "caso":
            ps = [p for p in f.dado.modelo["preparo"] if p["tipo"] == "numero"][:2]
            out.append(f"{f.rotulo}: " + " e ".join(f"{p['coluna']} {round(p['max'] * 0.8)}" for p in ps) if ps else f"Prever com {f.rotulo}")
        elif f.tipo == "serie":
            out.append(f"{f.rotulo} para 7 dias")
        elif f.tipo == "colega":
            out += sugestoes(f.dado)[:2]
        elif f.tipo == "guardar":
            out.append("Lembre que segunda é dia de inventário")
        elif f.tipo == "grafo" and f.dado:
            out.append(f"O que você sabe sobre {f.dado[0][0]}?")
        elif f.tipo == "comparar":
            out.append("Qual modelo foi melhor?")
    return out[:6]
