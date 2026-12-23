"""Reúne os serviços que a interface usa."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from arqueia.abertos.ajuste import Ajustes
from arqueia.abertos.dados import Dados
from arqueia.abertos.modelos import Abertos
from arqueia.agente.conversa import Agente, Aprovacoes
from arqueia.armazenamento.projetos import Deposito
from arqueia.config import Pastas
from arqueia.dominio.grafo import Grafo
from arqueia.servico.avaliacoes import Avaliacoes
from arqueia.servico.fluxo import Fluxo
from arqueia.servico.modelos import Modelos


class Janela(Protocol):
    def onde_salvar(self, nome: str, pasta: str) -> Path | None: ...
    def qual_abrir(self) -> Path | None: ...
    def qual_gguf(self) -> Path | None: ...
    def qual_pasta(self) -> Path | None: ...
    def zoom(self, fator: float) -> None: ...
    def chamar(self) -> None: ...


class Laboratorio:
    def __init__(self, pastas: Pastas) -> None:
        self.pastas = pastas
        self.janela: Janela | None = None  # o programa põe aqui as caixas do Windows
        self.pedidos: list[Path] = []  # arquivos que o Windows pediu para abrir
        self.aberto: str | None = None
        self.abas: list[str] = []  # os projetos abertos na tela, para perguntar por todos ao fechar
        self.ao_fechar: list[Callable[[], None]] = []
        self.dep = Deposito(pastas.projetos)
        self.modelos = Modelos(self.dep, pastas.pontos)
        self.abertos, self.dados_abertos = Abertos(pastas), Dados()
        self.ajustes = Ajustes(self.abertos)
        self.fluxo = Fluxo(self.modelos, self.abertos.nome)
        self.avaliacoes = Avaliacoes(self.dep)
        self.agente = Agente(self.fluxo, self.avaliacoes, Aprovacoes(pastas.raiz / "aprovacoes.json"), self._mudar_no, self.abertos)

    def grafo(self, pid: str) -> Grafo:
        return self.dep.grafo(pid)

    def _mudar_no(self, pid: str, nid: str, x: dict[str, Any]) -> None:
        with self.dep.trava:
            g = self.dep.grafo(pid)
            g.no(nid).params.update(x)
            self.dep.gravar_grafo(pid, g)

    def excluir(self, pid: str) -> None:
        self.modelos.esquecer(pid)
        self.agente.esquecer(pid)
        self.fluxo.saidas.pop(pid, None)
        self.dep.excluir(pid)

    def fechar(self) -> None:
        for f in self.ao_fechar:
            f()
        self.modelos.fila.fechar()
        self.ajustes.fechar()
        self.abertos.fechar()
