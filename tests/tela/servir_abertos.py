"""Como servir.py, com computador, internet, motor e treino de mentira, para testar os catálogos sem baixar nada. Uso: servir_abertos.py <pasta>"""

import hashlib
import json
import os
import socket
import sys
import time
from pathlib import Path

import httpx
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arqueia.abertos import complemento as cp
from arqueia.abertos import fichas, maquina
from arqueia.abertos.baixar import Baixas
from arqueia.abertos.dados import Dados
from arqueia.api.app import criar
from arqueia.config import Pastas
from test_abertos import cliente_de
from test_ajuste import FALSO
from test_dados_abertos import origem

DADO = b"GGUF" + bytes(6 << 20)


class Devagar(httpx.SyncByteStream):
    def __init__(self, dado):
        self.dado = dado

    def __iter__(self):
        for i in range(0, len(self.dado), 1 << 18):
            time.sleep(0.12)
            yield self.dado[i : i + (1 << 18)]


def entrega(r):
    ini = int(r.headers["range"].split("=")[1].split("-")[0]) if "range" in r.headers else 0
    h = {"content-range": f"bytes {ini}-{len(DADO) - 1}/{len(DADO)}"} if ini else {}
    return httpx.Response(206 if ini else 200, stream=Devagar(DADO[ini:]), headers=h)


def conversar(_ref, falas, ferramentas=None, *, escala=None, **_):
    time.sleep(0.05)
    t = falas[-1]["content"]
    return {"cancelado": False, "texto": f"{'Resposta ajustada' if escala else 'Resposta comum'} para: {t[:60]}", "chamadas": [], "uso": {"prompt_tokens": 40, "completion_tokens": 30}, "ritmo": 41.0, "pensou": "Pensei um pouco.", "cortou": False, "avisos": []}


def preparar(app, pasta):
    lab = app.state.lab
    ab = lab.abertos
    m = maquina.Maquina("AMD Ryzen 7 de teste", 16, 32 << 30, 20 << 30, [maquina.Placa("Vulkan0", "NVIDIA GeForce RTX 4060", 8 << 30, 7 << 30, True)], 300 << 30)
    ab.maquina = lambda _=False: m
    ab.baixas = Baixas(cliente_de(entrega))
    ab.conversar = conversar
    ab.motor.conversar = lambda *a, **x: conversar(None, [{"content": ""}])  # a medida de onde rodar
    lab.dados_abertos = Dados(cliente_de(origem))
    # O menor do catálogo fica do tamanho do arquivo de mentira.
    fichas.arquivos()["qwen35-08b"]["arquivos"][0].update(tamanho=len(DADO), sha256=hashlib.sha256(DADO).hexdigest())
    receitas = pasta / "receitas"
    receitas.mkdir(parents=True)
    (receitas / "treinar.py").write_text(FALSO.replace("for k in range", "import time\nfor k in range").replace("por_passo=0.01)", "por_passo=0.05); time.sleep(0.05)"), encoding="utf-8")
    cp.RECEITAS = receitas
    cp.Complemento.python = property(lambda _: sys.executable)
    antigo, ja = lab.ajustes.preparo, set()
    lab.ajustes.preparo = lambda k: {**(p := antigo(k)), "itens": [{**i, "tem": i["tem"] or k in ja} for i in p["itens"]], "pronto": k in ja}
    lab.ajustes.preparar = ja.add
    pecas = {"tem": True, "tipo": "placa", "ocupa": 3 << 30, "originais": 1}
    lab.ajustes.pecas = lambda: pecas
    lab.ajustes.remover_pecas = lambda: pecas.update(tem=False, ocupa=0, originais=0)
    lab.ajustes._converter = lambda _t: None


if __name__ == "__main__":
    s = socket.create_server(("127.0.0.1", 0))
    pasta = Path(sys.argv[1])
    os.environ.setdefault("ARQUEIA_HOJE", "2026-12-22")
    app = criar(Pastas(pasta), chave="teste")
    preparar(app, pasta)
    json.dumps(app.state.lab.abertos.ver())
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
