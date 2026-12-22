"""A conversa com o agente."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from arqueia.agente import exemplos
from arqueia.api.comum import Lab
from arqueia.dominio.tabela import Tabela
from arqueia.servico import entrada

rotas = APIRouter(prefix="/projetos/{pid}/agente/{cap}")


class Fala(BaseModel):
    texto: str = Field(max_length=20_000)


class Decisao(BaseModel):
    pedido: str
    sim: bool
    sempre: bool = False


class Escolha(BaseModel):
    i: int
    usar: str = Field(max_length=200)


class Exemplos(BaseModel):
    arquivo: str | None = None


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


@rotas.post("/escolher")
def escolher(lab: Lab, pid: str, cap: str, e: Escolha) -> dict[str, bool]:
    lab.agente.escolher(pid, lab.grafo(pid), cap, e.i, e.usar)
    return {"ok": True}


@rotas.post("/exemplos")
def criar_exemplos(lab: Lab, pid: str, cap: str, e: Exemplos) -> dict[str, Any]:
    """Cria os exemplos de decisão a partir do que está ligado, ou completa os que já existem."""
    velhas = Tabela.ler(lab.dep.dado(pid, e.arquivo)) if e.arquivo else None
    t, avisos = exemplos.para_agente(pid, lab.grafo(pid), cap, lab.fluxo, velhas)
    nome = entrada.guardar_tabela(lab.dep, pid, t)
    return {"arquivo": nome, "previa": entrada.previa(lab.dep, pid, "decisoes", nome), "avisos": avisos}


@rotas.post("/cancelar")
def cancelar(lab: Lab, pid: str, cap: str) -> dict[str, bool]:
    lab.agente.cancelar(pid, cap)
    return {"ok": True}


@rotas.delete("")
def limpar(lab: Lab, pid: str, cap: str) -> dict[str, bool]:
    lab.agente.limpar(pid, cap)
    return {"ok": True}
