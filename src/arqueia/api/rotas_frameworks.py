"""Frameworks de agentes: o código de um desenho, o projeto para levar, o ambiente separado e a conversa dentro dele."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab, baixar
from arqueia.erros import ErroArqueia
from arqueia.frameworks.estudio import Estudio
from arqueia.frameworks.importar import abrir
from arqueia.frameworks.projeto import tradutor

rotas = APIRouter()


def _estudio(r: Request) -> Estudio:
    return r.app.state.frameworks


Fw = Annotated[Estudio, Depends(_estudio)]


class ServicoPago(BaseModel):
    url: str = Field(max_length=500)
    chave: str = Field(max_length=1000)
    modelo: str = Field(max_length=200)


class Conversa(BaseModel):
    texto: str = Field(min_length=1, max_length=20_000)
    usar: str = Field(default="", max_length=300)
    servico: ServicoPago | None = None


OK = {"ok": True}


# ------------------------------------------------------------ ambientes
@rotas.get("/frameworks")
def lista(e: Fw) -> list[dict[str, Any]]:
    return e.lista()


@rotas.get("/frameworks/llms")
def llms(e: Fw) -> list[dict[str, str]]:
    return e.llms()


@rotas.post("/frameworks/{fw}/ambiente")
def instalar(e: Fw, fw: str) -> dict[str, bool]:
    """Só aqui um framework é baixado, e só quando a pessoa pede."""
    e.ambientes.instalar(tradutor(fw))
    return OK


@rotas.delete("/frameworks/{fw}/ambiente")
def remover(e: Fw, fw: str) -> dict[str, bool]:
    e.remover(fw)
    return OK


# ------------------------------------------------------------ código
@rotas.get("/projetos/{pid}/codigo/{cap}/{fw}")
def codigo(e: Fw, pid: str, cap: str, fw: str, junto: bool = True) -> dict[str, Any]:
    try:
        return e.codigo(pid, cap, fw, junto)
    except ErroArqueia as x:  # um desenho pela metade é comum enquanto a pessoa mexe nele: a vista mostra o que falta
        return {"erro": x.mensagem}


@rotas.get("/projetos/{pid}/codigo/{cap}/{fw}/zip")
def pacote(e: Fw, pid: str, cap: str, fw: str, junto: bool = True) -> Response:
    nome, dado = e.zip(pid, cap, fw, junto)
    return baixar(dado, f"{nome}.zip", "application/zip")


# ------------------------------------------------------------ rodar
@rotas.post("/projetos/{pid}/codigo/{cap}/{fw}/rodar")
def rodar(e: Fw, pid: str, cap: str, fw: str, c: Conversa) -> dict[str, Any]:
    return e.rodar(pid, cap, fw, c.texto, c.usar, c.servico.model_dump() if c.servico else None)


@rotas.get("/projetos/{pid}/codigo/{cap}/{fw}/rodar")
def andamento(e: Fw, pid: str, cap: str, fw: str) -> dict[str, Any]:
    return e.ver(pid, cap, fw) or {"estado": ""}


@rotas.post("/projetos/{pid}/codigo/{cap}/{fw}/parar")
def parar(e: Fw, pid: str, cap: str, fw: str) -> dict[str, bool]:
    e.parar(pid, cap, fw)
    return OK


@rotas.get("/projetos/{pid}/agent-spec/{cap}")
def agent_spec(e: Fw, pid: str, cap: str) -> dict[str, Any]:
    return e.agent_spec(pid, cap)


# ------------------------------------------------------------ importar
class Criar(BaseModel):
    nome: str = Field(default="", max_length=120)


class Ligar(BaseModel):
    marca: str = Field(min_length=64, max_length=64)
    sim: bool


@rotas.post("/frameworks/importar")
def importar(e: Fw, arquivos: list[UploadFile], caminhos: Annotated[list[str], Form()], nome: Annotated[str, Form()] = "") -> dict[str, Any]:
    """Só lê e mostra a conferência. ``caminhos``: onde cada arquivo fica dentro da pasta escolhida."""
    if len(arquivos) == 1 and len(caminhos) == 1 and "/" not in caminhos[0]:
        dado = arquivos[0].file.read(abrir.MAX_ZIP + 1)
        return e.importacoes.ler(abrir.do_arquivo(caminhos[0], dado), nome or caminhos[0].rpartition(".")[0])
    if len(arquivos) != len(caminhos):
        raise ErroArqueia("A pasta não chegou inteira. Escolha de novo.")
    return e.importacoes.ler(abrir.dos_enviados((c, a.file) for c, a in zip(caminhos, arquivos, strict=True)), nome)


@rotas.post("/frameworks/importar/pasta")
def importar_pasta(e: Fw, lab: Lab) -> dict[str, Any]:
    """No programa instalado, a janela do Windows escolhe a pasta. No navegador, é ele quem escolhe e envia."""
    if lab.janela is None:
        return {"enviar": True}
    p = lab.janela.qual_pasta()
    return e.importacoes.ler(abrir.pasta(p), p.name) if p else {"cancelado": True}


@rotas.post("/frameworks/importar/{i}")
def criar(e: Fw, i: str, c: Criar) -> dict[str, str]:
    return {"id": e.importacoes.criar(i, c.nome)}


@rotas.delete("/frameworks/importar/{i}")
def esquecer(e: Fw, i: str) -> dict[str, bool]:
    e.importacoes.esquecer(i)
    return OK


@rotas.get("/projetos/{pid}/trazido/{no}")
def trazido(e: Fw, pid: str, no: str) -> dict[str, Any]:
    return e.trazido(pid, no)


@rotas.post("/projetos/{pid}/trazido/{no}")
def ligar(e: Fw, pid: str, no: str, q: Ligar) -> dict[str, Any]:
    return e.ligar(pid, no, q.marca, q.sim)
