"""A chave do serviço e o que foi escolhido para atender. Fica na pasta de dados deste computador, nunca no projeto."""

from __future__ import annotations

import hmac
import secrets
from pathlib import Path
from typing import Any

from arqueia.armazenamento import arquivos as aq
from arqueia.erros import ErroArqueia


class Chaves:
    def __init__(self, arquivo: Path) -> None:
        self.arquivo = arquivo
        try:
            d = aq.ler_json(arquivo) if arquivo.is_file() else {}
        except ErroArqueia:
            d = {}
        self.chave: str = str(d.get("chave") or "")
        self.escolhas: list[dict[str, str]] = [{"pid": str(e["pid"]), "no": str(e["no"])} for e in d.get("escolhas", []) if isinstance(e, dict) and {"pid", "no"} <= set(e)]
        if not self.chave:
            self.trocar()

    def gravar(self) -> None:
        d: dict[str, Any] = {"chave": self.chave, "escolhas": self.escolhas}
        aq.gravar_json(self.arquivo, d)

    def trocar(self) -> str:
        """A chave antiga deixa de valer na hora."""
        self.chave = f"arq-{secrets.token_urlsafe(24)}"
        self.gravar()
        return self.chave

    def confere(self, cabecalhos: Any) -> bool:
        dada = cabecalhos.get("x-api-key") or ""
        aut = cabecalhos.get("authorization") or ""
        if aut.lower().startswith("bearer "):
            dada = aut[7:].strip()
        return bool(dada) and hmac.compare_digest(dada.encode(), self.chave.encode())
