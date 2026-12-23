"""Anotações e fatos guardados em arquivos JSON, na pasta dados."""

import json
import unicodedata
from pathlib import Path

PASTA = Path(__file__).parent / "dados"


def _simples(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c))


def ler(arquivo):
    itens = json.loads((PASTA / arquivo).read_text(encoding="utf-8"))
    return "\n".join(f"• {i}" for i in itens) or "Ainda não guardei nada."


def guardar(arquivo, texto):
    f, texto = PASTA / arquivo, texto.strip()[:300]
    itens = json.loads(f.read_text(encoding="utf-8"))
    if not texto:
        return "Diga o que devo guardar."
    if texto not in itens:
        f.write_text(json.dumps([*itens, texto], ensure_ascii=False, indent=1), encoding="utf-8")
    return f"Guardei: {texto}"


def fatos_sobre(arquivo, quem):
    """Fatos sobre alguém e o que está a até dois passos dele."""
    fatos, q = json.loads((PASTA / arquivo).read_text(encoding="utf-8")), _simples(quem)
    nomes = {n for f in fatos for n in (f[0], f[2])}
    fronteira = {n for n in nomes if _simples(n) in q or (len(q) > 2 and q in _simples(n))}
    if not fronteira:
        return f"Não há fatos sobre {quem}."
    out = []
    for passo in range(2):
        perto = [f for f in fatos if f[0] in fronteira or f[2] in fronteira]
        for f in perto:
            linha = " ".join(f)
            if linha not in "\n".join(out):
                out.append(f"• {'por ligação: ' if passo else ''}{linha}")
        fronteira = {n for f in perto for n in (f[0], f[2])}
    return "\n".join(out[:20])
