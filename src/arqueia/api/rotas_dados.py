"""A janela de dados: ler por partes e salvar o que mudou."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.servico import dados, entrada

rotas = APIRouter(prefix="/projetos/{pid}/dados/{nome}")
Tipo = Literal["tabela", "serie", "textos", "midia", "decisoes"]


class Mudanca(BaseModel):
    """O que cada tipo de dado aceita está em ``servico.dados``. Aqui se confere só a forma e o tamanho."""

    colunas: list[dict[str, str | None]] = Field(default_factory=list, max_length=300)
    celulas: list[tuple[int, int, str | float | None]] = Field(default_factory=list, max_length=500_000)
    apagar: list[int] = Field(default_factory=list, max_length=1_000_000)
    novas: int = Field(default=0, ge=0, le=100_000)
    partes: dict[int, str] = Field(default_factory=dict)
    rotulos: dict[int, str] = Field(default_factory=dict)
    pintar: dict[int, list[int]] = Field(default_factory=dict)


class Celulas(BaseModel):
    textos: bool = False  # células de texto com instrução são mais longas
    valores: list[tuple[str, Literal["numero", "tipo", "data"]]] = Field(max_length=200_000)


def _tabela(lab: Any, pid: str, nome: str) -> Tabela:
    return lab.modelos.tabelas.pegar((pid, nome), lambda: Tabela.ler(lab.dep.dado(pid, nome)))


@rotas.get("/linhas")
def linhas(lab: Lab, pid: str, nome: str, ini: int = 0, n: int = 200, ordem: str = "", desce: bool = False, busca: str = "") -> dict[str, Any]:
    return dados.linhas(_tabela(lab, pid, nome), ini, max(1, n), ordem, desce, busca)


@rotas.get("/texto")
def texto(lab: Lab, pid: str, nome: str, parte: int = 0, busca: str = "") -> dict[str, Any]:
    return dados.ver_texto(lab.dep, pid, nome, parte, busca)


@rotas.get("/midia")
def midia(lab: Lab, pid: str, nome: str, ini: int = 0, n: int = 48, rotulo: str = "") -> dict[str, Any]:
    return dados.ver_midia(lab.dep, pid, nome, ini, max(1, n), rotulo)


@rotas.post("/conferir")
def conferir(c: Celulas) -> list[list[Any]]:
    """Antes de aceitar: como cada célula ficará, ou o motivo da recusa. Uma só regra vale aqui e ao salvar."""
    out: list[list[Any]] = []
    for texto, tipo in c.valores:
        try:
            out.append([dados.valor(dados.ler_celula(texto, tipo, dados.limite_de("textos" if c.textos else ""))), None])
        except ErroArqueia as e:
            out.append([None, e.mensagem])
    return out


@rotas.post("/salvar")
def salvar(lab: Lab, pid: str, nome: str, tipo: Tipo, m: Mudanca, so_conferir: bool = False) -> dict[str, Any]:
    if so_conferir:
        if tipo in ("tabela", "serie", "decisoes") or nome.endswith(".npz") and tipo == "textos":
            dados.mudar_tabela(_tabela(lab, pid, nome), m.model_dump(), dados.limite_de(tipo))
        return {"ok": True}
    novo = dados.salvar(lab.dep, pid, tipo, nome, m.model_dump())
    return {"arquivo": novo, "previa": entrada.previa(lab.dep, pid, tipo, novo)}
