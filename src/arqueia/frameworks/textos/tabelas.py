"""Perguntas a uma tabela em CSV: filtrar, ordenar e fazer uma conta. Só usa o que já vem com o Python."""

import csv
import re
import unicodedata
from pathlib import Path

PASTA = Path(__file__).parent / "dados"
MAX_LINHAS = 12


def _simples(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c)).strip()


def _numero(t):
    try:
        return float(str(t).replace(",", "."))
    except ValueError:
        return None


def _mostrar(v):
    return "vazio" if v in (None, "") else f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _coluna(nome, colunas):
    achou = next((c for c in colunas if _simples(c) == _simples(nome)), None)
    if achou is None:
        raise ValueError(f"A tabela não tem a coluna {nome}. Colunas: {', '.join(colunas)}.")
    return achou


def consultar(arquivo, filtros=(), conta="listar", coluna="", ordenar_por="", do_maior=False):
    """``filtros``: textos como "clima = chuva" ou "itens > 5". Todos precisam valer."""
    with (PASTA / arquivo).open(encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))
    colunas = list(linhas[0]) if linhas else []
    try:
        for filtro in filtros or []:
            m = re.fullmatch(r"\s*(.+?)\s*(>=|<=|=|>|<)\s*(.*?)\s*", str(filtro))
            if not m:
                return f"Não entendi o filtro “{filtro}”. Escreva: coluna, um destes sinais (= > < >= <=) e o valor."
            c, op, v = _coluna(m[1], colunas), m[2], m[3]
            q = _numero(v)

            def passa(l, c=c, op=op, v=v, q=q):
                a = _numero(l[c])
                if a is None or q is None:
                    return _simples(l[c]) == _simples(v) if op == "=" else str(l[c]) > v if op[0] == ">" else str(l[c]) < v
                return {"=": a == q, ">": a > q, "<": a < q, ">=": a >= q, "<=": a <= q}[op]

            linhas = [l for l in linhas if passa(l)]
        if ordenar_por:
            c = _coluna(ordenar_por, colunas)
            linhas.sort(key=lambda l: (0, _numero(l[c]), "") if _numero(l[c]) is not None else (1, 0, _simples(l[c])), reverse=do_maior)
        if conta == "contar":
            return f"{len(linhas)} {'linha' if len(linhas) == 1 else 'linhas'}."
        if not linhas:
            return "Nenhuma linha com essas condições."
        if conta in ("somar", "media", "maior", "menor"):
            if not coluna:
                return "Diga de qual coluna fazer a conta."
            c = _coluna(coluna, colunas)
            vs = [(v, l) for l in linhas if (v := _numero(l[c])) is not None]
            if not vs:
                return f"A coluna {c} não tem números."
            if conta == "somar":
                return f"Soma de {c}: {_mostrar(sum(v for v, _ in vs))}, em {len(vs)} linhas."
            if conta == "media":
                return f"Média de {c}: {_mostrar(sum(v for v, _ in vs) / len(vs))}, em {len(vs)} linhas."
            v, l = (max if conta == "maior" else min)(vs, key=lambda q: q[0])
            return f"{conta.capitalize()} {c}: {_mostrar(v)}. " + ", ".join(f"{k}: {_mostrar(x)}" for k, x in l.items())
    except ValueError as e:
        return str(e)
    if len(linhas) == 1:
        return ", ".join(f"{k}: {_mostrar(x)}" for k, x in linhas[0].items())
    corpo = [" | ".join(_mostrar(x).replace("|", "/") for x in l.values()) for l in linhas[:MAX_LINHAS]]
    return "\n".join([f"{len(linhas)} linhas" + (f", aqui as primeiras {MAX_LINHAS}:" if len(linhas) > MAX_LINHAS else ":"), " | ".join(colunas), *corpo])
