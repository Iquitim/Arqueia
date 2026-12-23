"""A ponte entre um framework e a Arqueia: atende o LLM no formato da OpenAI e anota cada passo.

É igual para todos os frameworks. Quem fala é reconhecido pelo prompt de sistema, e as ferramentas avisam quando são usadas.
"""

from __future__ import annotations

import hmac
import json
import secrets
import threading
import time
import uuid
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from arqueia.agente import formato_openai as fo
from arqueia.agente.llm import Resposta
from arqueia.erros import ErroArqueia

Falar = Callable[[str, list[dict[str, Any]], list[dict[str, Any]]], Resposta]
MAX_CORPO = 8 << 20


class Ponte:
    def __init__(self, falar: Falar, agentes: dict[str, tuple[str, str]], ferramentas: dict[str, tuple[str, str]], limite: int) -> None:
        """``agentes``: nome → (lugar na equipe, bloco). ``ferramentas``: função → (bloco, rótulo). ``limite``: tokens por pedido."""
        self.falar, self.agentes, self.ferramentas, self.limite = falar, agentes, ferramentas, limite
        self.chave, self.passos = secrets.token_urlsafe(24), list[dict[str, Any]]()
        self.trava, self.v = threading.Condition(), 0
        self.pronto, self.falha, self.resposta = False, None, None  # type: tuple[bool, dict[str, Any] | None, dict[str, Any] | None]
        self.parada = False
        ponte = self

        class Porta(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                ponte._atender(self)

            def log_message(self, *_: Any) -> None:
                pass

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Porta)
        self.servidor.daemon_threads = True
        self.base = f"http://127.0.0.1:{self.servidor.server_port}"
        threading.Thread(target=self.servidor.serve_forever, daemon=True, name="ponte").start()

    def fechar(self) -> None:
        self.parada = True
        self.servidor.shutdown()
        self.servidor.server_close()

    # -------------------------------------------------------- passos
    def _mudar(self, p: dict[str, Any], **x: Any) -> dict[str, Any]:
        with self.trava:
            self.v += 1
            p.update(x, v=self.v)
            self.trava.notify_all()
        return p

    def _novo(self, **x: Any) -> dict[str, Any]:
        with self.trava:
            p = {"i": len(self.passos), "estado": "fazendo", "quando": time.time(), **x}
            self.passos.append(p)
        return self._mudar(p)

    def novo_pedido(self) -> None:
        with self.trava:
            self.passos.clear()
            self.resposta = None

    @property
    def gastos(self) -> tuple[int, int]:
        return sum(p.get("leu", 0) for p in self.passos), sum(p.get("escreveu", 0) for p in self.passos)

    # -------------------------------------------------------- pedidos
    def _atender(self, h: BaseHTTPRequestHandler) -> None:
        n = int(h.headers.get("content-length") or 0)
        corpo = h.rfile.read(n) if 0 < n <= MAX_CORPO else b""
        if not hmac.compare_digest(h.headers.get("authorization", "").encode(), f"Bearer {self.chave}".encode()) or h.headers.get("host") != self.base.removeprefix("http://"):
            return self._responder(h, {"error": {"message": "Sem a chave da ponte."}}, 401)
        try:
            d = json.loads(corpo)
            if h.path == "/eventos":
                self._evento(d)
                return self._responder(h, {"ok": True})
            if h.path == "/v1/chat/completions":
                return self._conversa(h, d)
        except ErroArqueia as e:
            return self._responder(h, {"error": {"message": e.mensagem, "type": "invalid_request_error", "code": None, "param": None}}, 400)
        except (ValueError, KeyError, TypeError) as e:
            return self._responder(h, {"error": {"message": f"Pedido que não dá para ler: {e}"}}, 400)
        return self._responder(h, {"error": {"message": "Este endereço não existe."}}, 404)

    @staticmethod
    def _responder(h: BaseHTTPRequestHandler, x: Any, codigo: int = 200, tipo: str = "application/json") -> None:
        dado = x.encode() if isinstance(x, str) else json.dumps(x, ensure_ascii=False).encode()
        try:
            h.send_response(codigo)
            h.send_header("content-type", tipo)
            h.send_header("content-length", str(len(dado)))
            h.end_headers()
            h.wfile.write(dado)
        except OSError:  # o framework desistiu de esperar
            pass

    def _evento(self, d: dict[str, Any]) -> None:
        t = d.get("t")
        if t == "usa":
            no, rotulo = self.ferramentas.get(str(d["nome"]), ("", str(d["nome"])))
            self._novo(tipo="ferramenta", chave=str(d["i"]), no=no, nome=rotulo, com=d.get("com") or {})
        elif t == "usou":
            p = next((p for p in reversed(self.passos) if p.get("chave") == d["i"]), None)
            if p:
                self._mudar(p, estado="falhou" if d.get("erro") else "feito", voltou=str(d.get("voltou") or d.get("erro") or ""), ms=int(d.get("ms") or 0))
        else:
            with self.trava:
                self.v += 1
                if t == "pronto":
                    self.pronto = True
                elif t == "falhou":
                    self.falha = d
                elif t == "resposta":
                    self.resposta = d
                self.trava.notify_all()

    def quem(self, falas: list[dict[str, Any]]) -> str:
        """O agente que fala, pelo começo do prompt de sistema dele. Alguns frameworks mandam o prompt como mensagem da pessoa."""
        ordens = " ".join(f["content"] for f in falas if f["role"] == "system") or falas[0]["content"]
        achou = [(i, n) for n in self.agentes if (i := ordens.find(f"Você é {n}.")) >= 0]
        return min(achou)[1] if achou else ""

    def _conversa(self, h: BaseHTTPRequestHandler, d: dict[str, Any]) -> None:
        falas = fo.falas(d.get("messages"))
        tools = [t for t in d.get("tools") or [] if t.get("type") == "function"]
        nome = self.quem(falas)
        membro, no = self.agentes.get(nome, ("", ""))
        if self.parada:
            raise ErroArqueia("O pedido foi interrompido.")
        if sum(self.gastos) > self.limite:
            raise ErroArqueia(f"A equipe chegou ao limite de {self.limite} tokens.")
        p, t0 = self._novo(tipo="fala", membro=membro, no=no, nome=nome or "Agente"), time.monotonic()
        try:
            r = self.falar(str(d.get("model") or ""), falas, tools)
        except ErroArqueia as e:
            self._mudar(p, estado="falhou", voltou=e.mensagem, ms=round(1000 * (time.monotonic() - t0)))
            raise
        chamou, conta = r.crua.get("tool_calls") or [], r.conta or [0, 0]
        for i, c in enumerate(chamou):  # o Ollama responde sem o id e com os argumentos já abertos
            c.setdefault("id", f"c{uuid.uuid4().hex[:12]}_{i}")
            c.setdefault("type", "function")
            if not isinstance(c["function"].get("arguments"), str):
                c["function"]["arguments"] = json.dumps(c["function"].get("arguments") or {}, ensure_ascii=False)
        self._mudar(p, estado="feito", voltou=r.texto[:4000], chamou=[self.ferramentas.get(c["function"]["name"], ("", c["function"]["name"]))[1] for c in chamou], leu=conta[0], escreveu=conta[1], ms=round(1000 * (time.monotonic() - t0)))
        m = {"role": "assistant", "content": r.texto or (None if chamou else ""), **({"tool_calls": chamou} if chamou else {})}
        fim, uso = "tool_calls" if chamou else "stop", {"prompt_tokens": conta[0], "completion_tokens": conta[1], "total_tokens": sum(conta)}
        base = {"id": f"chatcmpl-{uuid.uuid4().hex}", "created": int(time.time()), "model": d.get("model")}
        if d.get("stream"):
            return self._responder(h, "".join(fo.aos_poucos({**base, "object": "chat.completion.chunk"}, m, fim, uso)), tipo="text/event-stream")
        return self._responder(h, {**base, "object": "chat.completion", "choices": [{"index": 0, "message": m, "finish_reason": fim}], "usage": uso})
