"""A conversa com o agente."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab

rotas = APIRouter(prefix="/projetos/{pid}/agente/{cap}")


class Fala(BaseModel):
    texto: str = Field(max_length=20_000)


class Decisao(BaseModel):
    pedido: str
    sim: bool
    sempre: bool = False


@rotas.get("")
def ver(lab: Lab, pid: str, cap: str, desde: int = -1) -> dict[str, Any]:
    return lab.agente.ver(pid, cap, desde)


@rotas.get("/sugestoes")
def sugestoes(lab: Lab, pid: str, cap: str) -> dict[str, Any]:
    return lab.agente.sugestoes(pid, lab.grafo(pid), cap)


@rotas.post("/falar")
def falar(lab: Lab, pid: str, cap: str, f: Fala) -> dict[str, bool]:
    lab.agente.falar(pid, lab.grafo(pid), cap, f.texto)
    return {"ok": True}


@rotas.post("/decidir")
def decidir(lab: Lab, pid: str, cap: str, d: Decisao) -> dict[str, bool]:
    lab.agente.decidir(pid, cap, d.pedido, d.sim, d.sempre)
    return {"ok": True}


@rotas.post("/cancelar")
def cancelar(lab: Lab, pid: str, cap: str) -> dict[str, bool]:
    lab.agente.cancelar(pid, cap)
    return {"ok": True}


@rotas.delete("")
def limpar(lab: Lab, pid: str, cap: str) -> dict[str, bool]:
    lab.agente.limpar(pid, cap)
    return {"ok": True}
