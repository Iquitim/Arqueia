"""Usar fora: os pacotes de cada destino e o serviço local."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab, baixar
from arqueia.erros import ErroArqueia
from arqueia.servico import levar
from arqueia.servico.levar_ajuste import LevarAjuste
from arqueia.servir.porta import Servico

rotas = APIRouter()


def _servico(r: Request) -> Servico:
    return r.app.state.servico


def _ajuste(r: Request) -> LevarAjuste:
    return r.app.state.levar_ajuste


Serv = Annotated[Servico, Depends(_servico)]
LevaA = Annotated[LevarAjuste, Depends(_ajuste)]


# ------------------------------------------------------------ pacotes
@rotas.get("/projetos/{pid}/modelos/{cap}/versoes/{n}/destinos")
def destinos(lab: Lab, pid: str, cap: str, n: int) -> dict[str, Any]:
    return {**levar.destinos(lab.modelos.ficha(pid, cap, n)), "uso": lab.dep.ler(pid)["usos"].get(cap)}


@rotas.get("/projetos/{pid}/modelos/{cap}/versoes/{n}/levar/{formato}")
def pacote(lab: Lab, pid: str, cap: str, n: int, formato: str) -> Response:
    f = lab.modelos.ficha(pid, cap, n)
    no = next((q for q in lab.grafo(pid).nos if q.id == cap), None)
    dado = levar.montar(f, lab.dep.pesos(pid, cap, n), str(no.params.get("prompt", "")) if no else "", formato, lab.pastas.registros)
    return baixar(dado, f"{f['nome']} v{n} {formato}.zip", "application/zip")


# ------------------------------------------------------------ fine-tuning
@rotas.get("/abertos/ajustes/{i}/adaptador")
def adaptador(leva: LevaA, i: str) -> Response:
    nome, dado = leva.adaptador(i)
    return baixar(dado, f"{nome} adaptador.zip", "application/zip")


@rotas.post("/abertos/ajustes/{i}/unir")
def unir(lab: Lab, leva: LevaA, i: str) -> dict[str, Any]:
    onde = lab.janela.qual_pasta() if lab.janela else lab.pastas.raiz / "exportados"
    if onde is None:
        return {"cancelou": True}
    leva.unir(i, Path(onde))
    return {"cancelou": False}


@rotas.get("/abertos/unindo")
def unindo(leva: LevaA) -> dict[str, Any]:
    return {"anda": leva.anda}


@rotas.post("/abertos/unindo/abrir")
def abrir_pasta(leva: LevaA) -> dict[str, bool]:
    """Só abre a pasta que a própria Arqueia acabou de criar."""
    if not leva.anda or leva.anda["estado"] != "pronto" or not Path(leva.anda["pasta"]).is_dir():
        raise ErroArqueia("Esta pasta não existe mais.")
    if sys.platform == "win32":
        os.startfile(leva.anda["pasta"])  # noqa: S606 (pasta criada pela Arqueia)
    return {"ok": True}


# ------------------------------------------------------------ serviço local
class Escolha(BaseModel):
    pid: str = Field(max_length=80)
    no: str = Field(max_length=80)


class Escolhas(BaseModel):
    escolhas: list[Escolha] = Field(max_length=100)


class Pausa(BaseModel):
    pausado: bool


class Resposta(BaseModel):
    conversa: str = Field(max_length=300)
    pedido: str = Field(max_length=100)
    sim: bool


@rotas.get("/servico")
def ver(s: Serv) -> dict[str, Any]:
    return s.ver()


@rotas.get("/servico/pedidos")
def pedidos(s: Serv) -> dict[str, Any]:
    """Consulta leve, para a tela saber de longe se alguém espera uma permissão."""
    return {"ligado": s.ligado, "pausado": s.pausado, "pedidos": s.visitas.pedidos(), "chamadas": s.registro.total}


@rotas.get("/servico/projeto/{pid}")
def do_projeto(s: Serv, pid: str) -> list[dict[str, Any]]:
    return [o.ver() for o in s.ofertas.do_projeto(pid)]


@rotas.put("/servico/escolhas")
def escolher(s: Serv, e: Escolhas) -> dict[str, Any]:
    s.escolher([x.model_dump() for x in e.escolhas])
    return s.ver()


@rotas.post("/servico/ligar")
def ligar(s: Serv) -> dict[str, Any]:
    s.ligar()
    return s.ver()


@rotas.post("/servico/desligar")
def desligar(s: Serv) -> dict[str, Any]:
    s.desligar()
    return s.ver()


@rotas.post("/servico/pausa")
def pausar(s: Serv, p: Pausa) -> dict[str, Any]:
    s.pausado = p.pausado
    return s.ver()


@rotas.post("/servico/chave")
def trocar(s: Serv) -> dict[str, Any]:
    s.chaves.trocar()
    return s.ver()


@rotas.post("/servico/decidir")
def decidir(s: Serv, r: Resposta) -> dict[str, bool]:
    s.visitas.decidir(r.conversa, r.pedido, r.sim)
    return {"ok": True}
