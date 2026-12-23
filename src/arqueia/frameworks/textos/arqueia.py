"""Chama os modelos na Arqueia aberta neste computador. Ligue o serviço local e copie o endereço e a chave para o arquivo .env."""

import json
import os
import urllib.error
import urllib.parse
import urllib.request


def chamar(nome, dados):
    pedido = urllib.request.Request(
        f"{os.environ.get('ARQUEIA_URL', 'http://127.0.0.1:47851')}/modelos/{urllib.parse.quote(nome)}",
        json.dumps(dados).encode(),
        {"content-type": "application/json", "authorization": f"Bearer {os.environ.get('ARQUEIA_CHAVE', '')}"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"A Arqueia recusou o pedido: {e.read().decode('utf-8', 'replace')[:300]}") from e
    except urllib.error.URLError as e:
        raise RuntimeError("A Arqueia não respondeu. Abra o programa e ligue o serviço local.") from e


def _numero(v):
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def prever_caso(nome, alvo, caso, tipico):
    dado = {c: v for c, v in caso.items() if v not in (None, "")}
    r, falta = chamar(nome, {**tipico, **dado}), [c for c in caso if c not in dado]
    fala = f"{alvo}: {r['resposta']}, com {100 * r['chances'][r['resposta']]:.0f}% de chance." if "chances" in r else f"{alvo}: {_numero(r['resposta'])}."
    return fala + (f" Usei o valor típico de {', '.join(falta)}." if falta else "")


def prever_periodos(nome, dias, quantos):
    r = chamar(nome, {"quantos": max(1, min(int(quantos or 1), len(dias)))})
    return "\n".join(f"{d}: {_numero(v)}" for d, v in zip(dias, (q["valor"] for q in r["previsoes"]), strict=False))


def continuar_texto(nome, comeco):
    return f"{comeco} {chamar(nome, {'texto': comeco})['texto']}"
