"""A linha do tempo: cada passo da equipe, gravado antes do próximo. Uma queda no meio não apaga o que já foi feito."""

from __future__ import annotations

import contextlib
import json
import threading
from pathlib import Path
from typing import Any

from arqueia.armazenamento import arquivos as aq

MAX_PASSOS = 500
MAX_TEXTO = 20_000


def _curto(x: Any) -> Any:
    if isinstance(x, str):
        return x[:MAX_TEXTO]
    if isinstance(x, dict):
        return {k: _curto(v) for k, v in x.items()}
    return [_curto(v) for v in x] if isinstance(x, (list, tuple)) else x


class Linha:
    """Uma linha do arquivo por mudança. Ao ler, a última de cada passo vale. Acrescentar é rápido e não reescreve nada."""

    def __init__(self, arquivo: Path | None = None, maximo: int = MAX_PASSOS) -> None:
        self.arquivo, self.maximo = arquivo, maximo
        self.passos: dict[int, dict[str, Any]] = {}
        self.trava = threading.RLock()
        self.v = self._linhas = 0
        if arquivo and arquivo.is_file():
            self._abrir(arquivo)

    def _abrir(self, f: Path) -> None:
        for l in f.read_bytes().splitlines():
            with contextlib.suppress(ValueError, KeyError, TypeError):  # a última linha pode ter ficado pela metade
                p = json.loads(l)
                self.passos[int(p["i"])] = p
        for p in self.passos.values():
            self.v = max(self.v, p.get("v", 0))
            if p.get("estado") == "fazendo":
                p["estado"] = "interrompido"
        self._enxugar()

    def _enxugar(self) -> None:
        for i in sorted(self.passos)[: -self.maximo]:
            del self.passos[i]
        if self.arquivo:
            aq.gravar(self.arquivo, b"".join(self._linha(self.passos[i]) for i in sorted(self.passos)))
        self._linhas = len(self.passos)

    @staticmethod
    def _linha(p: dict[str, Any]) -> bytes:
        return json.dumps(p, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"

    def _por(self, p: dict[str, Any]) -> None:
        self.v += 1
        p["v"] = self.v
        self._linhas += 1
        if len(self.passos) > self.maximo or self._linhas > 6 * self.maximo:
            self._enxugar()
        elif self.arquivo:
            self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            with self.arquivo.open("ab") as f:
                f.write(self._linha(p))

    def novo(self, **x: Any) -> int:
        with self.trava:
            i = max(self.passos, default=-1) + 1
            self.passos[i] = {"i": i, **_curto(x)}
            self._por(self.passos[i])
            return i

    def mudar(self, i: int, **x: Any) -> None:
        with self.trava:
            if i in self.passos:
                self.passos[i] |= _curto(x)
                self._por(self.passos[i])

    def ver(self, desde: int = 0) -> list[dict[str, Any]]:
        with self.trava:
            return [dict(p) for _, p in sorted(self.passos.items()) if p["v"] > desde]

    def corrida(self, r: int) -> list[dict[str, Any]]:
        return [p for p in self.ver() if p["r"] == r]

    def proxima(self) -> int:
        with self.trava:
            return max((p["r"] for p in self.passos.values()), default=0) + 1

    def limpar(self) -> None:
        with self.trava:
            self.passos.clear()
            self._linhas = 0
            if self.arquivo:
                self.arquivo.unlink(missing_ok=True)
