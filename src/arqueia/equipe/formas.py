"""O que cada forma de equipe permite, dito de um jeito só para a máquina de passos."""

from __future__ import annotations

from dataclasses import dataclass, field

from arqueia.equipe.contrato import FIM, INICIO, Condicao, Contrato, Relacao
from arqueia.equipe.repasse import numeros, valor


@dataclass
class Plano:
    segue: dict[str, list[Relacao]] = field(default_factory=dict)  # quem vem depois de cada um
    consulta: dict[str, list[str]] = field(default_factory=dict)
    passa: dict[str, list[str]] = field(default_factory=dict)
    voltas: set[int] = field(default_factory=set)  # os fios que voltam para trás, por ``id``
    alcanca: set[str] = field(default_factory=set)  # quem pode trabalhar em algum pedido

    def chegam(self, i: str) -> list[Relacao]:
        """Os fios que levam a ``i``, sem os que voltam: por estes ele espera."""
        return [r for rs in self.segue.values() for r in rs if r.para == i and id(r) not in self.voltas]


def plano(k: Contrato) -> Plano:
    p = Plano()
    for r in k.relacoes:
        if r.tipo == "depois":
            p.segue.setdefault(r.de, []).append(r)
        else:
            (p.consulta if r.tipo == "consulta" else p.passa).setdefault(r.de, []).append(r.para)
    marca: dict[str, int] = {}

    def ir(i: str) -> None:
        marca[i] = 1
        for r in p.segue.get(i, []):
            if marca.get(r.para) == 1:
                p.voltas.add(id(r))
            elif r.para not in marca:
                ir(r.para)
        marca[i] = 2

    ir(INICIO)
    pilha = [i for i in marca if i not in (INICIO, FIM)]
    while pilha:
        if (a := pilha.pop()) not in p.alcanca:
            p.alcanca.add(a)
            pilha += [*p.consulta.get(a, []), *p.passa.get(a, []), *(r.para for r in p.segue.get(a, []) if r.para != FIM)]
    return p


def vale(c: Condicao | None, texto: str, decidiu: str = "") -> bool:
    """``senao`` depende dos outros caminhos, e quem chama decide."""
    if c is None:
        return True
    t, q = " ".join(texto.lower().split()), " ".join(c.valor.lower().split())
    if c.op == "contem":
        return bool(q) and q in t
    if c.op == "opcao":
        return bool(q) and q == " ".join(decidiu.lower().split())
    ns, alvo = numeros(texto), numeros(c.valor)
    if c.op == "igual":
        return t == q or bool(alvo and ns and valor(ns[0]) == valor(alvo[0]))
    if c.op in ("maior", "menor") and ns and alvo:  # vale o primeiro número da resposta
        a, b = valor(ns[0]), valor(alvo[0])
        return a > b if c.op == "maior" else a < b
    return False


def abertos(rs: list[Relacao], texto: str, decidiu: str = "") -> list[Relacao]:
    """Os caminhos que a resposta abre. “Senão” só vale quando nenhum outro com condição valeu."""
    com = [r for r in rs if r.se and r.se.op != "senao" and vale(r.se, texto, decidiu)]
    return [r for r in rs if r.se is None or r in com or (r.se.op == "senao" and not com)]
