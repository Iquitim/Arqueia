"""Usa os modelos treinados que vieram junto, na pasta modelos. Cada um tem números e um programa curto, que só pede o NumPy."""

import importlib
import json
import sys
from functools import cache
from pathlib import Path

PASTA = Path(__file__).parent / "modelos"


@cache
def abrir(nome, programa):
    """O programa de um dos modelos. Todos usam os mesmos nomes de arquivo, e por isso são abertos um de cada vez."""
    onde = PASTA / nome
    nomes = [f.stem for f in onde.glob("*.py")]
    antes = {n: sys.modules.pop(n) for n in nomes if n in sys.modules}
    sys.path.insert(0, str(onde))
    try:
        return importlib.import_module(programa)
    finally:
        sys.path.remove(str(onde))
        for n in nomes:
            sys.modules.pop(n, None)
        sys.modules.update(antes)


def _ler(nome, arquivo="modelo.json"):
    return json.loads((PASTA / nome / arquivo).read_text(encoding="utf-8"))


def _numero(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def prever_caso(nome, caso):
    """``caso``: coluna → valor. O que ficar de fora recebe o valor típico."""
    dado = {c: v for c, v in caso.items() if v not in (None, "")}
    r = abrir(nome, "usar").responder([{**_ler(nome, "exemplo.json")[0], **dado}])[0]
    alvo, falta = _ler(nome)["modelo"]["alvo"], [c for c in caso if c not in dado]
    fala = f"{alvo}: {r['resposta']}, com {100 * r['chances'][r['resposta']]:.0f}% de chance." if "chances" in r else f"{alvo}: {_numero(r['resposta'])}."
    return fala + (f" Usei o valor típico de {', '.join(falta)}." if falta else "")


def prever_periodos(nome, quantos):
    m = _ler(nome)["modelo"]
    quantos = max(1, min(int(quantos or 1), len(m["nomes_frente"])))
    valores = abrir(nome, "usar").proximos(quantos)
    return "\n".join(f"{d}: {_numero(v)}, entre {_numero(v - x)} e {_numero(v + x)}" for d, v, x in zip(m["nomes_frente"], valores, m["faixas"], strict=False))


def continuar_texto(nome, comeco):
    return f"{comeco} {abrir(nome, 'escrever').Modelo().escrever(comeco, temperatura=0.4)}"

