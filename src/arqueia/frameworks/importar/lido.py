"""O que se entendeu de um projeto, sem nada de framework: é daqui que sai o desenho."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

INICIO, FIM = "inicio", "fim"


@dataclass(frozen=True)
class Regra:
    """Uma construção que junta agentes. ``jeito``: sequencia, junto, talvez, um_de, ciclo, chefe, passagem ou tarefas."""

    jeito: str
    onde: tuple[str, ...]  # o argumento com os agentes
    posicoes: tuple[str, ...] = ()
    chefe: str = ""  # o argumento com quem comanda
    primeiro: str = ""  # o argumento com quem recebe o pedido


@dataclass(frozen=True)
class Leitura:
    """Como um framework escreve as mesmas ideias. Cada tradutor traz a sua."""

    importa: tuple[str, ...]  # as bibliotecas que o denunciam
    agentes: dict[str, tuple[str, ...]]  # quem cria um agente → como se chamam os argumentos sem nome
    nome: tuple[str, ...] = ("name",)
    prompt: tuple[str, ...] = ("instructions",)
    funcao: tuple[str, ...] = ("description",)
    modelo: tuple[str, ...] = ("model",)
    ferramentas: tuple[str, ...] = ("tools",)
    passos: tuple[str, ...] = ()
    consulta: tuple[str, ...] = ()  # argumentos com agentes que ele chama
    passa: tuple[str, ...] = ()  # argumentos com agentes a quem ele entrega a conversa
    mcp: tuple[str, ...] = ("mcp_servers",)
    equipes: dict[str, Regra] = field(default_factory=dict)
    grafos: tuple[str, ...] = ()  # quem cria um grafo montado nó a nó
    vira_ferramenta: tuple[str, ...] = ("as_tool", "AgentTool")  # quem transforma um agente em ferramenta
    tarefa: tuple[str, ...] = ()  # quem cria uma tarefa entregue a um agente
    yaml: dict[str, str] = field(default_factory=dict)  # atributos de classe que apontam para um YAML → onde ele fica


@dataclass
class Trecho:
    """Código que não virou desenho, com o motivo. Vira um bloco, à vista (RF-1133)."""

    nome: str
    arquivo: str
    linha: int
    codigo: str
    motivo: str
    como: str = ""
    funcao: str = ""  # a função que o agente chama; vazio quando não há uma que rode sozinha
    parametros: list[list[Any]] = field(default_factory=list)  # nome, tipo, se é obrigatório, explicação

    def ver(self) -> dict[str, Any]:
        return {"nome": self.nome, "arquivo": self.arquivo, "linha": self.linha, "codigo": self.codigo, "motivo": self.motivo, "roda": bool(self.funcao)}


@dataclass
class Pronto:
    """Uma ferramenta que a Arqueia sabe desenhar: ``tipo`` do bloco e os ajustes."""

    nome: str
    tipo: str  # mcp, tabela, memoria, conhecimento ou modelo
    params: dict[str, Any] = field(default_factory=dict)
    arquivo: str = ""  # de onde vêm os dados, dentro do projeto lido


@dataclass(eq=False)
class AgenteLido:
    chave: str
    nome: str
    arquivo: str = ""
    linha: int = 0
    prompt: str = ""
    funcao: str = ""
    quando: str = ""
    modelo: str = ""
    passos: int = 0
    trechos: list[Trecho] = field(default_factory=list)
    prontos: list[Pronto] = field(default_factory=list)
    consulta: list[str] = field(default_factory=list)  # chaves
    passa: list[str] = field(default_factory=list)
    faltou: list[str] = field(default_factory=list)  # o que não deu para ler, em uma frase


@dataclass
class Caminho:
    de: str
    para: str
    tipo: str = "depois"
    se: dict[str, str] | None = None
    voltas: int | None = None


@dataclass
class Parte:
    """Um pedaço de equipe: por onde se entra, por onde se sai e o que há no meio."""

    entram: list[str] = field(default_factory=list)
    saem: list[str] = field(default_factory=list)
    agentes: list[str] = field(default_factory=list)
    caminhos: list[Caminho] = field(default_factory=list)
    tarefas: dict[str, str] = field(default_factory=dict)
    faltou: list[str] = field(default_factory=list)
    trechos: list[Trecho] = field(default_factory=list)
    forma: str = ""

    def junta(self, p: Parte) -> None:
        self.agentes += [a for a in p.agentes if a not in self.agentes]
        self.caminhos += p.caminhos
        self.tarefas |= p.tarefas
        self.faltou += [f for f in p.faltou if f not in self.faltou]
        self.trechos += p.trechos


@dataclass
class EquipeLida:
    nome: str
    forma: str
    agentes: list[str]  # na ordem em que recebem o pedido
    caminhos: list[Caminho] = field(default_factory=list)
    tarefas: dict[str, str] = field(default_factory=dict)
    faltou: list[str] = field(default_factory=list)
    trechos: list[Trecho] = field(default_factory=list)
    limites: dict[str, Any] = field(default_factory=dict)


@dataclass
class Lido:
    framework: str = ""  # o nome para mostrar
    id: str = ""
    nome: str = ""
    agentes: list[AgenteLido] = field(default_factory=list)
    equipes: list[EquipeLida] = field(default_factory=list)
    trechos: list[Trecho] = field(default_factory=list)  # o que não pertence a nenhum agente
    avisos: list[str] = field(default_factory=list)
    segredos: list[dict[str, Any]] = field(default_factory=list)
    arquivos: int = 0

    def agente(self, chave: str) -> AgenteLido:
        return next(a for a in self.agentes if a.chave == chave)
