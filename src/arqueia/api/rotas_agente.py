"""A conversa com o agente."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from arqueia.agente import exemplos
from arqueia.api.comum import Lab, baixar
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
def escolher(lab: Lab, pid: str, cap: str, e: Escolha) -> dict[str, Any]:
    return {"avaliou": lab.agente.escolher(pid, lab.grafo(pid), cap, e.i, e.usar)}


class Avaliacao(BaseModel):
    """``gostou`` vazio desfaz. Tudo além dele é opcional."""

    gostou: bool | None = None
    motivo: Literal["", "bloco", "valor", "resposta"] | None = None
    certo_bloco: str | None = Field(default=None, max_length=200)
    certo_valor: str | None = Field(default=None, max_length=500)
    certa_resposta: str | None = Field(default=None, max_length=4000)


class Quais(BaseModel):
    ids: list[str] | None = Field(default=None, max_length=5000)


class Volta(BaseModel):
    itens: list[dict[str, Any]] = Field(max_length=5000)


@rotas.post("/avaliar/{i}")
def avaliar(lab: Lab, pid: str, cap: str, i: int, a: Avaliacao) -> dict[str, Any]:
    x = None if a.gostou is None else a.model_dump(exclude_none=True)
    return {"avaliou": lab.agente.avaliar(pid, lab.grafo(pid), cap, i, x)}


@rotas.get("/avaliacoes")
def avaliacoes(lab: Lab, pid: str, cap: str) -> dict[str, Any]:
    return lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)


@rotas.patch("/avaliacoes/{i}")
def mudar_avaliacao(lab: Lab, pid: str, cap: str, i: str, a: Avaliacao) -> dict[str, Any]:
    out = lab.avaliacoes.mudar(pid, cap, i, a.model_dump(exclude_none=True))
    lab.agente.acertar(pid, cap)
    return out


@rotas.post("/avaliacoes/excluir")
def excluir_avaliacoes(lab: Lab, pid: str, cap: str, q: Quais) -> dict[str, Any]:
    fora = lab.avaliacoes.tirar(pid, cap, q.ids or [])
    lab.agente.acertar(pid, cap)
    return {"itens": fora}


@rotas.post("/avaliacoes/devolver")
def devolver_avaliacoes(lab: Lab, pid: str, cap: str, v: Volta) -> dict[str, bool]:
    lab.avaliacoes.devolver(pid, cap, v.itens)
    return {"ok": True}


@rotas.post("/avaliacoes/levar")
def levar_avaliacoes(lab: Lab, pid: str, cap: str, q: Quais) -> dict[str, Any]:
    return lab.agente.levar(pid, lab.grafo(pid), cap, q.ids)


@rotas.get("/avaliacoes/csv")
def baixar_avaliacoes(lab: Lab, pid: str, cap: str) -> Response:
    return baixar(("\ufeff" + lab.avaliacoes.csv(pid, cap)).encode(), "avaliações.csv", "text/csv")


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
