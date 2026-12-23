"""A API HTTP: um endereço por modelo ou agente, com descrição OpenAPI, e o formato da OpenAI para quem escreve textos."""

from __future__ import annotations

import time
import uuid
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse, StreamingResponse

from arqueia import __version__
from arqueia.agente import formato_openai as fo
from arqueia.erros import ErroArqueia, NaoAchado
from arqueia.servir.ofertas import CONVERSAM, ESCREVEM, Oferta, Ofertas

if TYPE_CHECKING:
    from arqueia.servir.porta import Servico



def achar(s: Servico, nome: str, tipos: tuple[str, ...] | None = None) -> Oferta:
    for o in s.oferece():
        if o.nome == nome and (tipos is None or o.tipo in tipos):
            return o
    raise NaoAchado(f"O serviço não oferece “{nome[:80]}”. Veja o que está escolhido em Usar fora, na Arqueia.")


def anotar(r: Request, o_que: str = "", porque: str = "") -> None:
    """Diz ao guarda da porta o que pôr no registro."""
    a = r.scope.setdefault("arqueia", {})
    a.update({k: v for k, v in (("o_que", o_que), ("porque", porque)) if v})


def quem(r: Request) -> str:
    return r.headers.get("user-agent", "")[:60]


# ------------------------------------------------------------ OpenAPI
def openapi(s: Servico, base: str) -> dict[str, Any]:
    erro = {"description": "O pedido não pôde ser atendido.", "content": {"application/json": {"schema": {"type": "object", "properties": {"mensagem": {"type": "string"}}}}}}
    caminhos: dict[str, Any] = {"/modelos": {"get": {"operationId": "listar", "summary": "O que este serviço oferece", "responses": {"200": {"description": "A lista."}}}}}
    for o in s.oferece():
        corpo: dict[str, Any] = o.esquema
        if o.tipo == "tabela":
            corpo = {"oneOf": [o.esquema, {"type": "array", "items": o.esquema, "description": "Vários casos de uma vez."}]}
        caminhos[f"/modelos/{o.nome}"] = {"post": {"operationId": o.nome.replace("-", "_"), "summary": o.titulo, "description": o.como, "requestBody": {"required": True, "content": {"application/json": {"schema": corpo}}}, "responses": {"200": {"description": "A resposta."}, "4XX": erro}}}
    if any(o.tipo in ESCREVEM for o in s.oferece()):
        caminhos["/v1/chat/completions"] = {"post": {"operationId": "chat", "summary": "Conversa no formato da OpenAI", "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object", "required": ["model", "messages"], "properties": {"model": {"type": "string", "enum": [o.nome for o in s.oferece() if o.tipo in ESCREVEM]}, "messages": {"type": "array", "items": {"type": "object"}}, "stream": {"type": "boolean"}}}}}}, "responses": {"200": {"description": "A resposta."}, "4XX": erro}}}
    return {"openapi": "3.1.0", "info": {"title": "Arqueia", "version": __version__, "description": "Modelos e agentes criados na Arqueia, atendendo só neste computador."}, "servers": [{"url": base}], "security": [{"chave": []}], "components": {"securitySchemes": {"chave": {"type": "http", "scheme": "bearer"}}}, "paths": caminhos}


# ------------------------------------------------------------ formato da OpenAI
def completar(s: Servico, o: Oferta, corpo: dict[str, Any], de: str) -> tuple[dict[str, Any], list[int], str]:
    """(mensagem, tokens lidos e escritos, por que parou)."""
    falas, of = fo.falas(corpo.get("messages")), s.ofertas
    if o.tipo == "llm":
        r = of.falar_llm(o, falas, corpo.get("tools") or None)
        chamou = r.crua.get("tool_calls") or []
        m = {"role": "assistant", "content": r.texto or (None if chamou else ""), **({"tool_calls": chamou} if chamou else {})}
        return m, r.conta or [0, 0], "tool_calls" if chamou else "stop"
    dela = next((i for i in range(len(falas) - 1, -1, -1) if falas[i]["role"] == "user"), None)
    if dela is None or not falas[dela]["content"].strip():
        raise ErroArqueia("Falta uma mensagem com role user.")
    texto = falas[dela]["content"]
    if o.tipo in CONVERSAM:
        c = s.visitas.nova(o, de)
        for f in falas[:dela]:  # o que veio antes, para ele não perder o fio
            if f["role"] in ("user", "assistant") and f["content"]:
                c.dizer(quem="eu" if f["role"] == "user" else "ele", texto=f["content"])
        return {"role": "assistant", "content": of.perguntar(o, texto, c)}, [0, 0], "stop"
    sistema = " ".join(f["content"] for f in falas if f["role"] == "system")
    maximo = min(400, int(corpo.get("max_completion_tokens") or corpo.get("max_tokens") or 60))
    t = corpo.get("temperature")
    saiu, conta = Ofertas.escrever(s.lab.modelos.no_fluxo(o.pid, o.no), texto, sistema or of.prompt(o), max(1, maximo), 0.7 if t is None else min(3.0, max(0.0, float(t))), corpo.get("seed") if isinstance(corpo.get("seed"), int) else None)
    return {"role": "assistant", "content": saiu}, list(conta), "length" if conta[1] >= maximo else "stop"


def _erro_openai(e: ErroArqueia) -> JSONResponse:
    return JSONResponse({"error": {"message": e.mensagem, "type": "invalid_request_error", "code": None, "param": None}}, e.codigo if e.codigo in (400, 404) else 400)


def rotas(s: Servico) -> APIRouter:
    r = APIRouter()

    @r.get("/openapi.json")
    def descricao(q: Request) -> dict[str, Any]:
        anotar(q, "descrição OpenAPI")
        return openapi(s, str(q.base_url).rstrip("/"))

    @r.get("/modelos")
    def listar(q: Request) -> dict[str, Any]:
        anotar(q, "lista de modelos")
        return {"modelos": [{"nome": o.nome, "titulo": o.titulo, "tipo": o.tipo, "como": o.como, "entrada": o.esquema} for o in s.oferece()]}

    @r.post("/modelos/{nome}")
    def usar(q: Request, nome: str, corpo: Any = Body(...)) -> Any:  # noqa: B008 (é assim que o FastAPI declara o corpo)
        anotar(q, nome)
        o = achar(s, nome)
        if o.tipo == "tabela" and isinstance(corpo, list):
            if not all(isinstance(c, dict) for c in corpo):
                raise ErroArqueia("Cada caso precisa ser um objeto com as colunas do modelo.")
            for c in corpo[:1]:
                s.ofertas.usar(o, c, quem(q), s.visitas)  # confere os nomes das colunas uma vez
            return s.ofertas.casos(s.lab.modelos.no_fluxo(o.pid, o.no), corpo)
        if not isinstance(corpo, dict):
            raise ErroArqueia("O corpo do pedido precisa ser um objeto JSON.")
        return s.ofertas.usar(o, corpo, quem(q), s.visitas)

    @r.get("/v1/models")
    def modelos(q: Request) -> dict[str, Any]:
        anotar(q, "lista de modelos")
        return {"object": "list", "data": [{"id": o.nome, "object": "model", "created": 0, "owned_by": "arqueia"} for o in s.oferece() if o.tipo in ESCREVEM]}

    @r.post("/v1/chat/completions")
    def chat(q: Request, corpo: dict[str, Any] = Body(...)) -> Any:  # noqa: B008
        nome = str(corpo.get("model", ""))
        anotar(q, nome)
        try:
            m, conta, fim = completar(s, achar(s, nome, ESCREVEM), corpo, quem(q))
        except ErroArqueia as e:
            anotar(q, porque=e.mensagem)
            return _erro_openai(e)
        uso = {"prompt_tokens": conta[0], "completion_tokens": conta[1], "total_tokens": sum(conta)}
        base = {"id": f"chatcmpl-{uuid.uuid4().hex}", "created": int(time.time()), "model": nome}
        if corpo.get("stream"):
            com_uso = uso if (corpo.get("stream_options") or {}).get("include_usage") else None
            return StreamingResponse(fo.aos_poucos({**base, "object": "chat.completion.chunk"}, m, fim, com_uso), media_type="text/event-stream")
        return {**base, "object": "chat.completion", "choices": [{"index": 0, "message": m, "finish_reason": fim}], "usage": uso}

    return r
