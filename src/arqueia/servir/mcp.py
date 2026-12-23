"""O serviço como servidor MCP (Streamable HTTP, sem sessão): cada modelo ou agente escolhido vira uma ferramenta."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from arqueia import __version__
from arqueia.erros import ErroArqueia
from arqueia.servir.api import achar, anotar, quem

if TYPE_CHECKING:
    from arqueia.servir.porta import Servico

VERSOES = ("2025-11-25", "2025-06-18", "2025-03-26")
NAO_LI, INVALIDO, SEM_METODO, PARAMETROS = -32700, -32600, -32601, -32602


class Recusa(Exception):
    def __init__(self, codigo: int, texto: str) -> None:
        super().__init__(texto)
        self.codigo = codigo


def _ferramentas(s: Servico) -> list[dict[str, Any]]:
    # Nada aqui muda o projeto. Quem conversa pode usar ferramentas de fora, e a pessoa autoriza cada uma na Arqueia.
    return [{"name": o.nome, "title": o.titulo, "description": o.como, "inputSchema": o.esquema, "annotations": {"readOnlyHint": o.tipo not in ("agente", "equipe"), "destructiveHint": False}} for o in s.oferece() if not o.impede]


def _chamar(s: Servico, q: Request, ps: dict[str, Any]) -> dict[str, Any]:
    nome, args = str(ps.get("name", "")), ps.get("arguments") or {}
    anotar(q, nome)
    if not isinstance(args, dict):
        raise Recusa(PARAMETROS, "arguments precisa ser um objeto.")
    try:
        o = achar(s, nome)
    except ErroArqueia as e:
        raise Recusa(PARAMETROS, e.mensagem) from e
    try:
        r = s.ofertas.usar(o, args, quem(q), s.visitas)
    except ErroArqueia as e:  # o modelo que chamou lê o motivo e pode corrigir
        anotar(q, porque=e.mensagem)
        return {"content": [{"type": "text", "text": e.mensagem}], "isError": True}
    so = next(iter(r.values())) if len(r) == 1 and isinstance(next(iter(r.values())), str) else None
    return {"content": [{"type": "text", "text": so if so is not None else json.dumps(r, ensure_ascii=False)}], "structuredContent": r, "isError": False}


def _atender(s: Servico, q: Request, metodo: str, ps: dict[str, Any]) -> dict[str, Any]:
    if metodo == "initialize":
        anotar(q, "apresentação")
        pede = ps.get("protocolVersion")
        return {"protocolVersion": pede if pede in VERSOES else VERSOES[0], "capabilities": {"tools": {}}, "serverInfo": {"name": "Arqueia", "version": __version__}, "instructions": "Modelos e agentes que uma pessoa criou na Arqueia, neste computador."}
    if metodo == "ping":
        return {}
    if metodo == "tools/list":
        anotar(q, "lista de ferramentas")
        return {"tools": _ferramentas(s)}
    if metodo == "tools/call":
        return _chamar(s, q, ps)
    raise Recusa(SEM_METODO, "Este servidor só oferece ferramentas.")


def rotas(s: Servico) -> APIRouter:
    r = APIRouter()

    def erro(i: Any, codigo: int, texto: str, http: int = 200) -> JSONResponse:
        return JSONResponse({"jsonrpc": "2.0", "id": i, "error": {"code": codigo, "message": texto}}, http)

    def responder(q: Request, d: Any) -> Response:
        if not isinstance(d, dict) or d.get("jsonrpc") != "2.0":
            return erro(None, INVALIDO, "O pedido não é JSON-RPC 2.0.", 400)
        if "id" not in d or "method" not in d:  # aviso ou resposta: só confirma
            return Response(status_code=202)
        ps = d.get("params") or {}
        try:
            return JSONResponse({"jsonrpc": "2.0", "id": d["id"], "result": _atender(s, q, str(d["method"]), ps if isinstance(ps, dict) else {})})
        except Recusa as e:
            anotar(q, porque=str(e))
            return erro(d["id"], e.codigo, str(e))

    @r.post("/mcp")
    async def mcp(q: Request) -> Response:
        from starlette.concurrency import run_in_threadpool

        try:
            d = json.loads(await q.body())
        except ValueError:
            return erro(None, NAO_LI, "O corpo não é JSON.", 400)
        return await run_in_threadpool(responder, q, d)

    @r.get("/mcp")
    @r.delete("/mcp")
    def sem_sessao() -> Response:
        """Não há sessão para abrir nem fechar."""
        return Response(status_code=405, headers={"allow": "POST"})

    return r
