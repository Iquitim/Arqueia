"""A conversa de uma pessoa com um agente, e o que ela liberou neste computador."""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any

from arqueia.armazenamento import arquivos as aq
from arqueia.equipe.linha import Linha
from arqueia.equipe.passos import Parou
from arqueia.erros import ErroArqueia

MAX_FALAS = 200


class Aprovacoes:
    """O que a pessoa liberou para sempre, só neste computador. Projetos importados não trazem isto."""

    def __init__(self, arquivo: Path) -> None:
        self.arquivo = arquivo
        self.trava = threading.Lock()
        try:
            self.sim: set[str] = set(aq.ler_json(arquivo)) if arquivo.is_file() else set()
        except ErroArqueia:
            self.sim = set()

    @staticmethod
    def chave(*partes: str) -> str:
        return hashlib.sha256(json.dumps(partes, ensure_ascii=False).encode()).hexdigest()

    def tem(self, k: str) -> bool:
        return k in self.sim

    def por(self, k: str) -> None:
        with self.trava:
            self.sim.add(k)
            aq.gravar_json(self.arquivo, sorted(self.sim))

    def tirar(self, k: str) -> None:
        with self.trava:
            self.sim.discard(k)
            aq.gravar_json(self.arquivo, sorted(self.sim))


class Interrompida(Parou):
    """A pessoa mandou parar no meio da resposta."""


class Conversa:
    visita = False  # quem fala é um programa de fora, pelo serviço local

    def __init__(self, pid: str, cap: str, itens: list[dict[str, Any]]) -> None:
        self.pid, self.cap, self.itens = pid, cap, itens
        self.estado, self.pedido, self.mudou = "livre", None, None
        self.resposta, self.volta = threading.Event(), (False, False)
        self.trava, self.cancelada = threading.Lock(), False
        self.uma = threading.Lock()  # dois agentes ao mesmo tempo perguntam um de cada vez
        self.papel = self.valores = ""  # em uma equipe: o que ele precisa saber dela, e os números que recebeu

    def dizer(self, **x: Any) -> dict[str, Any]:
        with self.trava:
            x["i"] = self.itens[-1]["i"] + 1 if self.itens else 0
            self.itens.append(x)
            del self.itens[:-MAX_FALAS]
        return x

    def perguntar(self, **x: Any) -> tuple[bool, bool]:
        """Para e espera a decisão da pessoa: (sim, sempre)."""
        with self.uma:
            if self.cancelada:
                raise Interrompida
            self.resposta.clear()
            with self.trava:
                self.pedido, self.estado = {**x, "id": f"{len(self.itens)}-{id(x)}"}, "permissao"
            self.resposta.wait()
            with self.trava:
                self.pedido, self.estado = None, "pensando"
            if self.cancelada:
                raise Interrompida
            return self.volta

    def gastou(self, leu: int, escreveu: int) -> None:
        """Sozinho, um agente não tem limite de tokens. Em uma equipe, sim."""


class Visita(Conversa):
    """Um programa de fora conversando pelo serviço local. Nada fica no projeto, e toda permissão é pedida de novo (RF-1026)."""

    visita = True
    ESPERA = 120.0  # segundos até um pedido sem resposta valer como não

    def __init__(self, pid: str, cap: str, quem: str) -> None:
        super().__init__(pid, cap, [])
        self.quem, self.linha = quem, Linha()

    def perguntar(self, **x: Any) -> tuple[bool, bool]:
        t = threading.Timer(self.ESPERA, self._ninguem)
        t.daemon = True
        t.start()
        try:
            return super().perguntar(**x, visita=self.quem)[0], False
        finally:
            t.cancel()

    def _ninguem(self) -> None:
        self.volta = (False, False)
        self.resposta.set()
