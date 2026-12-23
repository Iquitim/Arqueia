"""Sobe a API numa porta livre, com dados descartáveis, para os testes de tela. Uso: servir.py <pasta>"""

import os
import socket
import sys
from pathlib import Path

import uvicorn

from arqueia.api.app import criar
from arqueia.config import Pastas

if __name__ == "__main__":
    os.environ.setdefault("ARQUEIA_HOJE", "2026-12-22")  # as datas dos exemplos partem de hoje
    s = socket.create_server(("127.0.0.1", 0))
    app = criar(Pastas(Path(sys.argv[1])), chave="teste")
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
