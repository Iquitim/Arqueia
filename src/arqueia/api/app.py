"""Servidor local da interface: só atende este computador, e só a janela que tem a chave da sessão."""

from __future__ import annotations

import hmac
import logging
import re
import secrets
from importlib.resources import files
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from arqueia import __version__
from arqueia.api import (
    rotas_abertos,
    rotas_agente,
    rotas_arquivo,
    rotas_dados,
    rotas_frameworks,
    rotas_levar,
    rotas_modelos,
    rotas_projetos,
)
from arqueia.config import Pastas
from arqueia.erros import ErroArqueia
from arqueia.frameworks.estudio import Estudio
from arqueia.servico.laboratorio import Laboratorio
from arqueia.servico.levar_ajuste import LevarAjuste
from arqueia.servir.porta import Servico

CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
CABECALHOS = [(b"content-security-policy", CSP.encode()), (b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"), (b"cross-origin-resource-policy", b"same-origin"), (b"x-frame-options", b"DENY")]
COOKIE = "arqueia"
registro = logging.getLogger("arqueia")


class Porteiro:
    """Confere endereço, origem e chave antes de qualquer rota."""

    def __init__(self, app: Any, chave: str) -> None:
        self.app, self.chave = app, chave

    def _recusa(self, r: Request) -> str | None:
        host = r.headers.get("host", "")
        if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", host):
            return "endereço"
        origem = r.headers.get("origin")
        if origem and origem != f"http://{host}":
            return "origem"
        if r.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
            return "origem"
        if r.method not in ("GET", "HEAD") and not origem and "sec-fetch-site" not in r.headers:
            return "origem"
        if r.url.path == "/entrar":
            return None
        if not hmac.compare_digest(r.cookies.get(COOKIE, "").encode(), self.chave.encode()):
            return "chave"
        return None

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        motivo = self._recusa(Request(scope))

        async def enviar(m: Any) -> None:
            if m["type"] == "http.response.start":
                novos = [*CABECALHOS]
                if scope["path"].startswith("/api") or scope["path"] in ("/", "/entrar"):
                    novos.append((b"cache-control", b"no-store"))
                else:
                    novos.append((b"cache-control", b"no-cache"))
                m = {**m, "headers": [*m.get("headers", []), *novos]}
            await send(m)

        if motivo:
            await JSONResponse({"mensagem": "Acesso recusado. Abra a Arqueia pela janela do programa.", "detalhe": motivo}, 403)(scope, receive, enviar)
            return
        await self.app(scope, receive, enviar)


def criar(pastas: Pastas, chave: str | None = None) -> FastAPI:
    chave = chave or secrets.token_urlsafe(32)
    app = FastAPI(title="Arqueia", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.lab, app.state.chave = Laboratorio(pastas), chave
    app.state.servico, app.state.levar_ajuste = Servico(app.state.lab, pastas.raiz), LevarAjuste(app.state.lab.ajustes)
    app.state.lab.ao_fechar.append(app.state.servico.desligar)
    servico = app.state.servico
    app.state.frameworks = Estudio(app.state.lab, lambda pid: {o.no: o.nome for o in servico.oferece() if o.pid == pid and not o.impede})
    app.add_middleware(Porteiro, chave=chave)

    @app.exception_handler(ErroArqueia)
    async def _erro(_: Request, e: ErroArqueia) -> JSONResponse:
        return JSONResponse({"mensagem": e.mensagem, "detalhe": e.detalhe}, e.codigo)

    @app.exception_handler(RequestValidationError)
    async def _torto(_: Request, e: RequestValidationError) -> JSONResponse:
        return JSONResponse({"mensagem": "A Arqueia não entendeu este pedido.", "detalhe": str(e)[:500]}, 422)

    @app.exception_handler(Exception)
    async def _surpresa(r: Request, e: Exception) -> JSONResponse:
        registro.exception("falha em %s", r.url.path, exc_info=e)
        return JSONResponse({"mensagem": "Algo deu errado aqui dentro. Tente de novo. Se continuar, o registro de erros está na pasta de dados.", "detalhe": repr(e)[:300]}, 500)

    @app.get("/entrar")
    def entrar(c: str = "") -> Any:
        if not hmac.compare_digest(c.encode(), chave.encode()):
            return JSONResponse({"mensagem": "Acesso recusado. Abra a Arqueia pela janela do programa."}, 403)
        r = RedirectResponse("/", 303)
        r.set_cookie(COOKIE, chave, httponly=True, samesite="strict", path="/")
        return r

    for m in (rotas_projetos, rotas_dados, rotas_arquivo, rotas_modelos, rotas_agente, rotas_abertos, rotas_levar, rotas_frameworks):
        app.include_router(m.rotas, prefix="/api")
    app.mount("/", StaticFiles(directory=Path(str(files("arqueia") / "web")), html=True))
    return app
