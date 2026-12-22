"""Gravação segura: nunca deixa um arquivo pela metade e nunca lê código."""

from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia


def gravar(destino: Path, dado: bytes) -> None:
    """Escreve ao lado e troca de uma vez. Uma queda no meio preserva o arquivo anterior."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(f"{destino.name}.{os.getpid()}.tmp")
    try:
        with tmp.open("wb") as f:
            f.write(dado)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(destino)
    except OSError as e:
        tmp.unlink(missing_ok=True)
        raise ErroArqueia("Não consegui gravar no disco. Confira se há espaço e se a pasta permite escrita.", repr(e), 507) from e


def gravar_json(destino: Path, corpo: Any) -> None:
    gravar(destino, json.dumps(corpo, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())


def ler_json(origem: Path) -> Any:
    try:
        return json.loads(origem.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ErroArqueia(f"O arquivo {origem.name} está estragado ou não pôde ser lido.", repr(e)) from e


def empacotar(arrays: dict[str, np.ndarray]) -> bytes:
    s = io.BytesIO()
    np.savez(s, **arrays)
    return s.getvalue()


def desempacotar(dado: bytes) -> dict[str, np.ndarray]:
    try:
        with np.load(io.BytesIO(dado), allow_pickle=False) as z:
            return {k: z[k] for k in z.files}
    except Exception as e:
        raise ErroArqueia("O arquivo de pesos está estragado.", repr(e)) from e


def resumo(dado: bytes) -> str:
    return hashlib.sha256(dado).hexdigest()
