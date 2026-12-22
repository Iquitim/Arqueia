"""Projetos, dados, exemplos e execução do fluxo."""

from __future__ import annotations

import json
from collections.abc import Iterator
from importlib.metadata import version
from typing import Any, Literal

from fastapi import APIRouter, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from arqueia import __version__
from arqueia.agente.rede import ollama_modelos
from arqueia.api.comum import Lab, baixar
from arqueia.config import guardar_tema
from arqueia.dominio import entradas, receita
from arqueia.dominio.blocos import catalogo
from arqueia.dominio.grafo import Grafo
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.servico import conferencia, entrada

rotas = APIRouter()
MAX_ENVIO = 320 * 1024 * 1024


class Novo(BaseModel):
    nome: str = Field(default="", max_length=200)
    exemplo: str | None = None


class Nome(BaseModel):
    nome: str = Field(min_length=1, max_length=200)


class Abas(BaseModel):
    ids: list[str] = Field(max_length=200)


@rotas.get("/saude")
def saude(lab: Lab) -> dict[str, Any]:
    return {"versao": __version__, "portatil": lab.pastas.portatil, "pasta": str(lab.pastas.raiz)}


@rotas.get("/catalogo")
def _catalogo() -> dict[str, Any]:
    return {**catalogo(), "receita": receita.descrever(), "entradas": entradas.descrever(), "exemplos": galeria.lista(), "versao": __version__, "lebre": version("lebre")}


@rotas.put("/tema/{qual}")
def tema(lab: Lab, qual: Literal["claro", "escuro"]) -> dict[str, bool]:
    """A janela lê isto antes de a tela existir, para já abrir na cor certa."""
    guardar_tema(lab.pastas, qual)
    return {"ok": True}


@rotas.put("/abas")
def abas(lab: Lab, a: Abas) -> dict[str, bool]:
    lab.abas = a.ids
    return {"ok": True}


@rotas.get("/ollama")
def ollama() -> dict[str, Any]:
    ms = ollama_modelos()
    return {"no_ar": ms is not None, "modelos": ms or []}


@rotas.get("/projetos")
def listar(lab: Lab) -> list[dict[str, Any]]:
    return lab.dep.listar()


@rotas.post("/projetos")
def criar(lab: Lab, n: Novo) -> dict[str, str]:
    return {"id": galeria.abrir(lab, n.exemplo, n.nome) if n.exemplo else lab.dep.criar(n.nome)}


@rotas.post("/projetos/importar")
def importar(lab: Lab, arquivo: UploadFile) -> dict[str, str]:
    return {"id": lab.dep.importar(_ler(arquivo))}


def _ler(a: UploadFile) -> bytes:
    if a.size and a.size > MAX_ENVIO:
        raise ErroArqueia("O arquivo passa de 320 MB. Traga uma parte menor.")
    return a.file.read(MAX_ENVIO + 1)


@rotas.get("/projetos/{pid}")
def ler(lab: Lab, pid: str) -> dict[str, Any]:
    p = lab.dep.ler(pid)
    lab.aberto = pid
    g = lab.grafo(pid).model_dump(exclude_none=True)
    return {"id": pid, "nome": p["nome"], "usos": p["usos"], **g}


@rotas.put("/projetos/{pid}/grafo")
def gravar(lab: Lab, pid: str, g: Grafo) -> dict[str, Any]:
    lab.dep.gravar_grafo(pid, g)
    return lab.modelos.situacao(pid, g)


@rotas.patch("/projetos/{pid}")
def renomear(lab: Lab, pid: str, n: Nome) -> dict[str, bool]:
    lab.dep.mudar(pid, nome=n.nome.strip() or "Projeto sem nome")
    return {"ok": True}


@rotas.delete("/projetos/{pid}")
def excluir(lab: Lab, pid: str) -> dict[str, bool]:
    lab.excluir(pid)
    return {"ok": True}


@rotas.post("/projetos/{pid}/duplicar")
def duplicar(lab: Lab, pid: str) -> dict[str, str]:
    return {"id": lab.dep.duplicar(pid)}


@rotas.get("/projetos/{pid}/pacote")
def pacote(lab: Lab, pid: str) -> Response:
    return baixar(lab.dep.exportar(pid), f"{lab.dep.ler(pid)['nome']}.arqueia", "application/zip")


@rotas.post("/projetos/{pid}/dados")
def trazer(lab: Lab, pid: str, tipo: str, arquivos: list[UploadFile], lado: int = 12, cores: int = 16) -> dict[str, Any]:
    nome = entrada.receber(lab.dep, pid, tipo, [(a.filename or "arquivo", _ler(a)) for a in arquivos], {"lado": lado, "cores": cores})
    return {"arquivo": nome, "previa": entrada.previa(lab.dep, pid, tipo, nome)}


@rotas.post("/projetos/{pid}/dados/exemplo")
def dado_de_exemplo(lab: Lab, pid: str, qual: Literal["texto", "instrucao", "imagem", "som", "video"]) -> dict[str, Any]:
    """Dados prontos, para experimentar um SLM antes de ter os seus."""
    tipo, nome, rotulo = galeria.dado_pronto(lab, pid, qual)
    return {"arquivo": nome, "previa": entrada.previa(lab.dep, pid, tipo, nome), "nome": rotulo}


@rotas.get("/modelos-de-dados/{qual}")
def modelo_de_dados(qual: str) -> Response:
    """Um arquivo para preencher, no formato que a Arqueia espera."""
    nome, dado = conferencia.modelo(qual)
    return baixar(dado, nome, "application/octet-stream")


@rotas.get("/projetos/{pid}/dados/{nome}")
def previa(lab: Lab, pid: str, nome: str, tipo: str) -> dict[str, Any]:
    return entrada.previa(lab.dep, pid, tipo, nome)


@rotas.post("/projetos/{pid}/executar")
def executar(lab: Lab, pid: str) -> StreamingResponse:
    """Uma linha de JSON por acontecimento, para a tela acompanhar bloco a bloco."""
    g = lab.grafo(pid)

    def linhas() -> Iterator[str]:
        try:
            for e in lab.fluxo.executar(pid, g):
                yield json.dumps(e, ensure_ascii=False) + "\n"
        except ErroArqueia as e:
            yield json.dumps({"erro": e.mensagem}, ensure_ascii=False) + "\n"

    return StreamingResponse(linhas(), media_type="application/x-ndjson")


@rotas.get("/projetos/{pid}/saida/{no}")
def saida(lab: Lab, pid: str, no: str) -> Response:
    g = lab.grafo(pid)
    s = lab.fluxo.saida(pid, g, no)
    if s.tabela is None:
        raise ErroArqueia("Este bloco não entrega uma tabela.")
    return baixar(("\ufeff" + s.tabela.para_csv()).encode(), f"{g.no(no).rotulo}.csv", "text/csv")
