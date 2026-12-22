"""Servidores de mentira para testar MCP, A2A e Ollama sem rede."""

import json
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SOMA = {"name": "somar", "description": "Soma dois números", "inputSchema": {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}, "required": ["a", "b"]}}


def mcp(q, nova=False):
    m, p = q["method"], q.get("params", {})
    if m == "initialize":
        if nova:
            return {"error": {"code": -32601, "message": "method not found"}}
        return {"result": {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}, "serverInfo": {"name": "t", "version": "1"}}}
    if nova and p.get("_meta", {}).get("io.modelcontextprotocol/protocolVersion") != "2026-07-28":
        return {"error": {"code": -32022, "message": "Unsupported protocol version"}}
    if m == "tools/list":
        return {"result": {"tools": [SOMA]}}
    a = p["arguments"]
    return {"result": {"content": [{"type": "text", "text": f"deu {a['a'] + a['b']}"}], "isError": False}}


@contextmanager
def http(tratar):
    """``tratar(metodo, caminho, corpo, cabecalhos)`` → (código, corpo, tipo)."""
    pedidos = []

    class H(BaseHTTPRequestHandler):
        def _faz(self):
            n = int(self.headers.get("content-length") or 0)
            corpo = json.loads(self.rfile.read(n)) if n else None
            pedidos.append((self.command, self.path, corpo, dict(self.headers)))
            cod, saida, tipo = tratar(self.command, self.path, corpo, self.headers)
            b = saida.encode() if isinstance(saida, str) else json.dumps(saida).encode()
            self.send_response(cod)
            self.send_header("content-type", tipo)
            self.send_header("content-length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        do_GET = do_POST = _faz

        def log_message(self, *_):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{s.server_port}", pedidos
    finally:
        s.shutdown()


if __name__ == "__main__":
    for linha in sys.stdin:
        q = json.loads(linha)
        if "id" in q:
            print("isto não é json", flush=True)
            print(json.dumps({"jsonrpc": "2.0", "id": q["id"], **mcp(q, "nova" in sys.argv)}), flush=True)
