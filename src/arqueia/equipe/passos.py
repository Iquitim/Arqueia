"""A máquina de passos: uma só para as quatro formas de equipe.

Cada passo é gravado ao começar e ao terminar, antes do próximo. Os limites são conferidos antes de cada um.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from typing import Any

from arqueia.equipe.caminhos import Caminhos, sem_repetir
from arqueia.equipe.contrato import FIM, Contrato, Membro
from arqueia.equipe.formas import Plano, plano
from arqueia.equipe.linha import Linha
from arqueia.equipe.repasse import Falas, juntar, sem_fonte
from arqueia.erros import ErroArqueia

JUNTOS = 4  # caminhos ao mesmo tempo. O modelo atende um por vez: a fila dele é de quem o chama
FUNDO = 6  # um consulta outro, que consulta outro


class Parou(Exception):
    """A pessoa pediu para parar."""


class Limite(Exception):
    """Um dos limites da equipe chegou. ``args[0]`` diz qual."""


class Falhou(Exception):
    """Um agente falhou, e a regra da equipe é parar."""


@dataclass
class Vez:
    """Tudo o que um agente recebe para fazer a sua parte."""

    membro: Membro
    pedido: str  # o da pessoa, sem mudar uma letra
    pergunta: str = ""
    quem: str = ""  # quem perguntou ou passou a conversa
    recebidos: Falas = field(default_factory=list)
    consulta: list[Membro] = field(default_factory=list)
    passa: list[Membro] = field(default_factory=list)
    fala: bool = False  # é com ele que a pessoa conversa: lê também o que veio antes
    usar: str | None = None  # a opção que a pessoa escolheu por ele
    perguntar: Callable[[str, str], str] = lambda *_: ""
    cancelou: Callable[[], bool] = lambda: False
    gastar: Callable[[int, int], None] = lambda *_: None
    esperou: Callable[[float], None] = lambda _: None  # o tempo de a pessoa responder não conta no limite
    anotar: Callable[[dict[str, Any]], None] = lambda _: None


@dataclass
class Volta:
    texto: str
    soube: bool = True
    passou: str | None = None  # o agente que assume a conversa
    motivo: str = ""
    decidiu: str = ""
    modelo: str = ""
    fontes: list[str] | None = None  # ``None``: a resposta já veio de uma ferramenta, sem ninguém reescrever
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Fim:
    r: int
    texto: str = ""
    estado: str = "pronto"  # pronto, limite, falhou
    onde: str = ""
    faltou: list[str] = field(default_factory=list)
    com: str = ""  # com quem a pessoa fica falando
    passo: int | None = None  # o passo que deu a resposta
    passos: int = 0
    tokens: list[int] = field(default_factory=lambda: [0, 0])
    sem_fonte: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class _Saiu:
    texto: str
    falas: Falas
    passo: int
    membro: Membro
    decidiu: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
    sem_fonte: list[str] = field(default_factory=list)
    passou: str | None = None
    motivo: str = ""


class Corrida:
    """Um pedido atravessando a equipe."""

    def __init__(self, k: Contrato, rodar: Callable[[Vez], Volta], linha: Linha, cancelou: Callable[[], bool] = lambda: False, relogio: Callable[[], float] = time.monotonic) -> None:
        self.k, self.rodar, self.linha, self._cancelou, self.relogio = k, rodar, linha, cancelou, relogio
        self.p: Plano = plano(k)
        self.trava = threading.Lock()
        self.fim = Fim(linha.proxima())
        self.inicio, self.parado = relogio(), 0.0
        self.pedido = self.erro = ""
        self.prontos: dict[tuple[str, str], deque[dict[str, Any]]] = {}
        self.ultima: _Saiu | None = None

    # ------------------------------------------------------------ limites
    def cancelou(self) -> bool:
        return self._cancelou() or self._tempo()

    def _tempo(self) -> bool:
        return self.relogio() - self.inicio - self.parado > self.k.limites.minutos * 60

    def _esperou(self, s: float) -> None:
        with self.trava:
            self.parado += s

    def _gastar(self, leu: int, escreveu: int) -> None:
        with self.trava:
            self.fim.tokens[0] += leu
            self.fim.tokens[1] += escreveu
        self._conferir()

    def _conferir(self) -> None:
        if self._cancelou():
            raise Parou
        l = self.k.limites
        if self._tempo():
            raise Limite(f"o limite de {l.minutos} {'minuto' if l.minutos == 1 else 'minutos'}")
        if sum(self.fim.tokens) > l.tokens:
            raise Limite(f"o limite de {l.tokens} tokens")

    # ------------------------------------------------------------ um passo
    def _passo(self, m: Membro, como: str, quem: str = "", pai: int | None = None, fundo: int = 0, **x: Any) -> _Saiu:
        """Um agente trabalha uma vez. Levanta ``ErroArqueia`` quando ele falha."""
        self._conferir()
        with self.trava:
            if self.fim.passos >= self.k.limites.passos:
                raise Limite(f"o limite de {self.k.limites.passos} passos")
            self.fim.passos += 1
            self.fim.onde = m.nome
        recebidos: Falas = x.get("recebidos", [])
        i = self.linha.novo(r=self.fim.r, membro=m.id, no=m.no, nome=m.nome, como=como, quem=quem, pai=pai, pedido=self.pedido, pergunta=x.get("pergunta", ""), recebeu=recebidos, estado="fazendo", dentro=[], tokens=[0, 0])
        dentro: list[dict[str, Any]] = []
        gasto = [0, 0]
        t0, t1 = self.relogio(), self.parado

        def anotar(q: dict[str, Any]) -> None:
            dentro.append(q)
            self.linha.mudar(i, dentro=dentro)

        def gastar(leu: int, escreveu: int) -> None:
            gasto[0] += leu
            gasto[1] += escreveu
            self._gastar(leu, escreveu)

        def acabar(estado: str, **y: Any) -> None:
            self.linha.mudar(i, estado=estado, tokens=gasto, ms=max(0, round(1000 * (self.relogio() - t0 - (self.parado - t1)))), **y)

        consulta = [self.k.membro(q) for q in self.p.consulta.get(m.id, [])] if fundo < FUNDO else []
        disseram: list[str] = []

        def perguntar(q: str, pergunta: str) -> str:
            if q not in {c.id for c in consulta}:
                raise ErroArqueia("Este agente não faz parte da equipe.")
            s = self._tentar(self.k.membro(q), "consulta", m.nome, i, fundo + 1, pergunta=pergunta[:4000])
            if s is None:
                raise ErroArqueia(f"{self.k.membro(q).nome} não conseguiu responder.")
            disseram.append(s.texto)
            return s.texto

        vez = Vez(
            m, self.pedido, x.get("pergunta", ""), quem, recebidos, consulta, [self.k.membro(q) for q in self.p.passa.get(m.id, [])],
            x.get("fala", False), x.get("usar"), perguntar, self.cancelou, gastar, self._esperou, anotar,
        )
        try:
            v = self._ja_feito(m.id, x.get("pergunta", "")) or self.rodar(vez)
        except (Parou, Limite) as e:
            acabar("parou", erro=str(e))
            if isinstance(e, Parou) and self._tempo() and not self._cancelou():  # o relógio interrompeu o modelo, e não a pessoa
                raise Limite(f"o limite de {self.k.limites.minutos} minutos") from e
            raise
        except ErroArqueia as e:
            acabar("falhou", erro=e.mensagem)
            raise
        except Exception as e:
            acabar("falhou", erro="Algo deu errado aqui dentro.", detalhe=repr(e))
            raise ErroArqueia(f"{m.nome} parou por um erro.", repr(e)) from e
        soltos = [] if v.fontes is None or v.passou else sem_fonte(v.texto, [self.pedido, m.tarefa, *v.fontes, *disseram, *(t for _, t in recebidos)])
        acabar("pronto" if v.soube else "nao_soube", devolveu=v.texto, decidiu=v.decidiu, modelo=v.modelo, sem_fonte=soltos, soube=v.soube, usou_colega=v.fontes is not None, extra=v.extra,
               **({"passou": v.passou, "motivo": v.motivo} if v.passou else {}), **({"reusado": True} if v.extra.get("reusado") else {}))
        if v.passou and v.passou not in self.p.passa.get(m.id, []):
            raise ErroArqueia(f"{m.nome} tentou passar a conversa para quem não está ligado a ele.")
        if not v.soube and not v.passou:
            self._falta(m)
        # Um SLM ou regras não reescrevem o que receberam: isso segue junto com a parte deles.
        falas = [(m.nome, v.texto)] if v.fontes is not None else [*recebidos, (m.nome, v.texto)]
        return _Saiu(v.texto, falas, i, m, v.decidiu, v.extra, soltos, v.passou, v.motivo)

    def _falta(self, m: Membro) -> None:
        with self.trava:
            if m.nome not in self.fim.faltou:
                self.fim.faltou.append(m.nome)

    def _tentar(self, m: Membro, como: str, quem: str = "", pai: int | None = None, fundo: int = 0, **x: Any) -> _Saiu | None:
        """Cumpre a regra da equipe para falhas. ``None``: seguiu sem ele."""
        for vez in range(2 if self.k.falha == "tentar" else 1):
            try:
                s = self._passo(m, como if not vez else "de novo", quem, pai, fundo, **x)
                break
            except ErroArqueia as e:
                erro = e
        else:
            s = None
        if s:
            return self._tentar(self.k.membro(s.passou), "passa", m.nome, pai, fundo, pergunta=s.motivo, fala=True, recebidos=x.get("recebidos", [])) if s.passou else s
        if self.k.falha == "parar":
            raise Falhou(f"{m.nome} falhou: {erro.mensagem}") from erro
        self._falta(m)
        self.erro = f"{m.nome}: {erro.mensagem}"
        return None

    # ------------------------------------------------------------ rodar de novo de um ponto
    def _ja_feito(self, membro: str, pergunta: str) -> Volta | None:
        with self.trava:
            fila = self.prontos.get((membro, pergunta))
            p = fila.popleft() if fila else None
        if p is None:
            return None
        return Volta(p["devolveu"], p["soube"], p.get("passou"), p.get("motivo", ""), p["decidiu"], p["modelo"], [p["devolveu"]] if p["usou_colega"] else None, {**p.get("extra", {}), "reusado": True})

    def _aproveitar(self, r: int, ate: int) -> str:
        """Guarda as respostas dos passos anteriores a ``ate``. Quem ainda não tinha terminado quando ele começou trabalha de novo."""
        ps = {p["i"]: p for p in self.linha.corrida(r)}
        if ate not in ps:
            raise ErroArqueia("Este passo não está mais na linha do tempo.")
        acima, a = {ate}, ps[ate]["pai"]
        while a is not None and a in ps:
            acima.add(a)
            a = ps[a]["pai"]
        for i in sorted(ps):
            if i < ate and i not in acima and ps[i]["estado"] in ("pronto", "nao_soube"):
                self.prontos.setdefault((ps[i]["membro"], ps[i]["pergunta"]), deque()).append(ps[i])
        return str(ps[ate]["pedido"])

    # ------------------------------------------------------------ a equipe inteira
    def correr(self, pedido: str = "", ativo: str | None = None, usar: str | None = None, de: tuple[int, int] | None = None) -> Fim:
        """``ativo``: quem já assumiu a conversa antes. ``de``: (corrida, passo) para rodar de novo dali."""
        self.pedido = self._aproveitar(*de) if de else pedido
        f = self.fim
        try:
            s = self._fluir(ativo, usar)
            if s is None:
                f.estado, f.texto = "falhou", "Ninguém da equipe conseguiu responder." + (f" {self.erro}" if self.erro else "")
            else:
                f.texto, f.passo, f.com, f.sem_fonte = juntar(s.falas), s.passo, s.membro.id, s.sem_fonte
                f.extra = s.extra if s.falas and len(s.falas) == 1 else {}
        except Limite as e:
            f.estado = "limite"
            f.texto = f"Parei em {f.onde}: a equipe chegou a{e}." + self._ate_aqui()
        except Falhou as e:
            f.estado = "falhou"
            f.texto = f"{e}{self._ate_aqui()}"
        return f

    def _ate_aqui(self) -> str:
        return f"\n\nO que já havia:\n\n{juntar(self.ultima.falas)}" if self.ultima else ""

    def _fluir(self, ativo: str | None, usar: str | None) -> _Saiu | None:
        """Cada agente espera por todos os caminhos que chegam a ele. Os que não dependem um do outro trabalham juntos."""
        if ativo and self.p.passa and ativo in self.p.alcanca:  # a conversa já foi passada: começa por quem a recebeu
            return self._tentar(self.k.membro(ativo), "inicio", fala=True, usar=usar)
        c, saiu = Caminhos(self.p, self.pedido), {}
        with ThreadPoolExecutor(JUNTOS, thread_name_prefix="equipe") as juntos:
            while agora := c.proximos():
                comeca = not c.disse

                def um(i: str, comeca: bool = comeca) -> _Saiu | None:
                    return self._tentar(self.k.membro(i), "inicio" if comeca else "depois", recebidos=c.recebe(i), fala=comeca, usar=usar if comeca else None)

                for i, s in zip(agora, self._juntos(juntos, um, agora), strict=True):
                    if s and i in self.p.passa and all(r.para == FIM for r in self.p.segue.get(i, [])):
                        return s  # quem ficou com a conversa responde à pessoa
                    falas = s.falas if s else c.recebe(i)
                    if s:
                        saiu[i] = self.ultima = s
                        c.disse[i] = (s.membro.nome, s.texto)
                    c.sair(i, s.texto if s else "", falas, s.decidiu if s else "")
        return self._final(c, saiu)

    @staticmethod
    def _juntos(pool: ThreadPoolExecutor, um: Callable[[str], _Saiu | None], quem: list[str]) -> list[_Saiu | None]:
        if len(quem) == 1:
            return [um(quem[0])]
        fs = [pool.submit(um, i) for i in quem]
        for f in fs:
            f.exception()  # espera todos: um erro não deixa outro trabalhando sozinho
        return [f.result() for f in fs]

    def _final(self, c: Caminhos, saiu: dict[str, _Saiu]) -> _Saiu | None:
        chegam, u = [r for r in self.p.chegam(FIM) if c.abriu.get(id(r))], self.ultima
        if u is None:
            return None
        if not chegam:  # nenhum caminho levou à resposta: diz onde parou, com o que havia
            self.fim.estado = "limite"
            porque = f"já voltou {c.gastas} {'vez' if c.gastas == 1 else 'vezes'}, que é o limite" if c.gastas else "nenhuma condição dali levou à resposta"
            return replace(u, falas=[*u.falas[:-1], (u.falas[-1][0], f"{u.falas[-1][1]}\n\n(O caminho parou em {u.membro.nome}: {porque}.)")])
        deram = [saiu[r.de] for r in chegam if r.de in saiu]
        falas = sem_repetir([q for r in chegam for q in c.leva[id(r)]])
        return replace(deram[-1] if deram else u, falas=falas, sem_fonte=[n for s in deram for n in s.sem_fonte]) if falas else None
