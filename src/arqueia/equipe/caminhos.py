"""Quais caminhos já se abriram, quem espera por quem e o que cada um leva. Só contas: não roda ninguém."""

from __future__ import annotations

from arqueia.equipe.contrato import FIM, INICIO
from arqueia.equipe.formas import Plano, abertos
from arqueia.equipe.repasse import Falas


def sem_repetir(falas: Falas) -> Falas:
    return list(dict.fromkeys((q, t) for q, t in falas))


class Caminhos:
    def __init__(self, p: Plano, pedido: str) -> None:
        self.p = p
        self.abriu: dict[int, bool] = {}  # fio → abriu ou não. Quem não está aqui ainda não se sabe
        self.leva: dict[int, Falas] = {}
        self.fez: set[str] = set()
        self.voltou: dict[int, int] = {}
        self.gastas = 0  # quantas vezes voltou o fio que chegou ao limite
        self.com_volta: dict[str, Falas] = {}  # quem trabalha de novo, e o que recebe além do de antes
        self.disse: dict[str, tuple[str, str]] = {}  # membro → (nome, o que respondeu por último)
        self.vez: list[str] = []
        rs = p.segue.get(INICIO, [])
        for r in rs:
            self.abriu[id(r)], self.leva[id(r)] = r in abertos(rs, pedido), []

    def chegou(self, i: str) -> bool:
        return i in self.com_volta or any(self.abriu.get(id(r)) for r in self.p.chegam(i))

    def recebe(self, i: str) -> Falas:
        return sem_repetir([q for r in self.p.chegam(i) if self.abriu.get(id(r)) for q in self.leva[id(r)]] + self.com_volta.get(i, []))

    def proximos(self) -> list[str]:
        """Quem já pode trabalhar. Quem não foi alcançado por nenhum caminho sai de cena, e quem depende só dele também."""
        while True:
            prontos = list(dict.fromkeys(r.para for rs in self.p.segue.values() for r in rs if r.para not in self.fez and (c := self.p.chegam(r.para)) and all(id(q) in self.abriu for q in c)))
            self.vez = [*self.vez, *(i for i in prontos if i not in self.vez)]
            mortos = [i for i in self.vez if i != FIM and not self.chegou(i)]
            if not mortos:
                agora, self.vez = [i for i in self.vez if i != FIM], []
                return agora
            for i in mortos:
                self.vez.remove(i)
                self.fez.add(i)
                self._fechar(i)

    def _fechar(self, i: str) -> None:
        for r in self.p.segue.get(i, []):
            if id(r) not in self.p.voltas:
                self.abriu[id(r)], self.leva[id(r)] = False, []

    def sair(self, i: str, texto: str, falas: Falas, decidiu: str = "") -> None:
        """``i`` terminou: decide os caminhos que saem dele. Uma volta aberta vem antes dos outros."""
        self.fez.add(i)
        self.com_volta.pop(i, None)
        rs = self.p.segue.get(i, [])
        livres = [r for r in rs if id(r) not in self.p.voltas or r.voltas is None or self.voltou.get(id(r), 0) < r.voltas]
        ab = abertos(livres, texto, decidiu)
        if volta := next((r for r in ab if id(r) in self.p.voltas), None):
            self.voltou[id(volta)] = self.voltou.get(id(volta), 0) + 1
            self._reabrir(volta.para)
            quem = self.disse.get(volta.para)
            self.com_volta[volta.para] = [*([(f"{quem[0]}, na volta anterior", quem[1])] if quem else []), *falas]
            self.vez.append(volta.para)
            return
        self.gastas = max((self.voltou[id(r)] for r in rs if r not in livres), default=self.gastas)
        for r in rs:
            if id(r) not in self.p.voltas:
                self.abriu[id(r)], self.leva[id(r)] = r in ab, falas

    def _reabrir(self, alvo: str) -> None:
        """Tudo o que vem depois do alvo é refeito."""
        pilha, vistos = [alvo], set()
        while pilha:
            if (a := pilha.pop()) in vistos:
                continue
            vistos.add(a)
            for r in self.p.segue.get(a, []):
                if id(r) not in self.p.voltas:
                    self.abriu.pop(id(r), None)
                    pilha.append(r.para)
        self.fez -= vistos
