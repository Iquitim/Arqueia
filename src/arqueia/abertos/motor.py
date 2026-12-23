"""O motor que roda os modelos abertos: o llama-server do llama.cpp, em um processo à parte, só para este computador."""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from arqueia.erros import ErroArqueia

CONTEXTO = 8192
OCIOSO = 600.0  # segundos parado até devolver a memória
ABRIR = 240.0


def pasta_do_motor() -> Path:
    """No pacote, ao lado do código. Em desenvolvimento, em ``terceiros``, na raiz do projeto."""
    aqui = Path(__file__).resolve().parents[1]
    return aqui / "terceiros" if getattr(sys, "frozen", False) else aqui.parents[1] / "terceiros"


def servidor() -> Path:
    return pasta_do_motor() / "motor" / "llama-server.exe"


def ambiente() -> dict[str, str]:
    """Sem as variáveis LLAMA_ da pessoa, que mudariam o motor por fora. O pacote já traz as bibliotecas do Visual C++."""
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(("LLAMA_", "HF_", "GGML_"))}
    if base := getattr(sys, "_MEIPASS", None):
        e["PATH"] = f"{base}{os.pathsep}{e.get('PATH', '')}"
    return e


def junto(p: subprocess.Popen[Any]) -> Any:
    """Se a Arqueia cair, o Windows encerra o motor junto. Devolve o que precisa continuar vivo."""
    if sys.platform != "win32":
        return None

    class Limites(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64 * 2), ("sinais", ctypes.c_uint32), ("b", ctypes.c_size_t * 2), ("c", ctypes.c_uint32), ("d", ctypes.c_size_t), ("e", ctypes.c_uint32 * 2), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    j, l = k.CreateJobObjectW(None, None), Limites(sinais=0x2000)
    if j and k.SetInformationJobObject(j, 9, ctypes.byref(l), ctypes.sizeof(l)):
        k.AssignProcessToJobObject(j, int(p._handle))  # type: ignore[attr-defined]
    return j


@dataclass(frozen=True)
class Pedido:
    """O que precisa estar carregado."""

    modelo: Path
    adaptador: Path | None = None
    placa: str | None = None  # None: só o processador


class Motor:
    def __init__(self, registros: Path) -> None:
        self.registros = registros
        self.trava = threading.RLock()
        self._p: subprocess.Popen[bytes] | None = None
        self._job: Any = None
        self._que: Pedido | None = None
        self._porta, self._chave, self._uso, self._em_uso = 0, "", 0.0, 0
        self.avisos: list[str] = []
        self.sem_placa: set[Path] = set()  # modelos em que a placa falhou nesta sessão
        self._fechado = threading.Event()
        threading.Thread(target=self._vigiar, daemon=True, name="motor-ocioso").start()

    # ------------------------------------------------------------ abrir e fechar
    @property
    def carregado(self) -> Path | None:
        return self._que.modelo if self._que and self._p and self._p.poll() is None else None

    def _vigiar(self) -> None:
        while not self._fechado.wait(20):
            with self.trava:
                if self._p and not self._em_uso and time.monotonic() - self._uso > OCIOSO:
                    self.parar()

    def parar(self) -> None:
        with self.trava:
            if self._p:
                self._p.kill()
                with contextlib.suppress(subprocess.TimeoutExpired):
                    self._p.wait(10)
            self._p = self._que = None

    def fechar(self) -> None:
        self._fechado.set()
        self.parar()

    def comando(self, q: Pedido) -> list[str]:
        c = [str(servidor()), "--model", str(q.modelo), "--host", "127.0.0.1", "--port", str(self._porta), "--ctx-size", str(CONTEXTO), "--parallel", "1", "--jinja", "--no-ui", "--no-slots", "--offline", "--device", q.placa or "none"]
        return [*c, "--lora", str(q.adaptador)] if q.adaptador else c

    def abrir(self, q: Pedido, cancelou: Callable[[], bool] = lambda: False) -> None:
        with self.trava:
            if q.modelo in self.sem_placa:
                q = Pedido(q.modelo, q.adaptador, None)
            if self._que == q and self._p and self._p.poll() is None:
                return
            if self._em_uso:
                raise ErroArqueia("Outro modelo aberto está respondendo agora. Espere ele terminar.")
            if not servidor().is_file():
                raise ErroArqueia("O motor dos modelos abertos não está nesta instalação. Instale a Arqueia de novo.")
            if not q.modelo.is_file():
                raise ErroArqueia("Este modelo não está mais no computador. Baixe de novo no catálogo.")
            try:
                self._subir(q, cancelou)
            except ErroArqueia:
                if not q.placa or cancelou():
                    raise
                # A placa falhou: o processador é mais lento, mas quase sempre funciona.
                self.sem_placa.add(q.modelo)
                self.avisos.append("A placa de vídeo não aceitou este modelo. Ele vai rodar no processador, mais devagar.")
                self._subir(Pedido(q.modelo, q.adaptador, None), cancelou)

    def _subir(self, q: Pedido, cancelou: Callable[[], bool]) -> None:
        self.parar()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self._porta = s.getsockname()[1]
        self._chave = secrets.token_urlsafe(24)
        self.registros.mkdir(parents=True, exist_ok=True)
        log = self.registros / "motor.log"
        with log.open("wb") as f:
            # A chave vai no ambiente: na linha de comando, outros programas poderiam lê-la.
            self._p = subprocess.Popen(self.comando(q), stdout=f, stderr=f, stdin=subprocess.DEVNULL, env={**ambiente(), "LLAMA_API_KEY": self._chave}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # noqa: S603 (motor da Arqueia, sem texto da pessoa além do caminho do modelo)
        self._job = junto(self._p)
        fim = time.monotonic() + ABRIR
        while time.monotonic() < fim:
            if cancelou():
                self.parar()
                raise ErroArqueia("Interrompido.")
            if self._p.poll() is not None:
                self._p = None
                raise ErroArqueia(self._porque(log), log.read_text(encoding="utf-8", errors="replace")[-1500:])
            with contextlib.suppress(httpx.HTTPError):
                if httpx.get(f"{self.base}/health", timeout=2, trust_env=False).status_code == 200:
                    self._que, self._uso = q, time.monotonic()
                    return
            time.sleep(0.15)
        self.parar()
        raise ErroArqueia("O modelo demorou demais para abrir. Tente um menor.")

    @staticmethod
    def _porque(log: Path) -> str:
        t = log.read_text(encoding="utf-8", errors="replace").lower()
        if "arch mismatch" in t:
            return "Este ajuste foi feito para outro modelo."
        if "out of memory" in t or "failed to allocate" in t or "erroroutofdevicememory" in t:
            return "Faltou memória para abrir este modelo. Feche outros programas ou escolha um menor."
        if "unknown model architecture" in t or "invalid magic" in t or "failed to read magic" in t:
            return "Este arquivo não é um modelo que o motor da Arqueia conheça."
        return "O motor não conseguiu abrir este modelo."

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self._porta}"

    def pedir(self, rota: str, corpo: dict[str, Any]) -> Any:
        """Um pedido direto ao modelo já aberto, sem formato de conversa. Serve para conferir arquivos."""
        r = httpx.post(f"{self.base}{rota}", json=corpo, headers={"Authorization": f"Bearer {self._chave}"}, timeout=60, trust_env=False)
        if r.status_code != 200:
            raise ErroArqueia("O motor abriu o arquivo, mas recusou o teste.", r.text[:400])
        return r.json()

    # ------------------------------------------------------------ conversar
    def conversar(self, q: Pedido, falas: list[dict[str, Any]], ferramentas: list[dict[str, Any]] | None = None, *, pensar: bool = False, maximo: int = 1024, temperatura: float = 0.3, cancelou: Callable[[], bool] = lambda: False, escala: float | None = None) -> dict[str, Any]:
        """Devolve a fala, os tokens lidos e escritos e a velocidade medida. ``escala``: 0 desliga o ajuste, para comparar."""
        with self.trava:
            self.abrir(q, cancelou)
            self._em_uso += 1
            base, chave = self.base, self._chave
        corpo: dict[str, Any] = {"messages": falas, "stream": True, "stream_options": {"include_usage": True}, "max_tokens": maximo, "temperature": temperatura, "timings_per_token": False, "chat_template_kwargs": {"enable_thinking": pensar, "reasoning_effort": "medium" if pensar else "low"}}
        if ferramentas:
            corpo["tools"] = ferramentas
        if escala is not None and q.adaptador:
            corpo["lora"] = [{"id": 0, "scale": escala}]
        try:
            return self._falar(base, chave, corpo, cancelou)
        except httpx.HTTPError as e:
            raise ErroArqueia("O motor parou no meio da resposta. Tente de novo ou escolha um modelo menor.", repr(e)) from e
        finally:
            with self.trava:
                self._em_uso -= 1
                self._uso = time.monotonic()

    @staticmethod
    def _falar(base: str, chave: str, corpo: dict[str, Any], cancelou: Callable[[], bool]) -> dict[str, Any]:
        texto, pensou, chamadas, uso, tempos, fim = "", "", {}, {}, {}, ""
        with httpx.stream("POST", f"{base}/v1/chat/completions", json=corpo, headers={"Authorization": f"Bearer {chave}"}, timeout=httpx.Timeout(900, connect=5), trust_env=False) as r:
            if r.status_code != 200:
                r.read()
                t = r.text[:400]
                raise ErroArqueia("A conversa ficou maior do que o modelo consegue ler. Comece outra." if "context" in t.lower() else "O modelo recusou este pedido.", t)
            for l in r.iter_lines():
                if cancelou():
                    return {"cancelado": True, "texto": texto, "chamadas": [], "uso": {}, "ritmo": None, "pensou": pensou, "cortou": False}
                if not l.startswith("data: ") or l == "data: [DONE]":
                    continue
                d = json.loads(l[6:])
                uso, tempos = d.get("usage") or uso, d.get("timings") or tempos
                for c in d.get("choices") or []:
                    x, fim = c.get("delta") or {}, c.get("finish_reason") or fim
                    texto += x.get("content") or ""
                    pensou += x.get("reasoning_content") or ""
                    for q in x.get("tool_calls") or []:
                        a = chamadas.setdefault(q.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                        a["id"] = q.get("id") or a["id"]
                        fn = q.get("function") or {}
                        a["function"]["name"] += fn.get("name") or ""
                        a["function"]["arguments"] += fn.get("arguments") or ""
        if "</think>" in texto:  # alguns modelos raciocinam mesmo sem ninguém pedir, e o motor não separa
            antes, texto = texto.rsplit("</think>", 1)
            pensou += antes.replace("<think>", "")
        return {"cancelado": False, "texto": texto.strip(), "chamadas": [chamadas[k] for k in sorted(chamadas)], "uso": uso, "ritmo": tempos.get("predicted_per_second"), "pensou": pensou.strip(), "cortou": fim == "length"}
