"""Roda uma função que a pessoa leu e autorizou. O código está em trazida.py, ao lado. Recebe os argumentos pela entrada, e devolve o resultado pela saída."""

import asyncio
import importlib.util
import inspect
import json
import sys

pedido = json.loads(sys.stdin.buffer.read())
fala, sys.stdout = sys.stdout.buffer, sys.stderr  # o que a função imprimir não se mistura com a resposta
try:
    ficha = importlib.util.spec_from_file_location("trazida", "trazida.py")
    m = sys.modules["trazida"] = importlib.util.module_from_spec(ficha)
    ficha.loader.exec_module(m)
    r = getattr(m, pedido["funcao"])(**pedido["args"])
    if inspect.isawaitable(r):

        async def esperar(x):
            return await x

        r = asyncio.run(esperar(r))
    saida = {"voltou": r if isinstance(r, str) else json.dumps(r, ensure_ascii=False, default=str)}
except ModuleNotFoundError as e:
    saida = {"erro": f"Falta a biblioteca {e.name}, que o ambiente do framework não tem."}
except Exception as e:
    saida = {"erro": f"{type(e).__name__}: {e}"[:600]}
fala.write(b"\n@@" + json.dumps(saida, ensure_ascii=False).encode("utf-8", "replace"))
fala.flush()
