"""Roda um projeto gerado dentro da Arqueia. Não vai no projeto que a pessoa leva.

Fica aberto entre um pedido e outro: abrir um framework demora mais do que responder.
"""

import functools
import json
import os
import sys
import time
import traceback
import urllib.request

ONDE, CHAVE = os.environ["PONTE"], os.environ["LLM_CHAVE"]
sem_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def avisar(**x):
    p = urllib.request.Request(f"{ONDE}/eventos", json.dumps(x, ensure_ascii=False).encode(), {"authorization": f"Bearer {CHAVE}", "content-type": "application/json"})
    with sem_proxy.open(p, timeout=60) as r:
        return json.load(r)


def vigiar(modulo, nome):
    f, conta = getattr(modulo, nome), [0]

    @functools.wraps(f)
    def g(*a, **k):
        conta[0] += 1
        i, t0 = f"{nome}{conta[0]}", time.monotonic()
        avisar(t="usa", i=i, nome=nome, com={**{str(n): repr(v)[:300] for n, v in enumerate(a)}, **{n: str(v)[:300] for n, v in k.items() if v is not None}})
        try:
            r = f(*a, **k)
        except Exception as e:
            avisar(t="usou", i=i, erro=str(e)[:500], ms=round(1000 * (time.monotonic() - t0)))
            raise
        avisar(t="usou", i=i, voltou=str(r)[:2000], ms=round(1000 * (time.monotonic() - t0)))
        return r

    setattr(modulo, nome, g)


def main():
    try:
        import ferramentas

        for nome in json.loads(os.environ["FERRAMENTAS"]):
            vigiar(ferramentas, nome)
        import equipe
    except BaseException as e:
        avisar(t="falhou", erro=str(e)[:500], detalhe=traceback.format_exc()[-3000:])
        os._exit(1)
    avisar(t="pronto")
    for linha in sys.stdin:
        try:
            avisar(t="resposta", texto=str(equipe.conversar(json.loads(linha))))
        except Exception as e:
            avisar(t="resposta", erro=str(e)[:500] or type(e).__name__, detalhe=traceback.format_exc()[-3000:])
    os._exit(0)


main()
