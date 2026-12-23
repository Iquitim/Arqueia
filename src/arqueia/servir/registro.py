"""Quem chamou, o quê e quando. O conteúdo dos pedidos não é guardado, nem a chave."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any

from arqueia.armazenamento.projetos import agora

GUARDA, POR_MINUTO = 200, 120


class Registro:
    def __init__(self) -> None:
        self.itens: deque[dict[str, Any]] = deque(maxlen=GUARDA)
        self.horas: deque[float] = deque()
        self.total, self.trava = 0, threading.Lock()

    def cabe(self) -> bool:
        """Ainda há vaga neste minuto? Se houver, ocupa."""
        t = time.monotonic()
        with self.trava:
            while self.horas and t - self.horas[0] > 60:
                self.horas.popleft()
            if len(self.horas) >= POR_MINUTO:
                return False
            self.horas.append(t)
            return True

    def anotar(self, quem: str, por: str, o_que: str, ms: float, certo: bool, porque: str = "") -> None:
        limpo = "".join(c for c in quem if c.isprintable())[:60]
        with self.trava:
            self.total += 1
            self.itens.appendleft({"i": self.total, "quando": agora(), "quem": limpo or "Programa sem nome", "por": por, "o_que": o_que[:80], "ms": round(ms), "certo": certo, "porque": porque[:200]})

    def ver(self) -> list[dict[str, Any]]:
        with self.trava:
            return list(self.itens)
