"""Um agente da Arqueia trabalhando em uma equipe: recebe a sua vez, faz a sua parte e devolve. A equipe não sabe como."""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from arqueia.agente import datas
from arqueia.agente.ferramentas import Ferramenta, montar, nome_tecnico
from arqueia.agente.voz import Conversa
from arqueia.dominio.grafo import Grafo
from arqueia.equipe.contrato import Contrato, Membro
from arqueia.equipe.passos import Vez, Volta
from arqueia.equipe.repasse import CHEFE, PAPEL, cercar, mensagem
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import decidir as dc

if TYPE_CHECKING:
    from arqueia.agente.conversa import Agente


class Passou(Exception):
    """Um agente entrega a conversa a outro. Interrompe o que ele fazia."""

    def __init__(self, para: str, nome: str, motivo: str) -> None:
        super().__init__(para)
        self.para, self.nome, self.motivo = para, nome, motivo


class Voz(Conversa):
    """Faz de conta que é uma conversa. O que o agente diz vai para o passo dele, e o que ele pede vai para a pessoa."""

    def __init__(self, mae: Conversa, vez: Vez, itens: list[dict[str, Any]], colegas: set[str]) -> None:
        self.mae, self.vez, self.colegas = mae, vez, colegas
        super().__init__(mae.pid, vez.membro.no, itens)
        self.visita = mae.visita
        self.fim: dict[str, Any] = {}
        self.fontes: list[str] = []

    @property
    def cancelada(self) -> bool:
        return self.vez.cancelou()

    @cancelada.setter
    def cancelada(self, _: bool) -> None:
        """Quem cancela é a conversa da equipe."""

    def dizer(self, **x: Any) -> dict[str, Any]:
        if x["quem"] == "ele":
            self.fim = x
        elif x["quem"] == "guardou":
            self.mae.dizer(**x, agente=self.vez.membro.no)
        elif x.get("no") not in self.colegas:  # a parte do colega já é um passo da linha do tempo
            if x["quem"] == "passo":
                self.fontes.append(str(x.get("voltou", "")))
            self.vez.anotar({k: v for k, v in x.items() if v not in (None, "", False)})
            if x.get("mudou"):  # a tela aplica o que mudou no projeto a partir da conversa
                self.mae.dizer(**x)
        return x

    def perguntar(self, **x: Any) -> tuple[bool, bool]:
        t0 = time.monotonic()
        try:
            return self.mae.perguntar(agente=self.vez.membro.nome, **x)
        finally:
            self.vez.esperou(time.monotonic() - t0)

    def gastou(self, leu: int, escreveu: int) -> None:
        self.vez.gastar(leu, escreveu)


def ficha(m: Membro) -> str:
    return " ".join(q for q in (m.funcao, f"Chame quando: {m.quando}" if m.quando else "", f"Usa: {', '.join(m.tem)}." if m.tem and not m.funcao else "") if q)


def _colegas(ag: Agente, pid: str, g: Grafo, vez: Vez, cerca: bool) -> list[Ferramenta]:
    """Cada colega vira uma ferramenta. ``dado`` é o que ele sabe usar: com isso, regras e SLM entendem de que ele cuida."""
    out = []

    def sabe(m: Membro) -> list[Ferramenta]:
        return montar(pid, g, m.no, ag.fluxo, lambda *_: None)[0] if m.tipo == "agente" else []

    def chamar(m: Membro) -> Callable[[dict[str, Any]], str]:
        def f(a: dict[str, Any]) -> str:
            r = vez.perguntar(m.id, str(a.get("pergunta") or vez.pedido))
            return cercar(m.nome, r) if cerca else r

        return f

    def entregar(m: Membro) -> Callable[[dict[str, Any]], str]:
        def f(a: dict[str, Any]) -> str:
            raise Passou(m.id, m.nome, str(a.get("motivo") or "")[:1000])

        return f

    def esquema(k: str, como: str) -> dict[str, Any]:
        return {"type": "object", "properties": {k: {"type": "string", "description": como}}, "required": [k]}

    for m in vez.consulta:
        out.append(Ferramenta(nome_tecnico("perguntar", m.nome), m.no, m.nome, f"Pergunta a {m.nome}, um colega de equipe. {ficha(m)}", esquema("pergunta", "a pergunta completa, com todos os dados que o colega precisa"), chamar(m), "colega", dado=sabe(m)))
    for m in vez.passa:
        out.append(Ferramenta(nome_tecnico("passar", "para", m.nome), m.no, m.nome, f"Entrega a conversa a {m.nome}, que passa a responder à pessoa. Use quando o pedido for assunto dele. {ficha(m)}", esquema("motivo", "por que o pedido é assunto dele"), entregar(m), "colega", dado=sabe(m)))
    return out


def _lembrancas(ag: Agente, pid: str, g: Grafo, k: Contrato, eu: Membro) -> list[Ferramenta]:
    """Memória partilhada: cada um lê também as anotações dos outros, e só escreve nas suas."""
    out = []
    for m in k.membros if k.memoria == "partilhada" else []:
        if m.tipo == "agente" and m.no != eu.no:
            for f in montar(pid, g, m.no, ag.fluxo, lambda *_: None)[0]:
                if f.tipo == "lembrar":
                    f.rotulo = f"{f.rotulo} de {m.nome}"
                    f.nome, f.como = nome_tecnico("ler", f.rotulo), f"Lê as anotações de {m.nome}, um colega de equipe."
                    out.append(f)
    return out


def rodar(ag: Agente, mae: Conversa, g: Grafo, k: Contrato, vez: Vez) -> Volta:
    m = vez.membro
    if m.tipo == "fora":
        return _de_fora(ag, mae, vez)
    if m.nucleo == "llm":
        return _uma(ag, mae, g, k, vez, mensagem(vez.pedido, vez.recebidos, m.tarefa, vez.pergunta, vez.quem, vez.fala))
    # Um SLM ou regras entendem uma frase curta. Se a do colega não serviu, valem as palavras da própria pessoa.
    frases = dict.fromkeys(q for q in ("" if vez.fala else vez.pergunta, m.tarefa, vez.pedido) if q)
    for texto in frases:
        v = _uma(ag, mae, g, k, vez, texto)
        if v.soube or v.passou:
            return v
    return v


def _uma(ag: Agente, mae: Conversa, g: Grafo, k: Contrato, vez: Vez, texto: str) -> Volta:
    m, llm = vez.membro, vez.membro.nucleo == "llm"
    antes = [i for i in mae.itens if i["quem"] in ("eu", "ele")] if vez.fala and llm else []
    if antes and antes[-1]["quem"] == "eu":
        antes.pop()  # é o pedido de agora, que vai inteiro na mensagem
    c = Voz(mae, vez, [*antes, {"i": 0, "quem": "eu", "texto": texto}], {q.no for q in [*vez.consulta, *vez.passa]})
    if llm:
        c.papel = f"\n{PAPEL}" + (f" A sua função: {m.funcao}" if m.funcao else "") + (f" {CHEFE}" if vez.consulta else "")
    if m.recebe == "numeros":  # só quem diz que recebe números os tira da fala de um colega
        c.valores = " ".join(t for _, t in vez.recebidos)
    try:
        ag.agir(c, g, texto, vez.usar, _colegas(ag, mae.pid, g, vez, llm) + _lembrancas(ag, mae.pid, g, k, m))
    except Passou as p:
        return Volta("", passou=p.para, motivo=p.motivo, decidiu=p.nome, modelo=str(c.fim.get("fonte", "")))
    f = c.fim
    decidiu = str(f.get("decidiu") or f.get("usou") or "")
    soube = not f.get("erro") and "pedido" in f and (llm or (bool(decidiu) and decidiu != dc.FORA and (vez.fala or decidiu != dc.CONVERSAR)))
    extra = {q: f[q] for q in ("pedido", "opcoes", "sugere", "tokens", "pensou", "usou", "decidiu", "no") if f.get(q) and not (llm and q == "tokens")}
    fontes = [*c.fontes, str(g.no(m.no).params["instrucoes"]), str(datas.hoje()), *(str(i["texto"]) for i in antes)] if llm else None
    return Volta(str(f.get("texto", "")), soube, decidiu=decidiu, modelo=str(f.get("fonte", "")) if llm else "", fontes=fontes, extra=extra)


def _de_fora(ag: Agente, mae: Conversa, vez: Vez) -> Volta:
    """Um agente A2A: cada uso pede permissão e mostra exatamente o que vai sair daqui."""
    m = vez.membro
    texto = mensagem(vez.pedido, vez.recebidos, m.tarefa, vez.pergunta, vez.quem)
    c = Voz(mae, vez, [], set())
    abertos: list[Any] = []
    try:
        f = ag.a2a(m.no, m.nome, m.modelo, abertos)
        r = ag.usar(c, f, {"pergunta": texto})
    except json.JSONDecodeError as e:
        raise ErroArqueia(f"{m.nome} respondeu algo que não dá para ler.") from e
    finally:
        for a in abertos:
            a.fechar()
    return Volta(r, bool(r.strip()), fontes=[r], modelo="de fora", extra={"pedido": vez.pedido})
