"""Que dia é hoje. ``ARQUEIA_HOJE`` fixa a data nos testes e nas fotos do guia, para o resultado se repetir."""

from __future__ import annotations

import os
from datetime import date


def hoje() -> date:
    fixo = os.environ.get("ARQUEIA_HOJE", "")
    try:
        return date.fromisoformat(fixo)
    except ValueError:
        return date.today()


__all__ = ["hoje"]
