"""Onde a Arqueia guarda as coisas: instalada, na pasta do usuário; portátil, ao lado do programa."""

from __future__ import annotations

import os
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

from arqueia.erros import ErroArqueia

MARCA = "arqueia-portatil.txt"


@dataclass(frozen=True)
class Pastas:
    raiz: Path
    portatil: bool = False

    @property
    def projetos(self) -> Path:
        return self.raiz / "projetos"

    @property
    def pontos(self) -> Path:
        return self.raiz / "treinos"

    @property
    def registros(self) -> Path:
        return self.raiz / "registros"


def _grava(p: Path) -> bool:
    try:
        p.mkdir(parents=True, exist_ok=True)
        t = p / f".teste-{uuid.uuid4().hex}"
        t.write_bytes(b"ok")
        t.unlink()
        return True
    except OSError:
        return False


def descobrir() -> Pastas:
    """``ARQUEIA_DADOS`` vale para testes. Depois, a marca do portátil. Por fim, a pasta do usuário."""
    if fixo := os.environ.get("ARQUEIA_DADOS"):
        raiz, portatil = Path(fixo), False
    else:
        ao_lado = Path(sys.executable).parent if getattr(sys, "frozen", False) else None
        portatil = bool(ao_lado and (ao_lado / MARCA).is_file())
        if portatil and ao_lado:
            raiz = ao_lado / "dados"
        else:
            raiz = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "Arqueia"
    if not _grava(raiz):
        if portatil:
            raise ErroArqueia(f"A versão portátil guarda tudo ao lado do programa, mas não consegue gravar em {raiz}. Extraia a Arqueia para uma pasta sua, como Documentos ou um pendrive sem proteção.")
        raise ErroArqueia(f"Não consigo gravar em {raiz}. Confira se há espaço no disco e se a pasta permite escrita.")
    return Pastas(raiz, portatil)


def guardar_tema(pastas: Pastas, qual: str) -> None:
    pastas.raiz.mkdir(parents=True, exist_ok=True)
    (pastas.raiz / "tema.txt").write_text(qual, encoding="utf-8")


def tema_guardado(pastas: Pastas) -> str | None:
    """O tema escolhido da última vez. Sem escolha, quem decide é o Windows."""
    try:
        t = (pastas.raiz / "tema.txt").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return t if t in ("claro", "escuro") else None
