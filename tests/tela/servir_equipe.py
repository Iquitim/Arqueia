"""Como servir.py, com um LLM de roteiro e um projeto com dois agentes prontos para virar equipe. Uso: servir_equipe.py <pasta>"""

import os
import socket
import sys
import time
from pathlib import Path

import uvicorn

from arqueia.agente import llm
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import Fio, No
from arqueia.dominio.tabela import Tabela
from arqueia.servico import entrada


def roteiro(_modelo, falas, tools, _pensar=False):
    """Chama cada colega uma vez e junta o que eles disseram. Sem colegas, só responde."""
    time.sleep(0.25)
    disse = [f["content"] for f in falas if f["role"] == "tool"]
    nomes = [t["function"]["name"] for t in tools if any(q in t["function"]["name"] for q in ("vendas", "escala"))]
    if len(disse) < len(nomes):
        pergunta = "qual a soma de caixas em Pedidos?" if "vendas" in nomes[len(disse)] else "qual a soma de pessoas em Entregadores?"
        campos = tools[[t["function"]["name"] for t in tools].index(nomes[len(disse)])]["function"]["parameters"]["properties"]
        return llm.Resposta("", {"role": "assistant", "content": "", "tool_calls": []}, [("", nomes[len(disse)], {next(iter(campos)): pergunta})], [40, 12])
    t = "Juntei os dois: " + " ".join(disse) if disse else "Sozinho, não sei."
    return llm.Resposta(t, {"role": "assistant", "content": t}, [], [60, 20])


def montar(lab):
    pid = lab.dep.criar("Dois agentes")
    g = lab.grafo(pid)

    def no(i, tipo, x, y, nome=None, pai=None, **p):
        g.nos.append(No(id=i, tipo=tipo, x=x, y=y, nome=nome, pai=pai, params={**BLOCOS[tipo].params, **p}))

    for k, (ag, tab, linhas) in enumerate((("Vendas", "Pedidos", [{"cliente": "Ana", "caixas": 4}, {"cliente": "Bia", "caixas": 6}]), ("Escala", "Entregadores", [{"dia": "2026-12-23", "pessoas": 7}, {"dia": "2026-12-24", "pessoas": 5}]))):
        a, y = f"a{k}", 160 * k
        no(f"t{k}", "tabela", 0, y, tab, arquivo=entrada.guardar_tabela(lab.dep, pid, Tabela.de_dicts(linhas)))
        no(a, "cap_agente", 300, y - 20, ag)
        for j, t in enumerate(("pedido", "condutor", "resposta")):
            no(f"{a}{j}", t, 20 + 186 * j, 60, None, a)
        g.fios += [Fio(de=f"t{k}", para=a), Fio(de=f"{a}0", para=f"{a}1"), Fio(de=f"{a}1", para=f"{a}2")]
    no("modelo", "llm", 0, 330, "LLM de teste", modelo="roteiro")
    lab.dep.gravar_grafo(pid, g)


if __name__ == "__main__":
    os.environ.setdefault("ARQUEIA_HOJE", "2026-12-22")
    llm.pedir_ollama = roteiro
    s = socket.create_server(("127.0.0.1", 0))
    app = criar(Pastas(Path(sys.argv[1])), chave="teste")
    montar(app.state.lab)
    print(f"http://127.0.0.1:{s.getsockname()[1]}/entrar?c=teste", flush=True)
    uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[s])
