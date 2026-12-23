"""Projetos em pastas: grafo, dados, versões e pacotes para levar a outro computador."""

from __future__ import annotations

import io
import re
import shutil
import threading
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.dominio.grafo import Grafo
from arqueia.erros import ErroArqueia, NaoAchado

FORMATO = 1
_ID = re.compile(r"^[a-z0-9]{8,32}$")
_NOME_ARQ = re.compile(r"^(projeto\.json|conversa\.json|equipe/[A-Za-z0-9_-]{1,40}(-prova\.json|\.jsonl)|dados/[a-z0-9]{8,64}\.(npz|txt|json)|versoes/[A-Za-z0-9_-]{1,40}/\d{1,6}/(modelo\.json|pesos\.npz))$")
ELO = "arquivo.json"  # em que arquivo .arqueia o projeto foi salvo; só deste computador
MAX_PACOTE, MAX_ITENS = 2 * 1024**3, 20_000


def agora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def nome_limpo(nome: str, padrao: str = "Projeto sem nome") -> str:
    return re.sub(r"[\x00-\x1f]+", " ", nome or "").strip()[:120] or padrao


class Deposito:
    def __init__(self, raiz: Path) -> None:
        self.raiz = raiz
        self.trava = threading.RLock()
        raiz.mkdir(parents=True, exist_ok=True)

    def pasta(self, pid: str) -> Path:
        if not _ID.match(pid) or not (self.raiz / pid / "projeto.json").is_file():
            raise NaoAchado("Este projeto não existe mais.")
        return self.raiz / pid

    # ------------------------------------------------------------ projetos
    def listar(self) -> list[dict[str, Any]]:
        out = []
        for d in self.raiz.iterdir():
            if _ID.match(d.name) and (d / "projeto.json").is_file():
                try:
                    p = aq.ler_json(d / "projeto.json")
                    tipos = [n["tipo"] for n in p["nos"]]
                    out.append({"id": d.name, "nome": p["nome"], "alterado": p["alterado"], "modelos": sum(t.startswith("cap_") for t in tipos), "blocos": sum(not n.get("pai") for n in p["nos"])})
                except (ErroArqueia, KeyError, TypeError):
                    out.append({"id": d.name, "nome": "Projeto estragado", "alterado": "", "estragado": True})
        return sorted(out, key=lambda p: p["alterado"], reverse=True)

    def criar(self, nome: str, grafo: Grafo | None = None) -> str:
        pid = uuid.uuid4().hex[:16]
        self._gravar(pid, {"formato": FORMATO, "nome": nome_limpo(nome), "criado": agora(), "alterado": agora(), **self._corpo(grafo or Grafo()), "usos": {}})
        return pid

    @staticmethod
    def _corpo(g: Grafo) -> dict[str, Any]:
        d = g.model_dump(exclude_none=True)
        return {"nos": d["nos"], "fios": d["fios"]}

    def _gravar(self, pid: str, p: dict[str, Any]) -> None:
        aq.gravar_json(self.raiz / pid / "projeto.json", p)

    def ler(self, pid: str) -> dict[str, Any]:
        p = aq.ler_json(self.pasta(pid) / "projeto.json")
        if p.get("formato", 0) > FORMATO:
            raise ErroArqueia("Este projeto foi feito em uma versão mais nova da Arqueia. Atualize o programa para abrir.")
        return p

    def grafo(self, pid: str) -> Grafo:
        p = self.ler(pid)
        return Grafo(nos=p["nos"], fios=p["fios"]).conferir_forma()

    def mudar(self, pid: str, **campos: Any) -> None:
        with self.trava:
            self._gravar(pid, {**self.ler(pid), **campos, "alterado": agora()})

    def gravar_grafo(self, pid: str, g: Grafo) -> None:
        g.conferir_forma()
        self.mudar(pid, **self._corpo(g))

    def usar(self, pid: str, cap: str, n: int) -> None:
        with self.trava:
            self.versao(pid, cap, n)
            self.mudar(pid, usos={**self.ler(pid)["usos"], cap: n})

    def duplicar(self, pid: str) -> str:
        novo = uuid.uuid4().hex[:16]
        shutil.copytree(self.pasta(pid), self.raiz / novo, ignore=shutil.ignore_patterns("pontos", "*.tmp", ELO))
        self.mudar(novo, nome=nome_limpo(f"{self.ler(novo)['nome']} (cópia)"), criado=agora())
        return novo

    def excluir(self, pid: str) -> None:
        if not _ID.match(pid) or not (self.raiz / pid).is_dir():
            raise NaoAchado("Este projeto não existe mais.")
        shutil.rmtree(self.raiz / pid)

    # ------------------------------------------------------------ dados
    def guardar_dado(self, pid: str, dado: bytes, ext: str) -> str:
        """O nome é o resumo do conteúdo: o mesmo arquivo não ocupa espaço duas vezes, e um dado nunca muda por baixo de uma versão."""
        nome = f"{aq.resumo(dado)[:24]}.{ext}"
        destino = self.pasta(pid) / "dados" / nome
        if not destino.is_file():
            aq.gravar(destino, dado)
        return nome

    def dado(self, pid: str, nome: str) -> Path:
        if not _NOME_ARQ.match(f"dados/{nome}"):
            raise NaoAchado("Este arquivo de dados não existe.")
        p = self.pasta(pid) / "dados" / nome
        if not p.is_file():
            raise NaoAchado("Os dados deste bloco não estão mais no projeto. Escolha o arquivo de novo.")
        return p

    # ------------------------------------------------------------ versões
    def _versoes(self, pid: str, cap: str) -> Path:
        if not re.match(r"^[A-Za-z0-9_-]{1,40}$", cap):
            raise NaoAchado("Este modelo não existe.")
        return self.pasta(pid) / "versoes" / cap

    def numeros(self, pid: str, cap: str) -> list[int]:
        d = self._versoes(pid, cap)
        return sorted(int(v.name) for v in d.iterdir() if v.name.isdigit() and (v / "modelo.json").is_file()) if d.is_dir() else []

    def guardar_versao(self, pid: str, cap: str, ficha: dict[str, Any], pesos: dict[str, np.ndarray]) -> int:
        with self.trava:
            n = max([0, *self.numeros(pid, cap)]) + 1
            dado = aq.empacotar(pesos)
            d = self._versoes(pid, cap) / str(n)
            aq.gravar(d / "pesos.npz", dado)
            aq.gravar_json(d / "modelo.json", {**ficha, "n": n, "criado": agora(), "sha256": aq.resumo(dado)})  # por último: sem ele, a versão não existe
            if cap not in self.ler(pid)["usos"]:
                self.usar(pid, cap, n)
            return n

    def versao(self, pid: str, cap: str, n: int) -> dict[str, Any]:
        f = self._versoes(pid, cap) / str(int(n)) / "modelo.json"
        if not f.is_file():
            raise NaoAchado("Esta versão não existe mais.")
        return aq.ler_json(f)

    def pesos(self, pid: str, cap: str, n: int) -> dict[str, np.ndarray]:
        ficha = self.versao(pid, cap, n)
        dado = (self._versoes(pid, cap) / str(int(n)) / "pesos.npz").read_bytes()
        if aq.resumo(dado) != ficha["sha256"]:
            raise ErroArqueia("Os pesos desta versão foram alterados fora da Arqueia e não serão usados. Escolha outra versão ou treine de novo.")
        return aq.desempacotar(dado)

    def apagar_versao(self, pid: str, cap: str, n: int) -> None:
        if self.ler(pid)["usos"].get(cap) == n:
            raise ErroArqueia("Esta versão está em uso no fluxo. Escolha outra antes de apagar.")
        self.versao(pid, cap, n)
        shutil.rmtree(self._versoes(pid, cap) / str(n))

    # ------------------------------------------------------------ pacotes
    def arquivos(self, pid: str) -> list[tuple[str, Path]]:
        """O que faz parte do projeto e vai no pacote: nome lá dentro e lugar no disco."""
        d = self.pasta(pid)
        return [(n, f) for f in sorted(d.rglob("*")) if f.is_file() and _NOME_ARQ.match(n := f.relative_to(d).as_posix())]

    def exportar(self, pid: str) -> bytes:
        s = io.BytesIO()
        with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
            for nome, f in self.arquivos(pid):
                z.write(f, nome)
        return s.getvalue()

    def importar(self, dado: bytes) -> str:
        """Só aceita os arquivos que a própria Arqueia escreve, com nomes conhecidos. Nada é executado."""
        try:
            z = zipfile.ZipFile(io.BytesIO(dado))
        except zipfile.BadZipFile as e:
            raise ErroArqueia("Este arquivo não é um projeto da Arqueia.") from e
        with z:
            itens = [i for i in z.infolist() if not i.is_dir()]
            if len(itens) > MAX_ITENS or sum(i.file_size for i in itens) > MAX_PACOTE:
                raise ErroArqueia("O pacote é grande demais para ser um projeto.")
            for i in itens:
                if not _NOME_ARQ.match(i.filename) or ".." in PurePosixPath(i.filename).parts:
                    raise ErroArqueia("O pacote tem um arquivo que não pertence a um projeto da Arqueia, e por isso foi recusado.", i.filename)
            if "projeto.json" not in {i.filename for i in itens}:
                raise ErroArqueia("Este arquivo não é um projeto da Arqueia.")
            pid = uuid.uuid4().hex[:16]
            raiz = self.raiz / pid
            try:
                for i in itens:
                    aq.gravar(raiz / i.filename, z.read(i))
                p = self.ler(pid)
                Grafo(nos=p["nos"], fios=p["fios"]).conferir_forma()
                self.mudar(pid, nome=nome_limpo(str(p["nome"])), usos={str(k): int(v) for k, v in p.get("usos", {}).items()})
            except Exception as e:
                shutil.rmtree(raiz, ignore_errors=True)
                if isinstance(e, ErroArqueia):
                    raise
                raise ErroArqueia("O projeto dentro do pacote está estragado.", repr(e)) from e
        return pid
