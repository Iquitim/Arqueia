"""Agentes e equipes atendendo por A2A (RF-951), nas versões 1.0 e 0.3 do padrão. Cada um tem o seu cartão e o seu endereço."""

from __future__ import annotations

import threading
import uuid
from collections import OrderedDict
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Body, Request
from fastapi.responses import JSONResponse, Response

from arqueia import __version__
from arqueia.erros import ErroArqueia
from arqueia.servir.api import achar, anotar, quem
from arqueia.servir.ofertas import CONVERSAM, Oferta

if TYPE_CHECKING:
    from arqueia.servir.porta import Servico

ESPERA, MAX_TAREFAS = 240.0, 200
SEM_METODO, PARAMETROS, SEM_TAREFA, NAO_CANCELA = -32601, -32602, -32001, -32002
ENVIAR, VER, CANCELAR = ("SendMessage", "message/send"), ("GetTask", "tasks/get"), ("CancelTask", "tasks/cancel")


class Recusa(Exception):
    def __init__(self, codigo: int, texto: str) -> None:
        super().__init__(texto)
        self.codigo = codigo


class Tarefa:
    def __init__(self, contexto: str) -> None:
        self.id, self.contexto = str(uuid.uuid4()), contexto
        self.estado, self.texto, self.quando = "working", "", datetime.now(UTC)
        self.fim, self.conversa = threading.Event(), None  # type: ignore[var-annotated]

    def acabar(self, estado: str, texto: str) -> None:
        if not self.fim.is_set():
            self.estado, self.texto, self.quando = estado, texto, datetime.now(UTC)
            self.fim.set()

    def ver(self, v1: bool) -> dict[str, Any]:
        def parte(t: str) -> dict[str, Any]:
            return {"text": t} if v1 else {"kind": "text", "text": t}

        st: dict[str, Any] = {"state": f"TASK_STATE_{self.estado.upper()}" if v1 else self.estado, "timestamp": self.quando.isoformat(timespec="milliseconds").replace("+00:00", "Z")}
        if self.estado == "failed":
            st["message"] = {"messageId": f"{self.id}-fim", "role": "ROLE_AGENT" if v1 else "agent", "parts": [parte(self.texto)], **({} if v1 else {"kind": "message"})}
        t: dict[str, Any] = {"id": self.id, "contextId": self.contexto, "status": st}
        if self.estado == "completed":
            t["artifacts"] = [{"artifactId": f"{self.id}-resposta", "name": "resposta", "parts": [parte(self.texto)]}]
        return t if v1 else {**t, "kind": "task"}


def cartao(o: Oferta, base: str) -> dict[str, Any]:
    url = f"{base}/a2a/{o.nome}"
    return {
        "name": o.titulo, "description": o.como, "version": __version__, "provider": {"organization": "Arqueia, neste computador", "url": base},
        # A 1.0 lê a lista de formas de conversa. A 0.3 lê o endereço solto.
        "supportedInterfaces": [{"url": url, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}, {"url": url, "protocolBinding": "JSONRPC", "protocolVersion": "0.3"}],
        "url": url, "preferredTransport": "JSONRPC", "protocolVersion": "0.3.0",
        "capabilities": {"streaming": False, "pushNotifications": False}, "defaultInputModes": ["text/plain"], "defaultOutputModes": ["text/plain"],
        "skills": [{"id": o.nome, "name": o.titulo, "description": o.como, "tags": [o.tipo]}],
        "securitySchemes": {"chave": {"httpAuthSecurityScheme": {"scheme": "bearer"}}}, "securityRequirements": [{"schemes": {"chave": {"list": []}}}],
    }  # fmt: skip


class Mesa:
    """As tarefas em andamento e as últimas terminadas."""

    def __init__(self, s: Servico) -> None:
        self.s = s
        self.tarefas: OrderedDict[str, tuple[str, Tarefa]] = OrderedDict()

    def _achar(self, o: Oferta, ps: dict[str, Any]) -> Tarefa:
        dono, t = self.tarefas.get(str(ps.get("id", "")), ("", None))
        if t is None or dono != f"{o.pid}/{o.no}":
            raise Recusa(SEM_TAREFA, "Esta tarefa não existe mais.")
        return t

    def enviar(self, o: Oferta, ps: dict[str, Any], de: str, v1: bool) -> dict[str, Any]:
        m = ps.get("message")
        partes = m.get("parts") if isinstance(m, dict) else None
        texto = "\n".join(str(p["text"]) for p in partes or [] if isinstance(p, dict) and "text" in p)
        if not texto.strip():
            raise Recusa(PARAMETROS, "A mensagem precisa ter ao menos uma parte de texto.")
        t = Tarefa(str(m.get("contextId") or uuid.uuid4()))  # type: ignore[union-attr]
        self.tarefas[t.id] = (f"{o.pid}/{o.no}", t)
        while len(self.tarefas) > MAX_TAREFAS:
            self.tarefas.popitem(last=False)
        t.conversa = self.s.visitas.nova(o, de, t.contexto)
        threading.Thread(target=self._fazer, args=(o, t, texto), daemon=True, name="a2a").start()
        c = ps.get("configuration") or {}
        if not (c.get("returnImmediately") or c.get("blocking") is False):
            t.fim.wait(ESPERA)
        return {"task": t.ver(True)} if v1 else t.ver(False)

    def _fazer(self, o: Oferta, t: Tarefa, texto: str) -> None:
        try:
            t.acabar("completed", self.s.ofertas.perguntar(o, texto, t.conversa))
        except ErroArqueia as e:
            t.acabar("failed", e.mensagem)
        except Exception as e:
            t.acabar("failed", f"Algo deu errado: {type(e).__name__}.")

    def cancelar(self, o: Oferta, ps: dict[str, Any]) -> Tarefa:
        t = self._achar(o, ps)
        if t.fim.is_set():
            raise Recusa(NAO_CANCELA, "Esta tarefa já terminou.")
        t.conversa.cancelada = True
        t.conversa.resposta.set()
        t.acabar("canceled", "")
        return t

    def atender(self, o: Oferta, metodo: str, ps: dict[str, Any], de: str) -> dict[str, Any]:
        if metodo in ENVIAR:
            return self.enviar(o, ps, de, metodo == ENVIAR[0])
        if metodo in VER:
            return self._achar(o, ps).ver(metodo == VER[0])
        if metodo in CANCELAR:
            return self.cancelar(o, ps).ver(metodo == CANCELAR[0])
        raise Recusa(SEM_METODO, "Este agente responde mensagens e tarefas, sem transmissão ao vivo.")


def rotas(s: Servico) -> APIRouter:
    r, mesa = APIRouter(prefix="/a2a/{nome}"), Mesa(s)

    @r.get("/.well-known/agent-card.json")
    def ver(q: Request, nome: str) -> dict[str, Any]:
        anotar(q, f"cartão de {nome}")
        return cartao(achar(s, nome, CONVERSAM), str(q.base_url).rstrip("/"))

    @r.post("")
    def rpc(q: Request, nome: str, d: dict[str, Any] = Body(...)) -> Response:  # noqa: B008
        anotar(q, nome)
        o, ps = achar(s, nome, CONVERSAM), d.get("params") or {}
        try:
            return JSONResponse({"jsonrpc": "2.0", "id": d.get("id"), "result": mesa.atender(o, str(d.get("method")), ps if isinstance(ps, dict) else {}, quem(q))})
        except Recusa as e:
            anotar(q, porque=str(e))
            return JSONResponse({"jsonrpc": "2.0", "id": d.get("id"), "error": {"code": e.codigo, "message": str(e)}})

    return r
