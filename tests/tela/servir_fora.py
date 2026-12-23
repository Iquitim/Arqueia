"""Como servir.py, com um agente que chama um serviço de fora e um fine-tuning pequeno pronto para unir. Uso: servir_fora.py <pasta>"""

import json
import os
import socket
import sys
from pathlib import Path

import numpy as np
import uvicorn

from arqueia.agente import rede, regras
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import Fio, No
from arqueia.exportar import gguf_texto as g


class Frete:
    def __init__(self, *_): ...
    def perguntar(self, _): return "O frete custa 32 reais."  # fmt: skip
    def fechar(self): ...


def agente(lab):
    pid = lab.dep.criar("Agente com frete")
    f = lab.grafo(pid)
    for i, tipo, pai, x, mais in (("ag", "cap_agente", None, 300, {}), ("p", "pedido", "ag", 20, {}), ("c", "condutor", "ag", 206, {}), ("r", "resposta", "ag", 392, {}), ("fora", "a2a", "ag", 206, {"endereco": "https://frete.exemplo.test/a2a"})):
        f.nos.append(No(id=i, tipo=tipo, x=x, y=240 if i == "fora" else 60, nome={"ag": "Atendente", "fora": "Transportadora"}.get(i), pai=pai, params={**BLOCOS[tipo].params, **mais}))
    f.fios += [Fio(de="p", para="c"), Fio(de="c", para="r"), Fio(de="fora", para="c")]
    lab.dep.gravar_grafo(pid, f)


def ajuste(app):
    lab, r = app.state.lab, np.random.default_rng(0)
    d, n = lab.ajustes.pasta / ("c" * 12), "blk.0.attn_q.weight"
    d.mkdir(parents=True)
    arq = [g._campo("general.architecture", 8, "qwen3")]
    d.joinpath("ajuste.gguf").write_bytes(g.arquivo([*arq, g._campo("adapter.lora.alpha", 6, 8.0)], {f"{n}.lora_a": r.normal(size=(4, 64)).astype("f4"), f"{n}.lora_b": r.normal(size=(64, 4)).astype("f4")}))
    original = lab.pastas.raiz / "original.gguf"
    original.write_bytes(g.arquivo(arq, {n: r.normal(size=(64, 64)).astype("f4")}))
    d.joinpath("ajuste.json").write_text(json.dumps({"nome": "Atendente da loja", "modelo": "qwen3-06b", "quando": "2026-12-22", "pares": 120, "prova": 12, "erro": [2.4, 0.6], "ferramentas": [4, 4, 5], "segundos": 90, "melhor_passo": 60, "respostas": [], "na_prova": [], "receita": {"passos": 80, "tecnica": "lora", "onde": "placa"}}), encoding="utf-8")
    app.state.levar_ajuste._original = lambda _: ("x", original)
    app.state.levar_ajuste.conferir = lambda *_: 0.1


if __name__ == "__main__":
    os.environ.setdefault("ARQUEIA_HOJE", "2026-12-22")
    rede.A2a = Frete
    normal = regras.escolher
    regras.escolher = lambda t, fs: next(((f, {"pergunta": t}) for f in fs if f.fora), None) or normal(t, fs)
    s = socket.create_server(("127.0.0.1", 0))
    app = criar(Pastas(Path(sys.argv[1])), chave="teste")
    agente(app.state.lab)
    ajuste(app)
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
