"""Fila de treinos. Um por vez, cada um em seu processo, com pausa, continuação e queda tratada."""

from __future__ import annotations

import multiprocessing as mp
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from arqueia.erros import ErroArqueia
from arqueia.execucao.trabalhador import rodar
from arqueia.familias.midia.pedacos import mostrar_escritos

Chave = tuple[str, str]  # projeto e cápsula


class Trabalho:
    def __init__(self, cfg: dict[str, Any], concluir: Callable[[Path], int]) -> None:
        self.cfg, self.concluir = cfg, concluir
        ctx = mp.get_context("spawn")
        self.parar = ctx.Event()
        self.canal, self._envia = ctx.Pipe(duplex=False)
        self.processo = ctx.Process(target=rodar, args=(cfg, self._envia, self.parar), daemon=True)
        self.trava = threading.Lock()
        self.estado: dict[str, Any] = {"estado": "na fila", "passo": 0, "total": int(cfg["params"]["passos"]), "curva_estudo": [], "curva_prova": [], "escritos": [], "segundos": 0.0, "assinatura": cfg["assinatura"]}
        self.descartar = False

    def ver(self, desde: int = 0) -> dict[str, Any]:
        """``desde``: último passo que a tela já tem, para mandar só o que falta da curva."""
        with self.trava:
            e = dict(self.estado)
            e["curva_estudo"] = [p for p in e["curva_estudo"][-min(len(e["curva_estudo"]), 4000) :] if p[0] > desde]
            e["curva_prova"], e["escritos"] = list(e["curva_prova"]), e["escritos"][-4:]
            return e

    def mudar(self, **x: Any) -> None:
        with self.trava:
            self.estado.update(x)

    def _receber(self, tipo: str, d: Any) -> None:
        with self.trava:
            e = self.estado
            if tipo == "inicio":
                e.update({**d, "escritos": mostrar_escritos(d["midia"], d["escritos"])}, estado="executando")
            elif tipo == "passos":
                e["curva_estudo"].extend(d["pontos"])
                e["passo"], e["segundos"] = d["pontos"][-1][0], d["segundos"]
            elif tipo == "prova":
                e["curva_prova"].append([d["passo"], d["erro"], d["acerto"]])
                e["escritos"].extend(mostrar_escritos(e.get("midia"), [[d["passo"], d["escrito"]]]))
            elif tipo == "pausado":
                e.update(estado="pausado", passo=d["passo"])
            elif tipo == "erro":
                e.update(estado="falhou", mensagem=d["mensagem"], detalhe=d["detalhe"])
            elif tipo == "pronto":
                e["estado"] = "guardando"

    def executar(self) -> None:
        """Roda na linha da fila até o processo acabar."""
        if self.parar.is_set():
            self.mudar(estado="cancelado")
            return
        self.processo.start()
        self._envia.close()
        self.mudar(estado="preparando")
        try:
            while True:
                self._receber(*self.canal.recv())
        except (EOFError, OSError):
            pass
        self.processo.join(10)
        fim = self.estado["estado"]
        ponto, saida = Path(self.cfg["ponto"]), Path(self.cfg["saida"])
        if self.descartar:
            ponto.unlink(missing_ok=True)
            saida.unlink(missing_ok=True)
            self.mudar(estado="cancelado")
        elif fim == "guardando":
            try:
                self.mudar(versao=self.concluir(saida), estado="concluído")
                ponto.unlink(missing_ok=True)
            except ErroArqueia as e:
                self.mudar(estado="falhou", mensagem=e.mensagem, detalhe=e.detalhe)
            finally:
                saida.unlink(missing_ok=True)
        elif fim in ("executando", "preparando"):
            self.mudar(estado="interrompido", mensagem="O treino foi interrompido. Dá para continuar do último ponto guardado." if ponto.is_file() else "O treino foi interrompido antes do primeiro ponto guardado.")


class Fila:
    def __init__(self) -> None:
        self.todos: dict[Chave, Trabalho] = {}
        self._espera: list[Trabalho] = []
        self._aviso = threading.Condition()
        self._fechada = False
        threading.Thread(target=self._andar, daemon=True, name="fila-de-treinos").start()

    ATIVOS = ("na fila", "preparando", "executando", "pausando", "guardando")

    def _andar(self) -> None:
        while True:
            with self._aviso:
                while not self._espera:
                    self._aviso.wait()
                t = self._espera.pop(0)
            try:
                t.executar()
            except Exception as e:
                t.mudar(estado="falhou", mensagem="Não consegui iniciar o treino.", detalhe=repr(e))

    def por(self, chave: Chave, t: Trabalho) -> None:
        with self._aviso:
            if self._fechada:
                raise ErroArqueia("O programa está fechando.")
            if self.ativo(chave):
                raise ErroArqueia("Este modelo já está treinando.")
            self.todos[chave] = t
            self._espera.append(t)
            self._aviso.notify()

    def ativo(self, chave: Chave) -> bool:
        t = self.todos.get(chave)
        return bool(t and t.estado["estado"] in self.ATIVOS)

    def algum(self) -> list[Chave]:
        return [k for k in self.todos if self.ativo(k)]

    def pausar(self, chave: Chave, descartar: bool = False) -> None:
        t = self.todos.get(chave)
        if not t:
            return
        t.descartar = descartar
        t.parar.set()
        if self.ativo(chave):
            t.mudar(estado="pausando")
        elif descartar:
            Path(t.cfg["ponto"]).unlink(missing_ok=True)
            t.mudar(estado="cancelado")

    def fechar(self, espera: float = 8.0) -> None:
        """Pede que todos guardem o ponto e saiam. Quem não sair a tempo é encerrado."""
        self._fechada = True
        for k in self.algum():
            self.pausar(k)
        for t in self.todos.values():
            if t.processo.pid and t.processo.is_alive():
                t.processo.join(espera)
                if t.processo.is_alive():
                    t.processo.terminate()
