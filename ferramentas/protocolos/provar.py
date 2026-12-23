"""Conversa com servidores MCP e A2A feitos com as bibliotecas oficiais, pelo mesmo código que a Arqueia usa.

    uv venv --python 3.12 build/protocolos
    uv pip install --python build/protocolos/Scripts/python.exe mcp "a2a-sdk[http-server]" uvicorn
    uv run python ferramentas/protocolos/provar.py build/protocolos/Scripts/python.exe
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

from arqueia.agente import rede
from arqueia.erros import ErroArqueia

AQUI = Path(__file__).parent


def porta() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def erro(f) -> str:
    try:
        return f"NÃO FALHOU: {f()}"
    except ErroArqueia as e:
        return e.mensagem


def mcp(m: rede.Mcp) -> list[tuple[str, bool]]:
    m.abrir()
    ts = {t["nome"]: t for t in m.ferramentas()}
    r = [("geração nova" if m.nova else f"versão {m.versao}", True), ("lista as ferramentas", set(ts) == {"estoque", "falha"} and "produto" in ts["estoque"]["esquema"]["properties"])]
    s = m.chamar("estoque", {"produto": "maçã"})
    r += [(f"chama e lê: {s}", s == "Há 4 unidades de maçã, com acentuação: ção."), ("o erro da ferramenta chega como erro", "respondeu com erro" in erro(lambda: m.chamar("falha", {"motivo": "sem luz"})))]
    m.fechar()
    return r


def a2a(url: str, v1: bool) -> list[tuple[str, bool]]:
    a = rede.A2a(url)
    c = a.cartao()
    r = [(f"cartão: {c['nome']}, versão {'1.0' if a.v1 else '0.3'}", c["nome"] == "Transportadora" and a.v1 == v1), ("resposta imediata", a.perguntar("rápido, oi") == "Já respondi: rápido, oi")]
    s = a.perguntar("quanto custa o frete?")
    r += [(f"tarefa demorada: {s}", s.startswith("O frete custa 32 reais")), ("a falha chega como falha", "não concluiu" in erro(lambda: a.perguntar("falhe")))]
    a.fechar()
    return r


def main(py: str) -> int:
    ruins, abertos = 0, []
    pm, pa, pb = porta(), porta(), porta()
    try:
        for arq, *args in (("servidor_mcp.py", str(pm)), ("servidor_a2a.py", str(pa), "1"), ("servidor_a2a.py", str(pb), "0.3")):
            abertos.append(subprocess.Popen([py, str(AQUI / arq), *args]))  # noqa: S603 (servidores desta pasta)
        for p in (pm, pa, pb):
            fim = time.monotonic() + 30
            while socket.socket().connect_ex(("127.0.0.1", p)) and time.monotonic() < fim:
                time.sleep(0.2)
        casos = {
            "MCP, por programa": lambda: mcp(rede.McpPrograma(f'"{py}" "{AQUI / "servidor_mcp.py"}"')), "MCP, por endereço": lambda: mcp(rede.McpEndereco(f"http://127.0.0.1:{pm}/mcp")),
            "A2A 1.0": lambda: a2a(f"http://127.0.0.1:{pa}", True), "A2A 0.3": lambda: a2a(f"http://127.0.0.1:{pb}", False),
        }
        for nome, f in casos.items():
            try:
                rs = f()
            except Exception as e:
                rs = [(f"{type(e).__name__}: {e} {getattr(e, 'detalhe', '')}", False)]
            for diz, ok in rs:
                ruins += not ok
                print("ok   " if ok else "FALHA", nome, "|", diz)
    finally:
        for p in abertos:
            p.kill()
    return ruins


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(str(Path(sys.argv[1]).resolve())))
