"""Rodar aqui: o projeto gerado conversa dentro do ambiente do framework, em um processo separado (RF-1121 a 1125)."""

from __future__ import annotations

import contextlib
import hashlib
import json
import shutil
import subprocess
import threading
import time
from collections import deque
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx

from arqueia.abertos.complemento import Separado, ambiente
from arqueia.abertos.motor import junto
from arqueia.agente import llm
from arqueia.agente.llm import Resposta
from arqueia.erros import ErroArqueia
from arqueia.frameworks.contrato import Desenho, Tradutor
from arqueia.frameworks.ponte import Falar, Ponte

ABRIR = 180  # segundos: os maiores levam perto de vinte, e o antivírus dobra isso na primeira vez


def por_servico(url: str, chave: str, modelo: str) -> Falar:
    """Um LLM de fora, com a chave da pessoa. Ela fica na memória da Arqueia: o framework não a recebe, e o projeto não a leva."""
    base = url.strip().rstrip("/")
    u = httpx.URL(base) if base else None
    if u is None or not u.host or not (u.scheme == "https" or u.host in ("localhost", "127.0.0.1")):
        raise ErroArqueia("O endereço precisa começar com https://, a não ser que seja deste computador.")
    if not modelo.strip():
        raise ErroArqueia("Diga o nome do modelo.")

    def falar(_: str, falas: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Resposta:
        try:
            r = httpx.post(f"{base}/chat/completions", json={"model": modelo.strip(), "messages": falas, **({"tools": tools} if tools else {})}, headers={"authorization": f"Bearer {chave.strip()}"}, timeout=300)
            d = r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise ErroArqueia("O serviço não respondeu. Confira o endereço e a internet.", str(e)) from e
        if r.status_code >= 400 or "choices" not in d:
            erro = d.get("error") if isinstance(d, dict) else None
            raise ErroArqueia(f"O serviço recusou o pedido: {str(erro.get('message') if isinstance(erro, dict) else erro or r.status_code)[:300]}")
        m, uso = d["choices"][0]["message"], d.get("usage") or {}
        return Resposta(str(m.get("content") or ""), {"role": "assistant", "content": m.get("content"), **({"tool_calls": m["tool_calls"]} if m.get("tool_calls") else {})}, conta=[int(uso.get("prompt_tokens") or 0), int(uso.get("completion_tokens") or 0)])

    return falar


def por_aqui(ab: Any, fila: Any, modelos: dict[str, tuple[str, str]]) -> Falar:
    """O LLM do desenho, no motor da Arqueia ou no Ollama. ``modelos``: nome no .env → (modelo, ajuste). Sem raciocínio, que faria cada passo demorar."""

    def falar(nome: str, falas: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Resposta:
        ref, ajuste = modelos.get(nome) or next(iter(modelos.values()))
        if not ab.e_aberto(ref):
            return llm.pedir_ollama(ref, [_abrir(f) for f in falas], tools)
        with fila:
            r = llm.pedir_aberto(ab, ref, falas, tools, ab.adaptador(ajuste, ref), False, lambda: False)
        if r is None:
            raise ErroArqueia("A resposta foi interrompida.")
        return r

    return falar


def _abrir(fala: dict[str, Any]) -> dict[str, Any]:
    """O Ollama quer os argumentos de cada chamada como objeto, e não como texto."""
    if not fala.get("tool_calls"):
        return fala
    return {**fala, "tool_calls": [{**c, "function": {**c["function"], "arguments": llm.argumentos(c["function"].get("arguments") or "{}") or {}}} for c in fala["tool_calls"]]}


class Corrida:
    """Um projeto aberto em um framework. Serve para vários pedidos, enquanto o desenho e o LLM não mudarem."""

    def __init__(self, t: Tradutor, amb: Separado, d: Desenho, arquivos: dict[str, str | bytes], falar: Falar, pasta: Path, limites: tuple[int, int], extra: dict[str, str]) -> None:
        self.t, self.pasta, self.minutos = t, pasta, limites[0]
        self.trava, self.estado, self.pedido, self.erro, self.saida, self.detalhe = threading.Lock(), "abrindo", "", "", "", ""
        self.comecou = self.acabou = time.monotonic()
        self.ponte = Ponte(falar, {a.nome: (a.id, a.no) for a in d.agentes}, {x.nome: (x.no, x.rotulo) for x in d.funcoes} | {f"{q}_{a.var}": (a.no, a.nome) for a in d.agentes for q in ("perguntar", "passar_para")} | {a.var: (a.no, a.nome) for a in d.agentes}, limites[1])
        shutil.rmtree(pasta, ignore_errors=True)
        for nome, dado in arquivos.items():
            f = pasta / nome
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(dado if isinstance(dado, bytes) else dado.encode())
        (pasta / "_rodar.py").write_text((files("arqueia.frameworks.textos") / "rodar.py").read_text(encoding="utf-8"), encoding="utf-8")
        env = ambiente(**t.ambiente, **extra, **{l.ambiente: l.var for l in d.llms}, LLM_URL=f"{self.ponte.base}/v1", LLM_CHAVE=self.ponte.chave, PONTE=self.ponte.base, FERRAMENTAS=json.dumps([x.nome for x in d.funcoes]), PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", NO_PROXY="127.0.0.1,localhost", OPENAI_API_KEY="nenhuma")
        self.p = subprocess.Popen([str(amb.python), "_rodar.py"], cwd=pasta, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # noqa: S603 (código gerado pela Arqueia, no Python separado)
        self._job = junto(self.p)
        self._disse: deque[str] = deque(maxlen=80)
        threading.Thread(target=self._ouvir, daemon=True, name=f"framework-{t.id}").start()

    def _ouvir(self) -> None:
        for l in self.p.stdout or ():
            self._disse.append(l)
        with self.ponte.trava:
            self.ponte.trava.notify_all()

    @property
    def viva(self) -> bool:
        return self.p.poll() is None and not self.ponte.parada

    def _esperar(self, ate: Any, segundos: float) -> bool:
        fim = time.monotonic() + segundos
        with self.ponte.trava:
            while not ate() and self.viva and time.monotonic() < fim:
                self.ponte.trava.wait(0.5)
            return bool(ate())

    def perguntar(self, texto: str) -> None:
        """Começa a responder e volta logo. A tela acompanha por ``ver``."""
        with self.trava:
            if self.pedido and self.estado in ("abrindo", "trabalhando"):
                raise ErroArqueia(f"O {self.t.nome} ainda está respondendo ao pedido anterior.")
            self.estado, self.pedido, self.erro, self.saida, self.detalhe = "abrindo" if not self.ponte.pronto else "trabalhando", texto, "", "", ""
        threading.Thread(target=self._um, args=(texto,), daemon=True).start()

    def _um(self, texto: str) -> None:
        q = self.ponte
        try:
            if not self._esperar(lambda: q.pronto or q.falha, ABRIR) or q.falha:
                f = q.falha or {}
                raise ErroArqueia(f"O {self.t.nome} não conseguiu abrir o projeto. {f.get('erro', '')}".strip(), str(f.get("detalhe") or "".join(self._disse))[-3000:])
            q.novo_pedido()
            self.estado, self.comecou = "trabalhando", time.monotonic()
            assert self.p.stdin
            self.p.stdin.write(json.dumps(texto) + "\n")
            self.p.stdin.flush()
            if not self._esperar(lambda: q.resposta, 60 * self.minutos):
                if q.parada:
                    raise ErroArqueia("O pedido foi interrompido.")
                self.fechar()
                raise ErroArqueia(f"A equipe passou do limite de {self.minutos} minutos." if self.p.poll() is None else f"O {self.t.nome} parou no meio.", "".join(self._disse)[-3000:])
            r = q.resposta or {}
            if r.get("erro"):
                raise ErroArqueia(f"O {self.t.nome} não terminou: {r['erro']}", str(r.get("detalhe", "")))
            self.saida, self.estado = str(r.get("texto") or "Ele não respondeu nada."), "pronto"
        except ErroArqueia as e:
            self.erro, self.detalhe, self.estado = e.mensagem, e.detalhe or "", "falhou"
        except OSError as e:
            self.erro, self.detalhe, self.estado = f"O {self.t.nome} fechou antes de responder.", str(e), "falhou"
        self.acabou = time.monotonic()

    def ver(self) -> dict[str, Any]:
        with self.ponte.trava:
            passos = [dict(p) for p in self.ponte.passos] if self.estado != "abrindo" else []
        leu, escreveu = sum(p.get("leu", 0) for p in passos), sum(p.get("escreveu", 0) for p in passos)
        ate = time.monotonic() if self.estado == "trabalhando" else self.acabou
        return {"framework": self.t.id, "estado": self.estado, "pedido": self.pedido, "resposta": self.saida, "erro": self.erro, "detalhe": self.detalhe, "passos": passos, "leu": leu, "escreveu": escreveu, "segundos": round(max(0.0, ate - self.comecou), 1) if self.estado != "abrindo" else 0}

    def fechar(self) -> None:
        self.ponte.fechar()
        if self.p.poll() is None:
            self.p.kill()
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.p.wait(10)
        shutil.rmtree(self.pasta, ignore_errors=True)


def assinatura(arquivos: dict[str, str | bytes], *mais: str) -> str:
    """Muda quando o projeto ou o LLM mudam: aí é preciso abrir de novo."""
    h = hashlib.sha256()
    for n, x in sorted(arquivos.items()):
        h.update(n.encode() + b"\0" + (x if isinstance(x, bytes) else x.encode()) + b"\0")
    h.update("\0".join(mais).encode())
    return h.hexdigest()
