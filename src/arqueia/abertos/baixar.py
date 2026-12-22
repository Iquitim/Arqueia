"""Traz arquivos grandes: mostra o andamento, pausa, continua de onde parou e só aceita o que confere com o SHA-256."""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from arqueia.erros import ErroArqueia

# Só estes endereços, também depois de um redirecionamento.
CASAS = ("huggingface.co", "hf.co", "github.com", "githubusercontent.com", "uci.edu", "bcb.gov.br")
CLIENTE = {"User-Agent": "Arqueia"}
PEDACO, FOLGA = 1 << 20, 2 << 30
TENTATIVAS, ESPERA = 8, 1.0
ATIVOS = ("na fila", "baixando", "conferindo", "preparando")


def gb(n: float) -> str:
    """Como o Windows mostra: 1 GB são 1024 MB."""
    return f"{n / 2**30:.1f} GB".replace(".", ",") if n >= 2**30 else f"{n / 2**20:.0f} MB"


@dataclass(frozen=True)
class Arquivo:
    url: str
    destino: Path
    tamanho: int
    sha256: str

    @property
    def parte(self) -> Path:
        return self.destino.with_name(self.destino.name + ".parte")

    @property
    def tem(self) -> int:
        """Bytes que já estão no disco, prontos ou pela metade."""
        for p in (self.destino, self.parte):
            if p.is_file():
                return p.stat().st_size
        return 0


def casa_conhecida(url: str) -> bool:
    p = urlsplit(url)
    return p.scheme == "https" and not p.username and any(p.hostname == c or (p.hostname or "").endswith("." + c) for c in CASAS)


def cliente(espera: float = 30.0) -> httpx.Client:
    """Segue redirecionamentos, mas recusa sair das casas conhecidas."""

    def confere(r: httpx.Request) -> None:
        if not casa_conhecida(str(r.url)):
            raise ErroArqueia(f"O endereço {r.url.host} não está na lista de origens da Arqueia. Nada foi baixado dele.")

    return httpx.Client(follow_redirects=True, timeout=httpx.Timeout(espera, connect=10), headers=CLIENTE, event_hooks={"request": [confere]})


class Parou(Exception):
    pass


@dataclass
class Baixa:
    """Um pedido de download, com um ou mais arquivos. ``depois`` roda quando tudo confere."""

    id: str
    nome: str
    arquivos: list[Arquivo]
    depois: Callable[[Baixa], None] | None = None
    estado: str = "na fila"
    motivo: str = ""
    velocidade: float = 0.0
    passo: str = ""  # o que ``depois`` está fazendo
    parar: threading.Event = field(default_factory=threading.Event)

    @property
    def total(self) -> int:
        return sum(a.tamanho for a in self.arquivos)

    def ver(self) -> dict[str, Any]:
        feito = min(self.total, sum(a.tem for a in self.arquivos))
        falta = (self.total - feito) / self.velocidade if self.velocidade > 0 and self.estado == "baixando" else None
        return {"id": self.id, "nome": self.nome, "estado": self.estado, "motivo": self.motivo, "passo": self.passo, "feito": feito, "total": self.total, "velocidade": round(self.velocidade), "falta": falta}

    def rodar(self, abrir: Callable[[], httpx.Client] = cliente) -> None:
        try:
            self._espaco()
            with abrir() as c:
                for a in self.arquivos:
                    if not a.destino.is_file():
                        self._um(c, a)
            if self.depois:
                self.estado = "preparando"
                self.depois(self)
            self.estado = "concluído"
        except Parou:
            self.estado = "pausado"
        except ErroArqueia as e:
            self.estado, self.motivo = "falhou", e.mensagem
        except OSError as e:
            self.estado, self.motivo = "falhou", f"Não consegui gravar no disco: {e.strerror or e}."
        except Exception as e:
            self.estado, self.motivo = "falhou", f"Algo deu errado: {e}"
        finally:
            self.velocidade = 0.0

    def _espaco(self) -> None:
        if not self.arquivos:
            return
        pasta = self.arquivos[0].destino.parent
        pasta.mkdir(parents=True, exist_ok=True)
        falta = self.total - sum(a.tem for a in self.arquivos)
        livre = shutil.disk_usage(pasta).free
        if falta > 0 and livre < falta + FOLGA:
            raise ErroArqueia(f"Falta espaço no disco. São precisos {gb(falta + FOLGA)}, e há {gb(livre)} livres.")

    def _um(self, c: httpx.Client, a: Arquivo) -> None:
        a.destino.parent.mkdir(parents=True, exist_ok=True)
        falhas = 0
        while (tem := a.parte.stat().st_size if a.parte.is_file() else 0) < a.tamanho:
            self.estado = "baixando"
            with contextlib.suppress(httpx.HTTPError):
                self._pedaco(c, a, tem)
            # A origem às vezes corta no meio sem avisar. Enquanto andar, continua.
            andou = (a.parte.stat().st_size if a.parte.is_file() else 0) > tem
            falhas = 0 if andou else falhas + 1
            if falhas >= TENTATIVAS:
                raise ErroArqueia("A internet caiu ou a origem não respondeu. O que já veio está guardado: use Continuar.")
            if not andou and self.parar.wait(min(20, ESPERA * 2**falhas)):
                raise Parou
        self.estado, self.velocidade = "conferindo", 0.0
        if a.parte.stat().st_size != a.tamanho or self._soma(a.parte) != a.sha256:
            a.parte.unlink(missing_ok=True)
            raise ErroArqueia("O arquivo que chegou não é igual ao original, e foi descartado. Baixe de novo.")
        a.parte.replace(a.destino)

    def _pedaco(self, c: httpx.Client, a: Arquivo, tem: int) -> None:
        with c.stream("GET", a.url, headers={"Range": f"bytes={tem}-"} if tem else {}) as r:
            if r.status_code in (401, 403, 404, 410):
                raise ErroArqueia(f"A origem não entrega mais este arquivo (resposta {r.status_code}).")
            if r.status_code not in (200, 206):
                return
            continua = r.status_code == 206 and r.headers.get("content-range", "").startswith(f"bytes {tem}-")
            escrito = tem if continua else 0
            marca, desde = time.monotonic(), 0
            with a.parte.open("ab" if continua else "wb") as f:
                for b in r.iter_bytes(PEDACO):
                    if self.parar.is_set():
                        raise Parou
                    if escrito + len(b) > a.tamanho:
                        raise ErroArqueia("A origem mandou mais do que o esperado. O download foi interrompido.")
                    f.write(b)
                    escrito += len(b)
                    desde += len(b)
                    if (dt := time.monotonic() - marca) >= 1:
                        self.velocidade = desde / dt if not self.velocidade else 0.6 * self.velocidade + 0.4 * desde / dt
                        marca, desde = time.monotonic(), 0

    def _soma(self, p: Path) -> str:
        h = hashlib.sha256()
        with p.open("rb") as f:
            while b := f.read(8 * PEDACO):
                if self.parar.is_set():
                    raise Parou
                h.update(b)
        return h.hexdigest()


class Baixas:
    """As baixas em andamento. Duas por vez: mais que isso só divide a mesma internet."""

    def __init__(self, abrir: Callable[[], httpx.Client] = cliente) -> None:
        self.todas: dict[str, Baixa] = {}
        self._abrir, self._vagas, self._trava, self._fechada = abrir, threading.Semaphore(2), threading.Lock(), False

    def comecar(self, b: Baixa) -> Baixa:
        for a in b.arquivos:
            if not casa_conhecida(a.url):
                raise ErroArqueia("Este endereço não está na lista de origens da Arqueia.")
        with self._trava:
            if self._fechada:
                raise ErroArqueia("O programa está fechando.")
            velha = self.todas.get(b.id)
            if velha and velha.estado in ATIVOS:
                return velha
            self.todas[b.id] = b

        def ir() -> None:
            with self._vagas:
                if b.parar.is_set():
                    b.estado = "pausado"
                else:
                    b.rodar(self._abrir)

        threading.Thread(target=ir, daemon=True, name=f"baixa-{b.id}").start()
        return b

    def pausar(self, qual: str) -> None:
        if b := self.todas.get(qual):
            b.parar.set()

    def esquecer(self, qual: str, espera: float = 5.0) -> None:
        """Desiste: para e apaga o que veio pela metade."""
        b = self.todas.pop(qual, None)
        if not b:
            return
        b.parar.set()
        fim = time.monotonic() + espera
        while b.estado in ATIVOS and time.monotonic() < fim:
            time.sleep(0.05)
        for a in b.arquivos:
            a.parte.unlink(missing_ok=True)

    def ativa(self, qual: str) -> bool:
        b = self.todas.get(qual)
        return bool(b and b.estado in ATIVOS)

    def fechar(self) -> None:
        self._fechada = True
        for b in self.todas.values():
            b.parar.set()
