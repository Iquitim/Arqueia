"""Datas ditas em um pedido: “amanhã”, “sexta”, “dia 24” ou 24/12. Só regras, sem modelo."""

from __future__ import annotations

import re
from datetime import date, timedelta

from arqueia.agente.ferramentas import simples
from arqueia.dominio import relogio
from arqueia.dominio.tabela import Tabela, ler_data

_DIAS = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
_MESES = ("janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
_PERTO = (("depois de amanha", 2), ("amanha", 1), ("anteontem", -2), ("ontem", -1), ("hoje", 0))


def hoje() -> date:
    return relogio.hoje()


def coluna(t: Tabela) -> str | None:
    """A primeira coluna em que todos os valores são datas. A de uma previsão guarda datas como texto."""
    for c in t.nomes:
        if t.tipos[c] != "numero" and (vs := [str(v) for v in t.col[c][:200] if v]) and all(ler_data(v) for v in vs):
            return c
    return None


def _data(a: int, m: int, d: int) -> date | None:
    try:
        return date(a, m, d)
    except ValueError:
        return None


def _mais_perto(quais: list[date], agora: date) -> date | None:
    """A próxima, contando hoje. Se todas já passaram, a última."""
    return min((d for d in quais if d >= agora), default=max(quais, default=None))


def pedida(texto: str, tem: list[date]) -> date | None:
    """A data de que o pedido fala. ``tem`` são as datas da tabela: “sexta” é a próxima sexta que está nela."""
    t, agora = simples(texto), hoje()
    if m := re.search(r"\b(\d{4})-(\d\d)-(\d\d)\b", t):
        return _data(*(int(q) for q in m.groups()))
    for p, n in _PERTO:
        if re.search(rf"\b{p}\b", t):
            return agora + timedelta(days=n)
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d\d))?\b", t)
    d, mes, ano = (int(m[1]), int(m[2]), m[3]) if m else (0, 0, None)
    if not m and (m := re.search(rf"\b(\d{{1,2}}) de ({'|'.join(_MESES)})(?: de (\d{{4}}))?\b", t)):
        d, mes, ano = int(m[1]), _MESES.index(m[2]) + 1, m[3]
    if m:
        if ano:
            return _data(int(ano) + (2000 if len(ano) == 2 else 0), mes, d)
        return _mais_perto([q for q in tem if (q.day, q.month) == (d, mes)], agora) or _data(agora.year, mes, d)
    if m := re.search(r"\bdia (\d{1,2})\b", t):
        return _mais_perto([q for q in tem if q.day == int(m[1])], agora) or _data(agora.year, agora.month, int(m[1]))
    if m := re.search(rf"\b({'|'.join(_DIAS)})(?:-feira| feira)?\b", t):
        n = _DIAS.index(m[1])
        return _mais_perto([q for q in tem if q.weekday() == n], agora) or agora + timedelta(days=(n - agora.weekday()) % 7)
    return None


def filtro(texto: str, t: Tabela) -> dict[str, str] | None:
    """O filtro da linha pedida, escrito como a tabela escreve a data. Se a data não está lá, o filtro diz qual faltou."""
    if (c := coluna(t)) is None:
        return None
    por = {d: str(v) for v in t.col[c] if v and (d := ler_data(str(v)))}
    d = pedida(texto, list(por))
    return None if d is None else {"coluna": c, "op": "=", "valor": por.get(d, d.isoformat())}


def na_previsao(texto: str, nomes: list[str]) -> str | None:
    """O dia pedido a uma previsão diária. Nas semanais e mensais, “amanhã” não aponta para um período, e vale o próximo."""
    dias = [ler_data(q) for q in nomes]
    if len(dias) < 2 or None in dias or (dias[1] - dias[0]).days != 1:
        return None
    d = pedida(texto, dias)
    return d.isoformat() if d else None
