"""Como servir.py, com um LLM de roteiro e um framework de mentira no lugar dos doze: nada é baixado. Uso: servir_codigo.py <pasta>"""

import os
import socket
import sys
import time
from pathlib import Path

import uvicorn

from arqueia.agente import llm
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.frameworks import projeto
from arqueia.frameworks.ambiente import Ambientes

PRONTOS = {"langgraph", "crewai"}
EQUIPE = '''
import json, os, urllib.request
import ferramentas

def llm(quem, texto, tools):
    corpo = json.dumps({"model": "m", "messages": [{"role": "system", "content": f"Você é {quem}."}, {"role": "user", "content": texto}], "tools": tools}).encode()
    r = urllib.request.Request(os.environ["LLM_URL"] + "/chat/completions", corpo, {"content-type": "application/json", "authorization": "Bearer " + os.environ["LLM_CHAVE"]})
    return json.load(urllib.request.urlopen(r))["choices"][0]["message"]

def conversar(pedido):
    m = llm("Análise", pedido, [{"type": "function", "function": {"name": "prever_risco_de_saida", "description": "", "parameters": {"type": "object", "properties": {}}}}])
    f = m["tool_calls"][0]["function"]
    return llm("Oferta", pedido + ferramentas.prever_risco_de_saida(**json.loads(f["arguments"])), [])["content"]
'''


def roteiro(_modelo, falas, tools, _pensar=False):
    time.sleep(0.7)
    if tools:
        return llm.Resposta("", {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "prever_risco_de_saida", "arguments": {"plano": "básico", "reclamacoes": 4}}}]}, conta=[120, 15])
    return llm.Resposta("Ofereça desconto.", {"role": "assistant", "content": f"Ofereça desconto. {falas[-1]['content'][-60:]}"}, conta=[90, 20])


class Pronto:
    pronto, ocupa, python = True, 162_000_000, Path(sys.executable)


if __name__ == "__main__":
    os.environ.setdefault("ARQUEIA_HOJE", "2026-12-22")
    llm.pedir_ollama = roteiro
    completar, de = projeto.completar, Ambientes.de
    projeto.completar = lambda *a: {**completar(*a), "equipe.py": EQUIPE}
    Ambientes.de = lambda self, t: Pronto() if t.id in PRONTOS else de(self, t)
    from arqueia.frameworks import estudio

    estudio.ollama_modelos = lambda: ["roteiro"]
    s = socket.create_server(("127.0.0.1", 0))
    app = criar(Pastas(Path(sys.argv[1])), chave="teste")
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
