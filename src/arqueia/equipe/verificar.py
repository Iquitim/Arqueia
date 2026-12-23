"""O que está errado em uma equipe, antes de ela rodar, e quanto um pedido pode custar."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from arqueia.dominio.contas import simples
from arqueia.equipe.contrato import FIM, INICIO, VOLTAS, Contrato, Membro
from arqueia.equipe.formas import plano

ENTREGAS = {"tudo": "qualquer coisa", "texto": "texto", "numeros": "números", "lista": "uma lista"}


def _funcao(m: Membro) -> str:
    """Uma primeira ficha, tirada do que está ligado ao agente."""
    return f"Cuida de {', '.join(m.tem[:-1])} e {m.tem[-1]}." if len(m.tem) > 1 else f"Cuida de {m.tem[0]}." if m.tem else ""


def verificar(k: Contrato, faltas: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """``faltas``: o que impede cada membro de trabalhar, dito por quem conhece os modelos.

    ``grave`` impede de rodar. ``conserto`` é o que resolve com um clique.
    """
    out: list[dict[str, Any]] = []

    def aviso(no: str, texto: str, grave: bool = False, **conserto: Any) -> None:
        out.append({"no": no, "texto": texto, "grave": grave, **({"conserto": conserto} if conserto else {})})

    if not k.membros:
        aviso(k.id, "A equipe está vazia. Ligue agentes a ela.", True)
        return out
    p = plano(k)
    for m in k.membros:
        if falta := (faltas or {}).get(m.id):
            aviso(m.no, falta, True)
    if not p.segue.get(INICIO):
        aviso(k.id, "O pedido não chega a ninguém. Ligue a peça Pedido a um agente.", True, arrumar=k.forma)
    elif not p.passa and not any(r.para == FIM for rs in p.segue.values() for r in rs):
        aviso(k.id, "Nenhum agente está ligado à Resposta.", True, arrumar=k.forma)
    if len(k.membros) == 1:
        aviso(k.id, "Só há um agente. Uma equipe vale a pena quando separa assuntos, ferramentas ou modelos.")
    _papeis(k, aviso)
    for m in k.membros:
        if m.id not in p.alcanca and p.segue.get(INICIO):
            aviso(m.id, f"Ninguém chama {m.nome}. Ligue-o a outro agente ou tire-o da equipe.", arrumar=k.forma)
    _caminhos(k, p, aviso)
    return out


def _papeis(k: Contrato, aviso: Callable[..., None]) -> None:
    chamados = {r.para for r in k.relacoes if r.tipo != "depois"}
    iguais: dict[str, str] = {}
    for m in k.membros:
        if not m.funcao and (m.id in chamados or k.forma == "grafo"):
            f = _funcao(m)
            aviso(m.no, f"{m.nome} não diz para que serve. É pela função que os colegas o escolhem.", **({"params": {"funcao": f}} if f else {}))
        elif m.funcao:
            c = " ".join(simples(m.funcao).split()).strip(".")
            if c in iguais and not (m.tarefa and k.forma in ("sequencia", "grafo")):
                f = _funcao(m)
                aviso(m.no, f"{m.nome} e {iguais[c]} têm a mesma função. Quem escolhe não sabe qual chamar.", **({"params": {"funcao": f}} if f and simples(f).strip(".") != c else {}))
            iguais.setdefault(c, m.nome)
    for chefe in {r.de for r in k.relacoes if r.tipo == "consulta"}:
        if (m := k.membro(chefe)).nucleo != "llm":
            aviso(m.no, f"{m.nome} decide com {'um SLM' if m.nucleo == 'slm' else 'regras'}: escolhe um colega só por pedido e entrega a resposta dele. Para juntar várias respostas, use um LLM ou a forma Sequência.")


def _caminhos(k: Contrato, p: Any, aviso: Callable[..., None]) -> None:
    for i, rs in p.segue.items():
        for r in rs:
            if id(r) in p.voltas and r.voltas is None:
                aviso(k.id if r.para == FIM else r.para, f"A volta de {k.membro(r.de).nome} para {k.membro(r.para).nome} não tem limite.", fio={"de": r.de, "para": r.para, "voltas": VOLTAS})
            if INICIO in (r.de, r.para) or FIM in (r.de, r.para):
                continue
            a, b = k.membro(r.de), k.membro(r.para)
            if "tudo" not in (a.devolve, b.recebe) and a.devolve != b.recebe:
                aviso(b.no, f"{a.nome} devolve {ENTREGAS[a.devolve]}, e {b.nome} espera {ENTREGAS[b.recebe]}.", params={"recebe": a.devolve})
            if r.se and r.se.op == "opcao" and a.nucleo != "slm":
                aviso(a.no, f"O caminho de {a.nome} depende da opção de um SLM, e ele não tem um SLM no núcleo.")
        com = [r for r in rs if r.se and r.se.op != "senao"]
        if com and not any(r.se is None or r.se.op == "senao" for r in rs):
            quem = k.id if i == INICIO else i
            aviso(quem, f"Se nenhuma condição valer depois de {'Pedido' if i == INICIO else k.membro(i).nome}, a equipe para ali. Acrescente um caminho “senão”.")
        if any(r.se and not r.se.valor.strip() and r.se.op != "senao" for r in rs):
            aviso(k.id if i == INICIO else i, "Há uma condição sem valor, e ela nunca vale.")


# ---------------------------------------------------------------- custo
def estimar(k: Contrato) -> dict[str, int]:
    """Chamadas a um LLM para um pedido: o comum e o máximo. SLM e regras não entram: respondem em milésimos de segundo."""
    p = plano(k)

    def um(i: str, vistos: frozenset[str] = frozenset()) -> tuple[int, int]:
        if i in vistos:
            return 0, 0
        m, v = k.membro(i), vistos | {i}
        eu = (2 if m.tem or p.consulta.get(i) else 1, m.passos) if m.nucleo == "llm" else (0, 0)
        cs, ps = [um(q, v) for q in p.consulta.get(i, [])], [um(q, v) for q in p.passa.get(i, [])]
        # Quem não é LLM consulta um só. Quem passa a conversa sai de cena depois da primeira chamada.
        comum = sum(c for c, _ in cs) if m.nucleo == "llm" else max((c for c, _ in cs), default=0)
        depois = max(ps, default=(0, 0))
        return (min(eu[0], 1) + depois[0] if ps else eu[0] + comum), eu[1] + sum(c for _, c in cs) + depois[1]

    andam = [r for rs in p.segue.values() for r in rs if r.para != FIM and id(r) not in p.voltas]
    quem = list(dict.fromkeys(r.para for r in andam))
    contas = [um(i) for i in quem]
    voltas = max((r.voltas or k.limites.passos for rs in p.segue.values() for r in rs if id(r) in p.voltas), default=0)
    teto = k.limites.passos * max((m.passos for m in k.membros if m.nucleo == "llm"), default=0)
    comum = sum(c for c, _ in contas)
    return {"comum": min(comum, teto) if teto else comum, "maximo": min(sum(m for _, m in contas) * (1 + voltas), teto), "agentes": len(p.alcanca)}
