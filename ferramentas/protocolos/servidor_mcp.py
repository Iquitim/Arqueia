"""Um servidor MCP feito com a biblioteca oficial. Uso: servidor_mcp.py [porta]. Sem porta, conversa pela entrada e saída do programa."""

import sys

from mcp.server import MCPServer

s = MCPServer("Estoque")


@s.tool()
def estoque(produto: str) -> str:
    """Diz quantas unidades de um produto há no estoque."""
    return f"Há {len(produto)} unidades de {produto}, com acentuação: ção."


@s.tool()
def falha(motivo: str) -> str:
    """Sempre falha."""
    raise ValueError(motivo)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        s.run("streamable-http", host="127.0.0.1", port=int(sys.argv[1]))
    else:
        s.run()
