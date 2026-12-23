"""O que todo tradutor recebe e o que ele devolve. Nenhum framework é citado aqui."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from arqueia.equipe.contrato import FIM, INICIO, Relacao
from arqueia.frameworks.importar.lido import Leitura
from arqueia.frameworks.mapa import Folha

Nivel = Literal["igual", "parecido", "nao"]


@dataclass
class Nota:
    """O que muda ao sair daqui, dito antes de gerar (RF-1105)."""

    nivel: Nivel
    assunto: str
    texto: str
    blocos: list[str] = field(default_factory=list)

    def ver(self) -> dict[str, Any]:
        return {"nivel": self.nivel, "assunto": self.assunto, "texto": self.texto, "blocos": self.blocos}


@dataclass
class Param:
    nome: str
    tipo: str  # como se escreve em Python
    padrao: str | None = None  # ``None``: é obrigatório
    como: str = ""


@dataclass
class Funcao:
    """Uma ferramenta: vira uma função comum em ``ferramentas.py``, igual para todos os frameworks."""

    nome: str
    no: str
    rotulo: str
    como: str
    params: list[Param]
    corpo: list[str]
    usa: tuple[str, ...] = ()  # os módulos do projeto de que ela precisa


@dataclass
class Llm:
    no: str
    var: str
    ambiente: str  # a variável do .env que diz qual modelo usar
    modelo: str = ""  # como ele se chama no Ollama; vazio quando a pessoa ainda precisa escolher
    rotulo: str = ""


@dataclass
class Agente:
    id: str
    no: str
    var: str
    nome: str
    instrucoes: str
    llm: str
    funcao: str = ""
    quando: str = ""
    tarefa: str = ""
    passos: int = 6
    ferramentas: list[str] = field(default_factory=list)
    limite_em: str = ""  # o bloco que guarda o limite de passos

    @property
    def blocos(self) -> tuple[str, ...]:
        return (self.no, self.id)

    @property
    def descricao(self) -> str:
        """Como os colegas ficam sabendo do que ele cuida."""
        return " ".join(q for q in (self.funcao, f"Chame quando: {self.quando}." if self.quando else "") if q).replace("..", ".") or f"{self.nome}, um colega de equipe."


@dataclass
class Desenho:
    no: str
    nome: str
    forma: str  # supervisor, passagem, sequencia, grafo ou sozinho
    agentes: list[Agente]
    relacoes: list[Relacao]
    funcoes: list[Funcao]
    llms: list[Llm]
    notas: list[Nota] = field(default_factory=list)
    modelos: dict[str, tuple[str, dict[str, Any], str]] = field(default_factory=dict)  # pasta → bloco, ficha e prompt de sistema
    dados: dict[str, str] = field(default_factory=dict)
    origem: dict[str, str] = field(default_factory=dict)  # bloco → a cópia da tabela dele, em dados/
    trazidos: dict[str, str] = field(default_factory=dict)  # módulo → código de fora que a pessoa ligou
    na_arqueia: bool = False

    def agente(self, i: str) -> Agente:
        return next(a for a in self.agentes if a.id == i)

    def de(self, i: str, tipo: str) -> list[Agente]:
        return [self.agente(r.para) for r in self.relacoes if r.de == i and r.tipo == tipo and r.para != FIM]

    @property
    def fluxo(self) -> list[Relacao]:
        return [r for r in self.relacoes if r.tipo == "depois"]

    @property
    def entrada(self) -> list[Agente]:
        return self.de(INICIO, "depois")

    @property
    def fila(self) -> list[Agente] | None:
        """Os agentes na ordem, quando é uma linha só, sem condições nem voltas."""
        por: dict[str, list[Relacao]] = {}
        for r in self.fluxo:
            por.setdefault(r.de, []).append(r)
        out: list[Agente] = []
        i = INICIO
        while i != FIM:
            rs = por.get(i, [])
            if len(rs) != 1 or rs[0].se or any(a.id == rs[0].para for a in out):
                return None
            i = rs[0].para
            if i != FIM:
                out.append(self.agente(i))
        return out if len(self.fluxo) == len(out) + 1 else None

    @property
    def voltam(self) -> set[int]:
        """Os caminhos que voltam para trás, por ``id``. Têm limite."""
        marca: dict[str, int] = {}
        out: set[int] = set()

        def ir(i: str) -> None:
            marca[i] = 1
            for r in self.fluxo:
                if r.de == i and marca.get(r.para) == 1:
                    out.add(id(r))
                elif r.de == i and r.para not in marca:
                    ir(r.para)
            marca[i] = 2

        ir(INICIO)
        return out

    @property
    def passam(self) -> bool:
        return any(r.tipo == "passa" for r in self.relacoes)

    @property
    def em_ordem(self) -> list[Agente]:
        """Quem é consultado vem antes de quem consulta."""
        out: list[Agente] = []

        def ir(a: Agente, vindo: tuple[str, ...] = ()) -> None:
            if a in out or a.id in vindo:
                return
            for q in self.de(a.id, "consulta"):
                ir(q, (*vindo, a.id))
            out.append(a)

        for a in self.agentes:
            ir(a)
        return out


@dataclass
class Projeto:
    arquivos: dict[str, str | bytes]
    mapa: dict[str, list[list[str]]]  # arquivo → por linha, os blocos
    notas: list[Nota]


class Tradutor:
    """Escreve ``equipe.py`` no jeito de um framework. As funções que faltam aqui são as que cada um precisa dizer."""

    id = ""
    nome = ""
    site = ""
    licenca = ""
    modulo = ""  # o que importar para saber se a instalação abre
    ocupa = 0  # em bytes, medido por nós depois de instalado
    pacotes: tuple[str, ...] = ()  # o que pedir, com a versão
    # O que desliga a telemetria. Vai no projeto gerado e no ambiente de "Rodar aqui" (RF-1125).
    ambiente: dict[str, str] = {}
    palavras: dict[str, str] = {}  # como a Arqueia diz → como ele diz
    ideia = ""  # em uma frase, como ele pensa uma equipe
    formas: dict[str, tuple[Nivel, str]] = {}
    leitura: Leitura  # como reconhecer, em um projeto pronto, o que este framework escreve

    def escrever(self, d: Desenho, f: Folha) -> None:
        raise NotImplementedError

    def notas(self, d: Desenho) -> list[Nota]:
        nivel, texto = self.formas.get(d.forma, ("igual", ""))
        return [Nota(nivel, "Como a equipe trabalha", texto, [d.no])] if texto else []
