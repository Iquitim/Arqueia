"""Ensinar, comparar, explorar e levar modelos."""

from __future__ import annotations

import secrets
from typing import Any, Literal

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from arqueia.api.comum import Lab, baixar
from arqueia.dominio.grafo import Fio, No
from arqueia.erros import ErroArqueia
from arqueia.exportar.pacote import montar
from arqueia.familias.midia import pedacos as md
from arqueia.familias.serie import modelo as serie
from arqueia.familias.tabela import explicar
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import dentro, espaco
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto.amostragem import Amostragem
from arqueia.servico import conferencia
from arqueia.servico.modelos import Pronto

rotas = APIRouter(prefix="/projetos/{pid}/modelos")


class Parar(BaseModel):
    descartar: bool = False


class Usar(BaseModel):
    n: int


class Rascunho(BaseModel):
    """As peças de dentro do modelo, como ficariam."""

    nos: list[No] = Field(max_length=60)
    fios: list[Fio] = Field(max_length=200)


class Ver(BaseModel):
    """Pedido da tela Explorar. ``qual``: número da versão, ``rascunho`` ou ``uso``."""

    qual: str = Field(default="uso", pattern=r"^(uso|rascunho|\d{1,6})$")
    o: Literal["ficha", "desenho", "conta", "caso", "mapa", "olhar", "escrever", "gerar", "espaco", "perto", "frase", "decidir", "instruir"] = "ficha"
    peca: str = ""
    arvore: int = 0
    caso: dict[str, Any] = Field(default_factory=dict)
    x: str = ""
    y: str | None = None
    texto: str = Field(default="", max_length=20_000)
    prompt: str = Field(default="", max_length=4_000)
    fora: list[str] = Field(default_factory=list, max_length=200)
    pos: int = 0
    cabeca: int = 0
    temperatura: float = Field(default=0.7, ge=0, le=3)
    top_k: int = Field(default=0, ge=0, le=100_000)
    top_p: float = Field(default=1.0, gt=0, le=1)
    quantos: int = Field(default=40, ge=1, le=400)
    semente: int | None = None
    rotulo: int = 0

    @property
    def amostragem(self) -> Amostragem:
        return Amostragem(self.temperatura, self.top_k, self.top_p)


@rotas.get("")
def situacao(lab: Lab, pid: str) -> dict[str, Any]:
    return lab.modelos.situacao(pid, lab.grafo(pid))


@rotas.post("/{cap}/calcular")
def calcular(lab: Lab, pid: str, cap: str) -> dict[str, Any]:
    f = lab.modelos.calcular(pid, lab.grafo(pid), cap)
    return {k: f[k] for k in ("leitura", "medidas", "ms", "assinatura")}


@rotas.post("/{cap}/salvar")
def salvar(lab: Lab, pid: str, cap: str) -> dict[str, int]:
    return {"n": lab.modelos.salvar(pid, lab.grafo(pid), cap)}


@rotas.post("/{cap}/testar")
def testar(lab: Lab, pid: str, cap: str) -> list[dict[str, Any]]:
    return lab.modelos.testar_metodos(pid, lab.grafo(pid), cap)


@rotas.get("/{cap}/custo")
def custo(lab: Lab, pid: str, cap: str) -> dict[str, Any]:
    return lab.modelos.custo(pid, lab.grafo(pid), cap)


@rotas.get("/{cap}/conferencia")
def conferir_dados(lab: Lab, pid: str, cap: str) -> dict[str, Any]:
    """O que há de bom e de ruim nos dados ligados, e como ele vai ler alguns exemplos."""
    return conferencia.conferir(lab.modelos, pid, lab.grafo(pid), cap)


@rotas.post("/{cap}/treinar")
def treinar(lab: Lab, pid: str, cap: str) -> dict[str, bool]:
    lab.modelos.treinar(pid, lab.grafo(pid), cap)
    return {"ok": True}


@rotas.post("/{cap}/parar")
def parar(lab: Lab, pid: str, cap: str, p: Parar) -> dict[str, bool]:
    lab.modelos.parar(pid, cap, p.descartar)
    return {"ok": True}


@rotas.get("/{cap}/andamento")
def andamento(lab: Lab, pid: str, cap: str, desde: int = 0) -> dict[str, Any] | None:
    return lab.modelos.andamento(pid, cap, lab.grafo(pid).assinatura(cap), desde)


@rotas.get("/{cap}/versoes")
def versoes(lab: Lab, pid: str, cap: str) -> list[dict[str, Any]]:
    return lab.modelos.versoes(pid, cap)


@rotas.post("/{cap}/usar")
def usar(lab: Lab, pid: str, cap: str, u: Usar) -> dict[str, bool]:
    lab.dep.usar(pid, cap, u.n)
    return {"ok": True}


@rotas.delete("/{cap}/versoes/{n}")
def apagar(lab: Lab, pid: str, cap: str, n: int) -> dict[str, bool]:
    lab.modelos.apagar(pid, cap, n)
    return {"ok": True}


@rotas.get("/{cap}/versoes/{n}/desenho")
def desenho(lab: Lab, pid: str, cap: str, n: int) -> dict[str, Any]:
    f = lab.modelos.ficha(pid, cap, n)
    return {k: f[k] for k in ("desenho", "params", "fonte")}


@rotas.get("/{cap}/comparar")
def comparar(lab: Lab, pid: str, cap: str, a: int, b: int) -> dict[str, Any]:
    return lab.modelos.comparar(pid, cap, a, b)


@rotas.post("/{cap}/rascunho")
def rascunhar(lab: Lab, pid: str, cap: str, r: Rascunho) -> dict[str, Any]:
    return lab.modelos.rascunhar(pid, lab.grafo(pid), cap, r.nos, r.fios)


@rotas.get("/{cap}/versoes/{n}/exportar")
def exportar(lab: Lab, pid: str, cap: str, n: int) -> Response:
    f = lab.modelos.ficha(pid, cap, n)
    return baixar(montar(f, lab.dep.pesos(pid, cap, n), _prompt(lab, pid, cap)), f"{f['nome']} v{n}.zip", "application/zip")


def _prompt(lab: Any, pid: str, cap: str) -> str:
    n = next((n for n in lab.grafo(pid).nos if n.id == cap), None)
    return str(n.params.get("prompt", "")) if n else ""


# ---------------------------------------------------------------- explorar
@rotas.post("/{cap}/ver")
def ver(lab: Lab, pid: str, cap: str, v: Ver) -> Any:
    m = lab.modelos.pegar(pid, cap, v.qual).com_prompt(v.prompt)
    if v.o == "ficha":
        f = {k: m.ficha.get(k) for k in ("familia", "nome", "modelo", "medidas", "leitura", "n", "params")}
        if m.modelo.get("escritos"):
            f["modelo"] = {**m.modelo, "escritos": md.mostrar_escritos(m.modelo.get("midia"), m.modelo["escritos"])}
        return f
    return {"tabela": _tabela, "serie": _serie, "texto": _texto}[m.fam](m, v)


def _tabela(m: Pronto, v: Ver) -> Any:
    if v.o == "caso":
        return explicar.prever_caso(m.modelo, m.estados, v.caso)
    if v.o == "mapa":
        nomes = {p["coluna"] for p in m.modelo["preparo"]}
        if v.x not in nomes or (v.y and v.y not in nomes):
            raise ErroArqueia("O modelo não olha essa coluna.")
        return explicar.mapa(m.modelo, m.estados, v.x, v.y or None, v.caso)
    if v.peca not in {p["id"] for p in m.modelo["pecas"]}:
        raise ErroArqueia("Esta peça não faz parte do modelo treinado.")
    if v.o == "desenho":
        return explicar.desenho(m.modelo, m.estados, v.peca, v.arvore)
    if v.o == "conta":
        return explicar.conta(m.modelo, m.estados, v.caso, v.peca)
    raise ErroArqueia("Este modelo não tem essa visão.")


def _serie(m: Pronto, v: Ver) -> Any:
    if v.o != "conta" or v.peca not in {p["id"] for p in m.modelo["pecas"]}:
        raise ErroArqueia("Este modelo não tem essa visão.")
    return serie.conta(m.modelo, m.estados, v.peca)


def _texto(m: Pronto, v: Ver) -> Any:
    semente = secrets.randbelow(2**31) if v.semente is None else v.semente
    if v.o in ("espaco", "perto"):
        nomes = md.vocabulario(m.midia) if m.midia else m.dic.lista  # type: ignore[union-attr]
        return espaco.mapa(m.rede, nomes, m.semente, m.antes) if v.o == "espaco" else espaco.perto(m.rede, nomes, v.pos, m.semente, inicio=m.antes)
    if m.midia:
        return _midia(m, v, semente)
    assert m.dic
    ids = dc.codificar(m.dic, v.texto, m.rede.contexto, m.decisoes["sep"]) if m.decisoes else m.dic.codificar(m.entrada(v.texto))
    if v.o == "instruir":
        return _instruir(m, v, semente)
    if not v.texto.strip():
        raise ErroArqueia("Escreva ao menos uma palavra.")
    if v.o == "decidir" and not m.decisoes or v.o == "escrever" and m.decisoes:
        raise ErroArqueia("Este modelo não tem essa visão.")
    with m.trava:
        if v.o == "decidir":
            return dc.chances(m.rede, m.dic, m.decisoes, v.texto)
        if v.o == "olhar":
            r = dentro.olhar(m.rede, ids, m.dic.lista, v.fora, v.amostragem)
            return {**r, "cortou": len(ids) > len(r["ids"])}
        if v.o == "frase":
            return espaco.frase(m.rede, ids, m.dic.lista, v.fora)
        if v.o == "conta":
            return dentro.conta(m.rede, ids, m.dic.lista, v.fora, v.peca, v.pos, v.cabeca, v.amostragem)
        return _escrever(m, v, semente)


def _escrever(m: Pronto, v: Ver, semente: int) -> dict[str, Any]:
    """Quem chama já tem a trava. O prompt é lido, mas não aparece na resposta."""
    assert m.dic
    dele, ids = m.dic.codificar(v.texto), m.dic.codificar(m.entrada(v.texto))
    saiu = m.rede.escrever(ids, v.quantos, v.amostragem, semente, parar=m.dic.indice.get("\n"))
    inteiro, antes = m.dic.juntar(dele + saiu), m.dic.juntar(dele)
    return {"comeco": antes, "texto": inteiro[len(antes) :], "desconhecidas": [p for p, i in zip(m.dic.cortar(v.texto), dele, strict=True) if i == 0][:10], "tokens": [len(ids), len(saiu)]}


def _instruir(m: Pronto, v: Ver, semente: int) -> dict[str, Any]:
    """O mesmo começo, com e sem o prompt, e o que há de estranho nele."""
    if m.decisoes:
        raise ErroArqueia("O SLM que decide não lê prompt de sistema.")
    assert m.dic
    out: dict[str, Any] = it.analisar(m.prompt, m.modelo.get("instrucoes"), m.dic, m.rede.contexto, v.texto)
    if v.texto.strip():
        with m.trava:
            out["com"], out["sem"] = _escrever(m, v, semente)["texto"], _escrever(m.com_prompt(""), v, semente)["texto"]
        out["mudou"] = out["com"].strip() != out["sem"].strip()
    return out


def _midia(m: Pronto, v: Ver, semente: int) -> Any:
    d = m.midia
    k, n = len(d["livro"]), d["tamanho"]
    rot = max(0, min(v.rotulo, len(d["rotulos"]) - 1))
    # No meio do desenho há contexto dos dois lados para olhar. O começo sai igual ao da sequência inteira.
    ate = max(2, min(v.quantos, dentro.MAX_PEDACOS, n + 1))
    with m.trava:
        seq = m.rede.escrever([k + rot], n if v.o == "gerar" else ate - 1, v.amostragem, semente, proibidos=tuple(range(k, m.modelo["vocab"])))
        if v.o == "gerar":
            return {"rotulo": d["rotulos"][rot], "ids": seq, "semente": semente, **md.mostrar(d, seq)}
        ids, nomes = [k + rot, *seq], md.vocabulario(d)
        if v.o == "olhar":
            return {**dentro.olhar(m.rede, ids, nomes, v.fora, v.amostragem), "cortou": True}
        if v.o == "frase":
            return espaco.frase(m.rede, ids, nomes, v.fora)
        if v.o == "conta":
            return dentro.conta(m.rede, ids, nomes, v.fora, v.peca, v.pos, v.cabeca, v.amostragem)
    raise ErroArqueia("Este modelo não tem essa visão.")
