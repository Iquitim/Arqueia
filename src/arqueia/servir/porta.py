"""A porta do serviço local: um segundo servidor, com chave própria, que só existe enquanto está ligado (RF-1021 e 1024)."""

from __future__ import annotations

import contextlib
import re
import socket
import threading
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from arqueia import __version__
from arqueia.erros import ErroArqueia
from arqueia.servico.laboratorio import Laboratorio
from arqueia.servir import a2a, api, mcp
from arqueia.servir.chaves import Chaves
from arqueia.servir.ofertas import Oferta, Ofertas, Visitas
from arqueia.servir.registro import POR_MINUTO, Registro

PORTAS = range(47851, 47861)
MAX_CORPO = 4 * 1024 * 1024


class Guarda:
    """Endereço, origem, chave, pausa, ritmo e tamanho, nesta ordem, antes de qualquer rota. Anota tudo no registro."""

    def __init__(self, app: Any, s: Servico) -> None:
        self.app, self.s = app, s

    def _recusa(self, r: Request) -> tuple[int, str] | None:
        if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", r.headers.get("host", "")):
            return 403, "Só atendo pedidos feitos a 127.0.0.1."
        # Programas não mandam Origin. Quem manda é página de internet aberta no navegador.
        if "origin" in r.headers or r.headers.get("sec-fetch-site", "none") != "none":
            return 403, "Páginas abertas no navegador não podem chamar o serviço. Chame a partir do servidor do site."
        if not self.s.chaves.confere(r.headers):
            return 401, "Falta a chave, ou ela foi trocada. Copie a atual em Usar fora, na Arqueia."
        if self.s.pausado:
            return 503, "O serviço está em pausa na Arqueia."
        if int(r.headers.get("content-length") or 0) > MAX_CORPO:
            return 413, "O pedido é grande demais."
        if not self.s.registro.cabe():
            return 429, f"São no máximo {POR_MINUTO} pedidos por minuto. Espere um pouco."
        return None

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            if scope["type"] == "lifespan":
                await self.app(scope, receive, send)
            return
        r, t0, codigo, lido = Request(scope), time.monotonic(), 500, 0

        async def enviar(m: Any) -> None:
            nonlocal codigo
            if m["type"] == "http.response.start":
                codigo = m["status"]
                m = {**m, "headers": [*m.get("headers", []), (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff")]}
            await send(m)

        async def receber() -> Any:
            nonlocal lido
            m = await receive()
            lido += len(m.get("body", b""))
            if lido > MAX_CORPO:  # quem não disse o tamanho também tem limite
                raise ErroArqueia("O pedido é grande demais.", codigo=413)
            return m

        if nega := self._recusa(r):
            await JSONResponse({"mensagem": nega[1]}, nega[0], headers={"www-authenticate": "Bearer"} if nega[0] == 401 else None)(scope, receive, enviar)
            scope["arqueia"] = {"porque": nega[1]}
        else:
            await self.app(scope, receber, enviar)
        a = scope.get("arqueia", {})
        caminho = scope["path"]
        por = "MCP" if caminho == "/mcp" else "A2A" if caminho.startswith("/a2a/") else "OpenAI" if caminho.startswith("/v1/") else "API"
        self.s.registro.anotar(r.headers.get("user-agent", ""), por, a.get("o_que", "pedido recusado" if nega else caminho), 1000 * (time.monotonic() - t0), codigo < 400 and not a.get("porque"), a.get("porque", ""))


def _escutar() -> socket.socket:
    for p in PORTAS:
        s = socket.socket()
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            s.bind(("127.0.0.1", p))
            s.listen(64)
            return s
        except OSError:
            s.close()
    raise ErroArqueia("Não achei uma porta livre para o serviço. Feche outros programas e tente de novo.")


class Servico:
    def __init__(self, lab: Laboratorio, pasta: Path) -> None:
        self.lab, self.ofertas, self.visitas, self.registro = lab, Ofertas(lab), Visitas(), Registro()
        self._arquivo, self._chaves = pasta / "servico.json", None  # type: ignore[var-annotated]
        self.pausado, self.porta, self._servidor, self._linha = False, 0, None, None  # type: ignore[var-annotated]
        self._trava = threading.Lock()

    @property
    def chaves(self) -> Chaves:
        """A chave só nasce quando alguém abre a tela do serviço."""
        if self._chaves is None:
            self._chaves = Chaves(self._arquivo)
        return self._chaves

    @property
    def ligado(self) -> bool:
        return self._servidor is not None

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.porta}"

    def oferece(self) -> list[Oferta]:
        return self.ofertas.escolhidas(self.chaves.escolhas)

    def escolher(self, escolhas: list[dict[str, str]]) -> None:
        self.chaves.escolhas = [dict(t) for t in dict.fromkeys(tuple(sorted(e.items())) for e in escolhas)]
        self.chaves.gravar()

    # ------------------------------------------------------------ ligar e desligar
    def app(self) -> FastAPI:
        app = FastAPI(title="Arqueia", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
        app.add_middleware(Guarda, s=self)

        @app.exception_handler(ErroArqueia)
        async def _erro(r: Request, e: ErroArqueia) -> JSONResponse:
            api.anotar(r, porque=e.mensagem)
            return JSONResponse({"mensagem": e.mensagem}, e.codigo)

        @app.exception_handler(RequestValidationError)
        async def _torto(r: Request, e: RequestValidationError) -> JSONResponse:
            api.anotar(r, porque="O pedido não é um JSON no formato esperado.")
            return JSONResponse({"mensagem": "O pedido não é um JSON no formato esperado."}, 422)

        for m in (api, mcp, a2a):
            app.include_router(m.rotas(self))
        return app

    def ligar(self) -> None:
        import uvicorn

        with self._trava:
            if self.ligado:
                return
            if not self.oferece():
                raise ErroArqueia("Escolha ao menos um modelo ou agente para o serviço oferecer.")
            s = _escutar()
            servidor = uvicorn.Server(uvicorn.Config(self.app(), log_config=None, access_log=False, server_header=False, timeout_graceful_shutdown=1))
            linha = threading.Thread(target=servidor.run, kwargs={"sockets": [s]}, daemon=True, name="servico")
            linha.start()
            fim = time.monotonic() + 10
            while not servidor.started:
                if time.monotonic() > fim or not linha.is_alive():
                    servidor.should_exit = True
                    s.close()
                    raise ErroArqueia("O serviço não conseguiu ligar. Tente de novo.")
                time.sleep(0.02)
            self.porta, self.pausado, self._servidor, self._linha = s.getsockname()[1], False, servidor, linha
            self._ouvido = s

    def desligar(self) -> None:
        with self._trava:
            if not self._servidor:
                return
            self.visitas.parar()
            self._servidor.should_exit = True
            self._linha.join(5)
            with contextlib.suppress(OSError):
                self._ouvido.close()
            self._servidor = self._linha = None
            self.porta, self.pausado = 0, False

    def ver(self) -> dict[str, Any]:
        return {
            "ligado": self.ligado, "pausado": self.pausado, "base": self.base if self.ligado else "", "chave": self.chaves.chave,
            "escolhas": self.chaves.escolhas, "oferece": [o.ver() for o in self.oferece()], "registro": self.registro.ver()[:60], "pedidos": self.visitas.pedidos(), "por_minuto": POR_MINUTO,
        }  # fmt: skip
