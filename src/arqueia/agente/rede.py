"""Conversa JSON-RPC com programas e serviços de fora: MCP (stdio e HTTP) e A2A. Só roda depois de permissão."""

from __future__ import annotations

import contextlib
import json
import queue
import shlex
import subprocess
import sys
import threading
import uuid
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from arqueia import __version__
from arqueia.erros import ErroArqueia

ANTIGA, NOVA = "2025-11-25", "2026-07-28"
CONHECIDAS = {ANTIGA, "2025-06-18", "2025-03-26", "2024-11-05"}
ESPERA, MAX_RESPOSTA = 60.0, 4 * 1024 * 1024
CLIENTE = {"name": "Arqueia", "version": __version__}


def endereco(url: str) -> str:
    p = urlsplit(url.strip())
    if p.scheme not in ("http", "https") or not p.hostname or p.username:
        raise ErroArqueia("O endereço precisa começar com http:// ou https:// e não pode trazer senha.")
    if p.scheme == "http" and p.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ErroArqueia("Fora deste computador, só aceito https://, para que ninguém leia a conversa no caminho.")
    return url.strip()


class ErroRemoto(Exception):
    def __init__(self, codigo: int, texto: str) -> None:
        super().__init__(texto)
        self.codigo = codigo


def _resultado(r: dict[str, Any]) -> Any:
    if "error" in r:
        e = r["error"] or {}
        raise ErroRemoto(int(e.get("code", 0)), str(e.get("message", "erro sem descrição"))[:500])
    return r.get("result") or {}


def _ler_corpo(r: httpx.Response, pedido: int) -> dict[str, Any]:
    """JSON simples ou uma sequência de eventos (SSE) que traz a resposta em algum momento."""
    sse, total, dados = "text/event-stream" in r.headers.get("content-type", ""), 0, []
    bruto = b""
    if not sse:
        for parte in r.iter_bytes():
            bruto += parte
            if len(bruto) > MAX_RESPOSTA:
                raise ErroArqueia("A resposta é grande demais.")
        return json.loads(bruto) if bruto.strip() else {}
    for linha in r.iter_lines():
        total += len(linha)
        if total > MAX_RESPOSTA:
            raise ErroArqueia("A resposta é grande demais.")
        if linha.startswith("data:"):
            dados.append(linha[5:].strip())
        elif not linha and dados:
            q = json.loads("\n".join(dados))
            dados = []
            if q.get("id") == pedido:
                return q
    if dados and (q := json.loads("\n".join(dados))).get("id") == pedido:
        return q
    raise ErroArqueia("O serviço fechou a conversa sem responder.")


# ---------------------------------------------------------------- MCP
class Mcp:
    """Um cliente das duas gerações do protocolo: a que começa com ``initialize`` e a que manda a versão em cada pedido."""

    def __init__(self) -> None:
        self.n, self.nova = 0, False

    def _enviar(self, corpo: dict[str, Any], espera: bool) -> dict[str, Any]:
        raise NotImplementedError

    def fechar(self) -> None: ...

    def pedir(self, metodo: str, params: dict[str, Any] | None = None) -> Any:
        self.n += 1
        ps = dict(params or {})
        if self.nova:
            ps["_meta"] = {"io.modelcontextprotocol/protocolVersion": NOVA, "io.modelcontextprotocol/clientInfo": CLIENTE, "io.modelcontextprotocol/clientCapabilities": {}}
        return _resultado(self._enviar({"jsonrpc": "2.0", "id": self.n, "method": metodo, "params": ps}, True))

    def abrir(self) -> None:
        try:
            r = self.pedir("initialize", {"protocolVersion": ANTIGA, "capabilities": {}, "clientInfo": CLIENTE})
        except ErroRemoto:
            self.nova = True  # servidores da geração nova não conhecem ``initialize``
            return
        if r.get("protocolVersion") not in CONHECIDAS:
            raise ErroArqueia("Esta ferramenta usa uma versão do MCP que a Arqueia ainda não conhece.")
        self.versao = r["protocolVersion"]
        self._enviar({"jsonrpc": "2.0", "method": "notifications/initialized"}, False)

    def ferramentas(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        cursor = None
        for _ in range(20):
            r = self.pedir("tools/list", {"cursor": cursor} if cursor else {})
            out += [{"nome": str(t["name"])[:100], "como": str(t.get("description", ""))[:600], "esquema": t.get("inputSchema") or {"type": "object", "properties": {}}} for t in r.get("tools", [])]
            cursor = r.get("nextCursor")
            if not cursor or len(out) > 200:
                break
        return out[:200]

    def chamar(self, nome: str, args: dict[str, Any]) -> str:
        r = self.pedir("tools/call", {"name": nome, "arguments": args})
        texto = "\n".join(str(c.get("text", "")) if c.get("type") == "text" else f"[{c.get('type')}]" for c in r.get("content", []))
        if not texto and r.get("structuredContent") is not None:
            texto = json.dumps(r["structuredContent"], ensure_ascii=False)
        if r.get("isError"):
            raise ErroArqueia(f"A ferramenta respondeu com erro: {texto[:400]}")
        return texto[:20_000]


class McpPrograma(Mcp):
    def __init__(self, comando: str) -> None:
        super().__init__()
        partes = [p.strip('"') for p in shlex.split(comando, posix=False)] if sys.platform == "win32" else shlex.split(comando)
        if not partes:
            raise ErroArqueia("Escreva o comando que inicia a ferramenta.")
        import shutil

        exe = shutil.which(partes[0])
        if not exe:
            raise ErroArqueia(f"Não encontrei o programa {partes[0]} neste computador.")
        try:
            self.p = subprocess.Popen([exe, *partes[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # noqa: S603 (comando aprovado pela pessoa, sem shell)
        except OSError as e:
            raise ErroArqueia(f"Não consegui iniciar {partes[0]}.", repr(e)) from e
        self.fila: queue.Queue[dict[str, Any] | None] = queue.Queue()
        threading.Thread(target=self._ouvir, daemon=True).start()

    def _ouvir(self) -> None:
        assert self.p.stdout
        for linha in self.p.stdout:
            if len(linha) > MAX_RESPOSTA:
                break
            try:
                q = json.loads(linha)
            except ValueError:
                continue
            if isinstance(q, dict):
                self.fila.put(q)
        self.fila.put(None)

    def _escrever(self, corpo: dict[str, Any]) -> None:
        assert self.p.stdin
        try:
            self.p.stdin.write(json.dumps(corpo, ensure_ascii=False).encode() + b"\n")
            self.p.stdin.flush()
        except OSError as e:
            raise ErroArqueia("A ferramenta fechou antes de responder. Confira o comando.") from e

    def _enviar(self, corpo: dict[str, Any], espera: bool) -> dict[str, Any]:
        self._escrever(corpo)
        while espera:
            try:
                q = self.fila.get(timeout=ESPERA)
            except queue.Empty as e:
                raise ErroArqueia("A ferramenta não respondeu em um minuto.") from e
            if q is None:
                raise ErroArqueia("A ferramenta fechou antes de responder. Confira o comando.")
            if q.get("id") == corpo["id"] and "method" not in q:
                return q
            if "method" in q and "id" in q:  # a ferramenta pede algo que não oferecemos
                self._escrever({"jsonrpc": "2.0", "id": q["id"], "error": {"code": -32601, "message": "não disponível"}})
        return {}

    def fechar(self) -> None:
        if self.p.stdin:
            with contextlib.suppress(OSError):
                self.p.stdin.close()
        try:
            self.p.wait(2)
        except subprocess.TimeoutExpired:
            self.p.kill()


class McpEndereco(Mcp):
    def __init__(self, url: str) -> None:
        super().__init__()
        self.url, self.sessao, self.versao = endereco(url), None, None
        self.http = httpx.Client(timeout=ESPERA, follow_redirects=False)

    def _enviar(self, corpo: dict[str, Any], espera: bool) -> dict[str, Any]:
        h = {"Accept": "application/json, text/event-stream"}
        if self.sessao:
            h["MCP-Session-Id"] = self.sessao
        if self.nova or self.versao:
            h["MCP-Protocol-Version"] = NOVA if self.nova else str(self.versao)
        if self.nova:
            h["Mcp-Method"] = corpo["method"]
            if "name" in corpo.get("params", {}):
                h["Mcp-Name"] = corpo["params"]["name"]
        try:
            with self.http.stream("POST", self.url, json=corpo, headers=h) as r:
                if r.status_code == 401:
                    raise ErroArqueia("O serviço exige identificação, e a Arqueia ainda não guarda senhas de ferramentas.")
                if r.status_code >= 400 and corpo["method"] == "initialize":
                    raise ErroRemoto(r.status_code, "recusou o início")
                if r.status_code >= 300:
                    raise ErroArqueia(f"O serviço respondeu com o código {r.status_code}.")
                self.sessao = r.headers.get("mcp-session-id", self.sessao)
                return _ler_corpo(r, corpo["id"]) if espera else {}
        except httpx.HTTPError as e:
            raise ErroArqueia("Não consegui falar com esse endereço. Confira se ele está certo e no ar.", repr(e)) from e
        except ValueError as e:
            raise ErroArqueia("O endereço respondeu algo que não é MCP.", repr(e)) from e

    def fechar(self) -> None:
        self.http.close()


# ---------------------------------------------------------------- A2A
_FIM = {"completed", "failed", "canceled", "rejected", "input-required", "auth-required"}


def _estado(s: str) -> str:
    return s.removeprefix("TASK_STATE_").lower().replace("_", "-")


def _partes(ps: list[dict[str, Any]] | None) -> str:
    return "\n".join(str(p["text"]) for p in ps or [] if "text" in p)


def _texto_a2a(r: dict[str, Any]) -> tuple[str, str, str | None]:
    """(texto, estado, id da tarefa) nas duas versões do padrão."""
    if "message" in r and "status" not in r:
        r = r["message"]
    if "parts" in r:
        return _partes(r["parts"]), "completed", None
    t = r.get("task", r)
    st = t.get("status") or {}
    texto = "\n".join(filter(None, (_partes(a.get("parts")) for a in t.get("artifacts") or []))) or _partes((st.get("message") or {}).get("parts"))
    return texto, _estado(str(st.get("state", "unknown"))), t.get("id")


class A2a:
    def __init__(self, base: str) -> None:
        self.base = endereco(base)
        self.http = httpx.Client(timeout=ESPERA, follow_redirects=False)
        self.n = 0

    def _json(self, metodo: str, url: str, **x: Any) -> dict[str, Any]:
        try:
            with self.http.stream(metodo, url, **x) as r:
                if r.status_code >= 300:
                    raise ErroArqueia(f"O agente A2A respondeu com o código {r.status_code}.")
                q = _ler_corpo(r, self.n)
        except httpx.HTTPError as e:
            raise ErroArqueia("Não consegui falar com o agente A2A. Confira se o endereço está certo e no ar.", repr(e)) from e
        except ValueError as e:
            raise ErroArqueia("O endereço respondeu algo que não é A2A.", repr(e)) from e
        if not isinstance(q, dict):
            raise ErroArqueia("O endereço respondeu algo que não é A2A.")
        return q

    def cartao(self) -> dict[str, Any]:
        """Quem é o outro agente e por onde falar com ele. O endereço da conversa tem de ser do mesmo servidor."""
        url = self.base if self.base.endswith(".json") else self.base.rstrip("/") + "/.well-known/agent-card.json"
        c = self._json("GET", url)
        i = next((q for q in c.get("supportedInterfaces") or [] if q.get("protocolBinding") == "JSONRPC"), None)
        if i:
            alvo, self.v1 = i["url"], str(i.get("protocolVersion", "1.0")).startswith("1")
        elif c.get("url"):
            alvo, self.v1 = c["url"], False
        else:
            raise ErroArqueia("O agente A2A não oferece uma forma de conversa que a Arqueia conheça (JSON-RPC).")
        self.alvo = endereco(urljoin(url, alvo))
        if urlsplit(self.alvo).netloc != urlsplit(url).netloc:
            raise ErroArqueia(f"O cartão do agente manda a conversa para outro servidor, {urlsplit(self.alvo).netloc}. Por segurança, não segui. Use o endereço dele direto.")
        return {"nome": str(c.get("name", "Agente A2A"))[:80], "como": str(c.get("description", ""))[:400], "sabe": [str(s.get("name", ""))[:80] for s in (c.get("skills") or [])[:12]]}

    def _pedir(self, metodo: str, params: dict[str, Any]) -> dict[str, Any]:
        self.n += 1
        r = self._json("POST", self.alvo, json={"jsonrpc": "2.0", "id": self.n, "method": metodo, "params": params}, headers={"A2A-Version": "1.0" if self.v1 else "0.3", "Accept": "application/json"})
        try:
            return _resultado(r)
        except ErroRemoto as e:
            raise ErroArqueia(f"O agente A2A recusou: {e}") from e

    def perguntar(self, texto: str) -> str:
        import time

        self.cartao()
        m: dict[str, Any] = {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": texto}]}
        if not self.v1:
            m = {**m, "kind": "message", "role": "user", "parts": [{"kind": "text", "text": texto}]}
        saiu, estado, tid = _texto_a2a(self._pedir("SendMessage" if self.v1 else "message/send", {"message": m}))
        fim = time.monotonic() + ESPERA
        while estado not in _FIM and tid and time.monotonic() < fim:
            time.sleep(1)
            saiu, estado, tid = _texto_a2a(self._pedir("GetTask" if self.v1 else "tasks/get", {"id": tid}))
        if estado in ("failed", "rejected", "canceled"):
            raise ErroArqueia(f"O agente A2A não concluiu o pedido. {saiu[:300]}")
        if estado not in _FIM:
            raise ErroArqueia("O agente A2A ainda não terminou. Tente de novo mais tarde.")
        if estado == "input-required":
            saiu = f"Ele precisa de mais informação: {saiu}"
        return (saiu or "Ele respondeu sem texto.")[:20_000]

    def fechar(self) -> None:
        self.http.close()


# ---------------------------------------------------------------- Ollama
OLLAMA = "http://127.0.0.1:11434"
AMPLO = 16384  # tokens de contexto, quando o pedido não cabe no que o Ollama abriu
MAXIMO = 4096  # tokens por resposta, como no motor da Arqueia. Sem limite, um modelo que se repete prende a conversa


_amplos: set[tuple[str, str]] = set()


def ollama_modelos(base: str = OLLAMA) -> list[str] | None:
    """Modelos instalados, ou ``None`` se o Ollama não estiver no ar."""
    try:
        r = httpx.get(f"{base}/api/tags", timeout=1.5, trust_env=False)
        return [m["name"] for m in r.json().get("models", [])]
    except (httpx.HTTPError, ValueError, KeyError):
        return None


def ollama_conversa(modelo: str, falas: list[dict[str, Any]], ferramentas: list[dict[str, Any]], base: str = OLLAMA, *, pensar: bool = False) -> tuple[dict[str, Any], list[int] | None]:
    """(resposta, [tokens lidos, tokens escritos]). A contagem é a do próprio Ollama, e pode faltar."""
    opcoes = {"num_predict": MAXIMO, **({"num_ctx": AMPLO} if (base, modelo) in _amplos else {})}
    corpo = {"model": modelo, "messages": falas, "tools": ferramentas, "stream": False, "think": pensar, "options": opcoes}

    def pedir() -> httpx.Response:
        return httpx.post(f"{base}/api/chat", json=corpo, timeout=httpx.Timeout(600, connect=3), trust_env=False)

    try:
        r = pedir()
        if r.status_code == 400 and "support thinking" in r.text:  # nem todo modelo tem raciocínio para ligar
            del corpo["think"]
            r = pedir()
        if r.status_code == 400 and "context size" in r.text and "num_ctx" not in opcoes:
            _amplos.add((base, modelo))  # vale para os próximos pedidos, para o modelo não ser aberto de novo a cada um
            opcoes["num_ctx"] = AMPLO
            r = pedir()
    except httpx.HTTPError as e:
        raise ErroArqueia("O Ollama não respondeu. Abra o Ollama neste computador ou ligue outro núcleo ao agente.", repr(e)) from e
    if r.status_code == 404:
        raise ErroArqueia(f"O Ollama não tem o modelo {modelo}. Baixe com: ollama pull {modelo}")
    if r.status_code == 400 and "context size" in r.text:
        raise ErroArqueia("O pedido e os dados não cabem no contexto do modelo. Ligue menos blocos ao agente ou apague a conversa.", r.text[:300])
    if r.status_code != 200:
        raise ErroArqueia(f"O Ollama recusou o pedido: {r.text[:300]}")
    d = r.json()
    conta = [d.get("prompt_eval_count"), d.get("eval_count")]
    m = d["message"]
    if d.get("done_reason") == "length" and not m.get("tool_calls"):
        m["content"] = f"{m.get('content') or ''}\n\n(A resposta ficou longa demais e foi cortada aqui.)".strip()
    return m, conta if all(isinstance(n, int) for n in conta) else None
