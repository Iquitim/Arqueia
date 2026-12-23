"""Chama as ferramentas que vieram de outro projeto e devolve sempre um texto, que é o que o LLM lê."""

import asyncio
import inspect
import json
from concurrent.futures import ThreadPoolExecutor


def usar(funcao, **args) -> str:
    """O que o LLM não preencheu fica com o valor padrão da função."""
    r = funcao(**{k: v for k, v in args.items() if v is not None})
    if inspect.isawaitable(r):

        async def esperar():
            return await r

        with ThreadPoolExecutor(1) as t:  # o framework já pode estar dentro de um laço, e um laço não abre outro
            r = t.submit(asyncio.run, esperar()).result()
    return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, default=str)
