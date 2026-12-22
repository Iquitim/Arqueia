"""Sobe a Arqueia com um computador de exemplo, para as figuras não mostrarem o de quem gera o guia. O motor e os downloads são de verdade. Uso: servir_abertos.py <pasta>"""

import socket
import sys
from pathlib import Path

import uvicorn

from arqueia.abertos import maquina
from arqueia.api.app import criar
from arqueia.config import Pastas

if __name__ == "__main__":
    s = socket.create_server(("127.0.0.1", 0))
    app = criar(Pastas(Path(sys.argv[1])), chave="teste")
    m = maquina.Maquina("Computador de exemplo", 12, 32 << 30, 22 << 30, [maquina.Placa("Vulkan0", "NVIDIA GeForce RTX 4060 Ti", 16 << 30, 15 << 30, True)], 300 << 30)
    app.state.lab.abertos.maquina = lambda _=False: m
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
