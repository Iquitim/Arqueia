"""O contrato de uma equipe: quem são os agentes, como se relacionam e até onde podem ir.

É um formato neutro. A tela desenha a partir dele, a máquina de passos o cumpre, e outros programas podem lê-lo.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from arqueia.dominio.grafo import Fio, Grafo, No

INICIO, FIM = "inicio", "fim"  # as pontas: de onde o pedido vem e para onde a resposta vai
VOLTAS = 3
Forma = Literal["supervisor", "passagem", "sequencia", "grafo"]
Tipo = Literal["consulta", "passa", "depois"]


class Condicao(BaseModel):
    """Lista fechada, para não haver código dentro de um projeto."""

    op: Literal["contem", "igual", "maior", "menor", "opcao", "senao"]
    valor: str = Field(default="", max_length=200)


class Relacao(BaseModel):
    """``consulta``: ``de`` é o chefe e chama ``para``. ``passa``: ``de`` pode entregar a conversa. ``depois``: ``para`` recebe o resultado de ``de``."""

    de: str
    para: str
    tipo: Tipo
    se: Condicao | None = None
    voltas: int | None = Field(default=None, ge=1, le=50)


class Membro(BaseModel):
    id: str
    no: str  # o bloco de quem trabalha, no canvas
    nome: str
    tipo: Literal["agente", "fora"] = "agente"
    funcao: str = ""
    quando: str = ""
    recebe: str = "tudo"
    devolve: str = "tudo"
    tarefa: str = ""
    nucleo: Literal["llm", "slm", "regras", "fora"] = "regras"
    modelo: str = ""  # o bloco do modelo: membros com o mesmo usam uma cópia só
    passos: int = 6
    tem: list[str] = Field(default_factory=list)  # o que está ligado a ele


class Limites(BaseModel):
    """Sempre ligados. Não há como desligar um deles, só mudar o tamanho."""

    passos: int = Field(default=12, ge=1, le=100)
    minutos: int = Field(default=10, ge=1, le=120)
    tokens: int = Field(default=60_000, ge=1000, le=1_000_000)


class Contrato(BaseModel):
    versao: Literal[1] = 1
    id: str
    nome: str
    forma: Forma
    membros: list[Membro] = Field(max_length=40)
    relacoes: list[Relacao] = Field(default_factory=list, max_length=400)
    limites: Limites = Limites()
    falha: Literal["tentar", "pular", "parar"] = "tentar"
    memoria: Literal["separada", "partilhada"] = "separada"

    @model_validator(mode="after")
    def _pontas(self) -> Contrato:
        ids = {m.id for m in self.membros}
        if len(ids) != len(self.membros) or ids & {INICIO, FIM}:
            raise ValueError("Há agentes repetidos na equipe.")
        if any(r.de not in ids | {INICIO} or r.para not in ids | {FIM} for r in self.relacoes):
            raise ValueError("Uma relação aponta para um agente que não está na equipe.")
        return self

    def membro(self, i: str) -> Membro:
        return next(m for m in self.membros if m.id == i)

    def de(self, i: str, tipo: Tipo) -> list[Relacao]:
        return [r for r in self.relacoes if r.de == i and r.tipo == tipo]


# ---------------------------------------------------------------- do canvas para o contrato
def ficha(g: Grafo, no: str, peca: No | None = None) -> Membro:
    n = g.no(no)
    nucleo = g.nucleo(n.id)
    condutor = next((p for p in g.filhos(n.id) if p.tipo == "condutor"), None)
    return Membro(
        id=peca.id if peca else n.id, no=n.id, nome=n.rotulo, tarefa=str(peca.params["tarefa"]) if peca else "",
        **{k: str(n.params[k]).strip() for k in ("funcao", "quando", "recebe", "devolve")},
        nucleo="regras" if nucleo is None else "llm" if nucleo.tipo == "llm" else "slm", modelo=nucleo.id if nucleo else "",
        passos=int(condutor.params["limite"]) if condutor else 6, tem=g.instrumentos(n.id),
    )


def _de_fora(p: No) -> Membro:
    return Membro(id=p.id, no=p.id, nome=p.rotulo, tipo="fora", nucleo="fora", tarefa=str(p.params["tarefa"]), funcao=str(p.params["funcao"]).strip(), quando=str(p.params["quando"]).strip(), modelo=str(p.params["endereco"]).strip())


def _condicao(f: Fio) -> Condicao | None:
    return Condicao(**f.se.model_dump()) if f.se else None


def ler(g: Grafo, cap: str) -> Contrato | None:
    """A equipe que responde por este bloco. ``None``: é um agente sozinho, e nada muda para ele."""
    n = g.no(cap)
    return _da_capsula(g, n) if n.tipo == "cap_equipe" else _dos_fios(g, n) if n.tipo == "cap_agente" else None


def _da_capsula(g: Grafo, cap: No) -> Contrato:
    p, membros, pontas = cap.params, {}, {}
    for q in g.filhos(cap.id):
        if q.tipo == "membro" and (a := g.agente_de(q)):
            membros[q.id] = ficha(g, a.id, q)
        elif q.tipo == "membro_fora":
            membros[q.id] = _de_fora(q)
        elif q.tipo in ("chegada", "entrega"):
            pontas[q.id] = INICIO if q.tipo == "chegada" else FIM
    rs = []
    for f in g.fios:
        de, para = pontas.get(f.de, f.de), pontas.get(f.para, f.para)
        if de not in {*membros, INICIO} or para not in {*membros, FIM} or (de, para) == (INICIO, FIM):
            continue
        tipo = g.relacao(f)
        # No canvas, quem é consultado entrega ao chefe. No contrato, o chefe chama.
        rs.append(Relacao(de=para, para=de, tipo=tipo) if tipo == "consulta" else Relacao(de=de, para=para, tipo=tipo, se=_condicao(f), voltas=f.voltas))
    return Contrato(
        id=cap.id, nome=cap.rotulo, forma=p["forma"], membros=list(membros.values()), relacoes=rs,
        limites=Limites(passos=p["passos"], minutos=p["minutos"], tokens=int(p["tokens"]) * 1000), falha=p["falha"], memoria=p["memoria"],
    )


def _dos_fios(g: Grafo, cap: No) -> Contrato | None:
    """Agentes ligados direto um ao outro, sem o bloco Equipe. Fala-se com ``cap``, que responde."""
    membros: dict[str, Membro] = {}
    rs: list[Relacao] = []
    pilha = [cap.id]
    while pilha:
        if (a := pilha.pop()) in membros:
            continue
        membros[a] = ficha(g, a)
        for f in g.fios:
            if a not in (f.de, f.para) or not (g.no(f.de).tipo == g.no(f.para).tipo == "cap_agente"):
                continue
            tipo, outro = g.relacao(f), f.de if f.para == a else f.para
            # Só entra quem este agente alcança: quem ele consulta, quem vem antes dele e a quem ele passa a conversa.
            if (f.de == a) != (tipo == "passa"):
                continue
            rs.append(Relacao(de=a, para=outro, tipo=tipo) if tipo in ("consulta", "passa") else Relacao(de=outro, para=a, tipo="depois", se=_condicao(f)))
            pilha.append(outro)
    if len(membros) == 1:
        return None
    tipos = {r.tipo for r in rs}
    segue = {r.para for r in rs if r.tipo == "depois"}
    flui = {cap.id} | {r.de for r in rs if r.tipo == "depois"}
    rs += [Relacao(de=INICIO, para=i, tipo="depois") for i in flui if i not in segue] + [Relacao(de=cap.id, para=FIM, tipo="depois")]
    forma: Any = {frozenset({"consulta"}): "supervisor", frozenset({"passa"}): "passagem", frozenset({"depois"}): "sequencia"}.get(frozenset(tipos), "grafo")
    return Contrato(id=cap.id, nome=cap.rotulo, forma=forma, membros=list(membros.values()), relacoes=rs)
