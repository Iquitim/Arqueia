"""Os caminhos da equipe: quem trabalha depois de quem, com condições e voltas."""

import re

VOLTAS = 3  # quantas vezes um caminho pode voltar para trás, se o desenho não disser


def _numeros(texto):
    out = []
    for n in re.findall(r"(?<![\w.,])-?\d+(?:[.,]\d+)*(?!\w)", texto):
        if "," in n and "." in n:
            n = n.replace(".", "").replace(",", ".") if n.rfind(",") > n.rfind(".") else n.replace(",", "")
        elif "," in n:
            n = n.replace(",", ".") if n.count(",") == 1 else n.replace(",", "")
        elif n.count(".") > 1 or re.fullmatch(r"-?[1-9]\d{0,2}\.\d{3}", n):
            n = n.replace(".", "")
        out.append(float(n))
    return out


def vale(texto, condicao):
    """``condicao``: ("contem", "refazer"), ("igual", "ok"), ("maior", "10") ou ("menor", "10"). ``None`` vale sempre."""
    if condicao is None:
        return True
    op, valor = condicao
    t, q = " ".join(texto.lower().split()), " ".join(valor.lower().split())
    if op == "contem":
        return bool(q) and q in t
    ns, alvo = _numeros(texto), _numeros(valor)
    if op == "igual":
        return t == q or bool(ns and alvo and ns[0] == alvo[0])
    if op in ("maior", "menor") and ns and alvo:  # vale o primeiro número da resposta
        return ns[0] > alvo[0] if op == "maior" else ns[0] < alvo[0]
    return False


def abertos(texto, setas):
    """Os caminhos que a resposta abre. “senao” só vale quando nenhuma outra condição valeu."""
    com = [s for s in setas if s[2] and s[2][0] != "senao" and vale(texto, s[2])]
    return [s for s in setas if s[2] is None or s in com or (s[2][0] == "senao" and not com)]


class _Percurso:
    """Um pedido andando pelas setas. Cada agente espera por todos os caminhos que chegam a ele."""

    def __init__(self, setas, trabalhar):
        self.setas, self.trabalhar = setas, trabalhar
        self.voltam = self._que_voltam()
        self.abriu = {}  # seta → se a resposta abriu este caminho
        self.leva = {}  # seta → o que passa por ela
        self.gastas = {}  # seta que volta → quantas vezes já voltou
        self.de_volta = {}  # agente que recomeça → o que ele recebe
        self.ditos = {}  # agente → a última resposta dele
        self.fez = set()

    def _que_voltam(self):
        marca, voltam = {}, set()

        def ir(i):
            marca[i] = 1
            for k, s in enumerate(self.setas):
                if s[0] == i and marca.get(s[1]) == 1:
                    voltam.add(k)
                elif s[0] == i and s[1] not in marca:
                    ir(s[1])
            marca[i] = 2

        ir("inicio")
        return voltam

    def saem(self, quem):
        return [k for k, s in enumerate(self.setas) if s[0] == quem]

    def chegam(self, quem):
        return [k for k, s in enumerate(self.setas) if s[1] == quem and k not in self.voltam]

    def recomecar(self, k, falas):
        """Uma volta: quem vem depois do destino esquece o que fez, e o destino recebe o que motivou a volta."""
        destino = self.setas[k][1]
        self.gastas[k] = self.gastas.get(k, 0) + 1
        pilha, vistos = [destino], set()
        while pilha:
            if (quem := pilha.pop()) not in vistos:
                vistos.add(quem)
                for j in self.saem(quem):
                    if j not in self.voltam:
                        self.abriu.pop(j, None)
                        pilha.append(self.setas[j][1])
        self.fez -= vistos
        antes = [(f"{destino}, na volta anterior", self.ditos[destino])] if destino in self.ditos else []
        self.de_volta[destino] = [*antes, *falas]

    def sair(self, quem, texto, falas):
        podem = [k for k in self.saem(quem) if k not in self.voltam or self.gastas.get(k, 0) < (self.setas[k][3] or VOLTAS)]
        abrem = abertos(texto, [self.setas[k] for k in podem])
        for k in podem:
            if k in self.voltam and self.setas[k] in abrem:  # voltar vem antes de seguir
                self.recomecar(k, falas)
                return
        for k in self.saem(quem):
            if k not in self.voltam:
                self.abriu[k], self.leva[k] = k in podem and self.setas[k] in abrem, falas

    def prontos(self):
        for quem in dict.fromkeys(s[1] for s in self.setas):
            ks = self.chegam(quem)
            if quem != "fim" and quem not in self.fez and ks and (quem in self.de_volta or all(k in self.abriu for k in ks)):
                yield quem

    def vez(self, quem):
        self.fez.add(quem)
        abertas = [k for k in self.chegam(quem) if self.abriu.get(k)]
        if not abertas and quem not in self.de_volta:  # nenhum caminho levou até ele, e quem depende dele precisa saber
            for k in self.saem(quem):
                if k not in self.voltam:
                    self.abriu[k], self.leva[k] = False, []
            return
        falas = list(dict.fromkeys([f for k in abertas for f in self.leva[k]] + self.de_volta.pop(quem, [])))
        self.ditos[quem] = self.trabalhar(quem, falas)
        self.sair(quem, self.ditos[quem], [(quem, self.ditos[quem])])


def percorrer(setas, trabalhar, pedido):
    """Segue as setas (de, para, condição, voltas), do "inicio" ao "fim".

    ``trabalhar(agente, respostas)`` faz um agente trabalhar e devolve o texto. O resultado é a lista de quem respondeu à pessoa.
    """
    p = _Percurso(setas, trabalhar)
    p.sair("inicio", pedido, [])
    while lista := list(p.prontos()):
        for quem in lista:
            p.vez(quem)
    fim = [f for k in p.chegam("fim") if p.abriu.get(k) for f in p.leva[k]]
    return list(dict.fromkeys(fim)) or list(p.ditos.items())[-1:]
