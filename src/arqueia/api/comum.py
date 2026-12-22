"""Peças comuns às rotas."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, Request
from fastapi.responses import Response

from arqueia.servico.laboratorio import Laboratorio


def _lab(r: Request) -> Laboratorio:
    return r.app.state.lab


Lab = Annotated[Laboratorio, Depends(_lab)]


def baixar(dado: bytes, nome: str, tipo: str) -> Response:
    limpo = "".join(c if c.isalnum() or c in " .-_()" else "_" for c in nome).strip() or "arquivo"
    return Response(dado, media_type=tipo, headers={"content-disposition": f"attachment; filename*=UTF-8''{quote(limpo)}"})
