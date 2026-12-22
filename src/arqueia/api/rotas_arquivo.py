"""Salvar e abrir arquivos .arqueia, e o tamanho da interface.

A página nunca manda um caminho: quem escolhe é a pessoa, na caixa do Windows que o próprio programa abre.
Sem janela, como nos testes de tela, a página baixa e envia o arquivo como em qualquer site.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab
from arqueia.armazenamento import arquivo as ar

rotas = APIRouter()


class Salvar(BaseModel):
    como: bool = False
    substituir: bool = False


class Zoom(BaseModel):
    fator: float = Field(ge=0.5, le=3)


@rotas.get("/projetos/{pid}/arquivo")
def estado(lab: Lab, pid: str) -> dict[str, Any]:
    return {"arquivo": ar.estado(lab.dep, pid), "avaliacoes": lab.avaliacoes.quantas(pid)}


@rotas.post("/projetos/{pid}/salvar")
def salvar(lab: Lab, pid: str, s: Salvar) -> dict[str, Any]:
    nome = lab.dep.ler(pid)["nome"]
    if lab.janela is None:
        return {"baixar": True, "avaliacoes": lab.avaliacoes.quantas(pid)}
    e = ar.elo(lab.dep, pid)
    destino = None
    if s.como or not e or not Path(e["caminho"]).parent.is_dir():
        destino = lab.janela.onde_salvar(Path(e["caminho"]).stem if e else nome, str(Path(e["caminho"]).parent) if e else "")
        if destino is None:
            return {"cancelado": True}
    try:
        return {"arquivo": ar.salvar(lab.dep, pid, destino, s.substituir), "avaliacoes": lab.avaliacoes.quantas(pid)}
    except ar.MudouFora as x:
        return {"mudou_fora": x.mensagem}


@rotas.post("/arquivos/abrir")
def abrir(lab: Lab) -> dict[str, Any]:
    if lab.janela is None:
        return {"enviar": True}
    f = lab.janela.qual_abrir()
    return {"id": ar.abrir(lab.dep, f)} if f else {"cancelado": True}


@rotas.post("/arquivos/pedido")
def pedido(lab: Lab) -> dict[str, Any]:
    """O arquivo que o Windows pediu para abrir, com dois cliques. Só o último interessa."""
    fs, lab.pedidos = lab.pedidos, []
    return {"id": ar.abrir(lab.dep, fs[-1]) if fs else None}


@rotas.post("/janela/zoom")
def zoom(lab: Lab, z: Zoom) -> dict[str, bool]:
    if lab.janela is not None:
        lab.janela.zoom(z.fator)
    return {"ok": lab.janela is not None}


@rotas.post("/janela/chamar")
def chamar(lab: Lab) -> dict[str, bool]:
    """Um treino acabou com a janela em segundo plano: o botão dela pisca na barra de tarefas."""
    if lab.janela is not None:
        lab.janela.chamar()
    return {"ok": lab.janela is not None}
