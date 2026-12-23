"""Catálogos de modelos e de dados abertos, downloads e fine-tuning. Só estas rotas podem levar a uma conexão com a internet, e sempre por um clique."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, UploadFile
from pydantic import BaseModel, Field

from arqueia.abertos import dados as da
from arqueia.abertos import relatorio
from arqueia.agente.rede import ollama_modelos
from arqueia.api.comum import Lab
from arqueia.erros import ErroArqueia
from arqueia.servico import abertos as sa

rotas = APIRouter()
MAX_PLANILHA = 60 * 1024 * 1024
SEM_JANELA = "Isto só funciona na janela do programa."


class Ref(BaseModel):
    ref: str = Field(min_length=1, max_length=300)


class Marca(BaseModel):
    id: str = Field(min_length=1, max_length=300)


class Fala(BaseModel):
    ref: str = Field(min_length=1, max_length=300)
    ajuste: str = Field(default="", max_length=40)
    texto: str = Field(min_length=1, max_length=4000)


class Pedido(BaseModel):
    quantos: int = Field(default=0, ge=0, le=da.MAX_AMOSTRA)


class Pares(BaseModel):
    de: Literal["bloco", "avaliacoes", "linhas"]
    no: str = Field(default="", max_length=40)
    linhas: list[tuple[str, str]] = Field(default_factory=list, max_length=20_000)


class Treino(BaseModel):
    modelo: str = Field(max_length=60)
    nome: str = Field(default="", max_length=80)
    receita: dict[str, int] = Field(default_factory=dict)


class Nome(BaseModel):
    nome: str = Field(min_length=1, max_length=80)


OK = {"ok": True}


# ---------------------------------------------------------------- modelos
@rotas.get("/abertos/modelos")
def modelos(lab: Lab, de_novo: bool = False) -> dict[str, Any]:
    ms = ollama_modelos()
    return {**lab.abertos.ver(de_novo), "ollama": {"no_ar": ms is not None, "modelos": ms or []}, "ajustes": lab.ajustes.lista(), "pecas": lab.ajustes.pecas()}


@rotas.get("/abertos/llm")
def do_bloco(lab: Lab, ref: str, ajuste: str = "") -> dict[str, Any]:
    """O que o bloco LLM mostra em Detalhes, sem reler o computador inteiro."""
    ab, k = lab.abertos, lab.abertos.familia(ref)
    falta = ""
    if ab.e_aberto(ref):
        try:
            ab.caminho(ref)
        except ErroArqueia as e:
            falta = e.mensagem
    m = next((q for q in ab.ver()["modelos"] if q["id"] == k), None) if k else None
    meus = [{"id": a["id"], "nome": a["nome"]} for a in lab.ajustes.lista() if a["modelo"] == k] if k else []
    return {"aberto": ab.e_aberto(ref), "nome": ab.nome(ref), "modelo": m, "falta": falta, "ajustes": meus, "falta_ajuste": bool(ajuste) and ajuste not in {a["id"] for a in meus}, "no_ar": None if ab.e_aberto(ref) or not ref else ollama_modelos() is not None}


@rotas.get("/abertos/baixas")
def baixas(lab: Lab) -> list[dict[str, Any]]:
    return [b.ver() for b in lab.abertos.baixas.todas.values()]


@rotas.post("/abertos/modelos/baixar")
def baixar(lab: Lab, r: Ref) -> dict[str, bool]:
    lab.abertos.baixar(r.ref)
    return OK


@rotas.post("/abertos/baixas/pausar")
def pausar(lab: Lab, r: Ref) -> dict[str, bool]:
    lab.abertos.baixas.pausar(r.ref)
    return OK


@rotas.post("/abertos/baixas/esquecer")
def esquecer(lab: Lab, r: Ref) -> dict[str, bool]:
    lab.abertos.baixas.esquecer(r.ref)
    return OK


@rotas.post("/abertos/modelos/apagar")
def apagar(lab: Lab, r: Ref) -> dict[str, bool]:
    lab.abertos.apagar(r.ref)
    return OK


@rotas.get("/abertos/relatorio")
def ver_relatorio(lab: Lab) -> dict[str, str]:
    return {"texto": relatorio.escrever(lab.abertos)}


@rotas.post("/abertos/modelos/testar")
def testar(lab: Lab, r: Ref) -> dict[str, Any]:
    return lab.abertos.testar(r.ref)


@rotas.post("/abertos/favorito")
def favorito(lab: Lab, m: Marca) -> dict[str, bool]:
    return {"favorito": lab.abertos.pref.favorito(m.id)}


@rotas.post("/abertos/modelos/trazer")
def trazer_gguf(lab: Lab) -> dict[str, Any]:
    if not lab.janela:
        raise ErroArqueia(SEM_JANELA)
    p = lab.janela.qual_gguf()
    return {"ref": lab.abertos.trazer(p) if p else None}


@rotas.post("/abertos/pasta")
def pasta(lab: Lab) -> dict[str, Any]:
    if not lab.janela:
        raise ErroArqueia(SEM_JANELA)
    p = lab.janela.qual_pasta()
    if p:
        lab.abertos.mudar_pasta(p)
    return {"mudou": bool(p)}


# ---------------------------------------------------------------- dados
@rotas.get("/abertos/dados")
def dados(lab: Lab) -> dict[str, Any]:
    return {**da.catalogo(), "favoritos": lab.abertos.pref.d["favoritos"]}


@rotas.post("/abertos/dados/{qual}/previa")
def previa(lab: Lab, qual: str) -> dict[str, Any]:
    return lab.dados_abertos.previa(qual)


@rotas.post("/projetos/{pid}/abertos/dados/{qual}")
def usar(lab: Lab, pid: str, qual: str, p: Pedido) -> dict[str, Any]:
    return sa.guardar(lab.dep, pid, lab.dados_abertos.trazer(qual, p.quantos))


# ---------------------------------------------------------------- fine-tuning
@rotas.get("/projetos/{pid}/abertos/ajuste/{modelo}")
def preparo(lab: Lab, pid: str, modelo: str) -> dict[str, Any]:
    return {**lab.ajustes.preparo(modelo), "origens": sa.origens(lab.dep, lab.avaliacoes, pid, lab.grafo(pid)), "treino": lab.ajustes.ver_treino()}


@rotas.post("/abertos/ajuste/{modelo}/preparar")
def preparar(lab: Lab, modelo: str) -> dict[str, bool]:
    lab.ajustes.preparar(modelo)
    return OK


@rotas.post("/projetos/{pid}/abertos/pares")
def pares(lab: Lab, pid: str, p: Pares) -> dict[str, Any]:
    if p.de == "linhas":
        return lab.ajustes.guardar_pares(p.linhas)
    g = lab.grafo(pid)
    if p.de == "avaliacoes":
        return lab.ajustes.guardar_pares(sa.das_avaliacoes(lab.avaliacoes, pid, g, p.no))
    ps, fonte, _ = sa.do_bloco(lab.dep, pid, g, p.no)
    return lab.ajustes.guardar_pares(ps, fonte)


@rotas.post("/abertos/pares/arquivo")
def pares_de_arquivo(lab: Lab, arquivo: UploadFile) -> dict[str, Any]:
    b = arquivo.file.read(MAX_PLANILHA + 1)
    if len(b) > MAX_PLANILHA:
        raise ErroArqueia("A planilha passa de 60 MB. Traga uma parte menor.")
    return lab.ajustes.guardar_pares(sa.do_arquivo(arquivo.filename or "arquivo.csv", b))


@rotas.post("/abertos/ajuste/treinar")
def treinar(lab: Lab, t: Treino) -> dict[str, bool]:
    lab.ajustes.treinar(t.modelo, t.nome, t.receita)
    return OK


@rotas.get("/abertos/treino")
def treino(lab: Lab) -> dict[str, Any]:
    return {"treino": lab.ajustes.ver_treino()}


@rotas.post("/abertos/treino/parar")
def parar(lab: Lab, guardar: bool = False) -> dict[str, bool]:
    lab.ajustes.parar(guardar)
    return OK


@rotas.post("/abertos/comparar")
def comparar(lab: Lab, f: Fala) -> dict[str, Any]:
    """O mesmo pedido, com o fine-tuning desligado e ligado."""
    ad = lab.ajustes.adaptador(f.ajuste, f.ref)
    fs = [{"role": "user", "content": f.texto}]
    a, d = (lab.abertos.conversar(f.ref, fs, adaptador=ad, escala=e, temperatura=0.0, maximo=400) for e in (0, 1))
    return {"antes": a["texto"], "depois": d["texto"]}


@rotas.patch("/abertos/ajustes/{i}")
def renomear(lab: Lab, i: str, n: Nome) -> dict[str, bool]:
    lab.ajustes.renomear(i, n.nome)
    return OK


@rotas.delete("/abertos/ajustes/{i}")
def apagar_ajuste(lab: Lab, i: str) -> dict[str, bool]:
    lab.ajustes.apagar(i)
    return OK


@rotas.delete("/abertos/originais/{modelo}")
def apagar_originais(lab: Lab, modelo: str) -> dict[str, bool]:
    lab.ajustes.apagar_originais(modelo)
    return OK


@rotas.delete("/abertos/pecas")
def remover_pecas(lab: Lab) -> dict[str, bool]:
    lab.ajustes.remover_pecas()
    return OK
