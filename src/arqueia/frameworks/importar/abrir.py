"""Os arquivos de texto de uma pasta ou de um zip, com limites. O original não é tocado (RF-1137)."""

from __future__ import annotations

import io
import json
import os
import posixpath
import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import BinaryIO

from arqueia.erros import ErroArqueia

LE = (".py", ".ipynb", ".yaml", ".yml", ".json", ".toml", ".md", ".txt", ".csv", ".jinja", ".j2")
PULA = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "site-packages", ".tox", "dist", "build", ".idea", ".vscode", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
MAX_ARQUIVOS, MAX_UM, MAX_TUDO = 1500, 2 << 20, 24 << 20
MAX_ZIP = 60 << 20
VAZIO = "Não achei nenhum arquivo de Python, YAML ou JSON para ler."


def quer(nome: str) -> bool:
    p = nome.replace("\\", "/").split("/")
    return p[-1].lower().endswith(LE) and not any(q in PULA for q in p[:-1]) or p[-1] == "pesos.npz" and len(p) >= 3 and p[-3] == "modelos"


def _segue(nome: str) -> str:
    """O caminho dentro do projeto, sem subir para fora dele."""
    n = posixpath.normpath(nome.replace("\\", "/")).lstrip("/")
    if n.startswith("..") or ":" in n:
        raise ErroArqueia("Este projeto aponta para fora da própria pasta. Não abri nada.")
    return n


class Juntos:
    def __init__(self) -> None:
        self.dados: dict[str, bytes] = {}
        self.total = 0

    def por(self, nome: str, dado: bytes) -> None:
        self.total += len(dado)
        if len(self.dados) >= MAX_ARQUIVOS or self.total > MAX_TUDO:
            raise ErroArqueia(f"Este projeto é grande demais para abrir de uma vez: passa de {MAX_ARQUIVOS} arquivos ou de {MAX_TUDO >> 20} MB de texto. Escolha a pasta de um exemplo só.")
        self.dados[_segue(nome)] = dado


def pasta(onde: Path) -> dict[str, bytes]:
    j = Juntos()
    if onde.is_file():
        return do_arquivo(onde.name, onde.read_bytes())
    for d, subs, nomes in os.walk(onde, followlinks=False):
        subs[:] = sorted(s for s in subs if s not in PULA)
        for n in sorted(nomes):
            f = Path(d) / n
            rel = f.relative_to(onde).as_posix()
            if quer(rel) and not f.is_symlink() and f.stat().st_size <= MAX_UM:
                j.por(rel, f.read_bytes())
    if not j.dados:
        raise ErroArqueia(VAZIO)
    return j.dados


def do_arquivo(nome: str, dado: bytes) -> dict[str, bytes]:
    if not nome.lower().endswith(".zip"):
        if not quer(nome) or len(dado) > MAX_UM:
            raise ErroArqueia("Traga uma pasta, um zip, um arquivo de Python, um caderno do Jupyter ou um Agent Spec em JSON ou YAML.")
        return {_segue(posixpath.basename(nome.replace("\\", "/"))): dado}
    if len(dado) > MAX_ZIP:
        raise ErroArqueia(f"O zip passa de {MAX_ZIP >> 20} MB. Escolha a pasta de um exemplo só.")
    j = Juntos()
    try:
        with zipfile.ZipFile(io.BytesIO(dado)) as z:
            for i in z.infolist():
                if i.is_dir() or not quer(i.filename) or i.file_size > MAX_UM:
                    continue
                with z.open(i) as f:  # o tamanho declarado pode mentir: lê só até o limite
                    if len(lido := f.read(MAX_UM + 1)) <= MAX_UM:
                        j.por(i.filename, lido)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError) as e:
        raise ErroArqueia("Este zip não pode ser aberto. Ele pode estar incompleto ou ter senha.", str(e)) from e
    if not j.dados:
        raise ErroArqueia(VAZIO)
    return _sem_raiz(j.dados)


def dos_enviados(pares: Iterable[tuple[str, BinaryIO]]) -> dict[str, bytes]:
    """Uma pasta escolhida no navegador: os arquivos chegam um a um, com o caminho."""
    j = Juntos()
    for nome, f in pares:
        if quer(nome) and len(lido := f.read(MAX_UM + 1)) <= MAX_UM:
            j.por(nome, lido)
    if not j.dados:
        raise ErroArqueia(VAZIO)
    return _sem_raiz(j.dados)


def _sem_raiz(d: dict[str, bytes]) -> dict[str, bytes]:
    """Um zip costuma ter uma pasta só na raiz, com o nome do projeto."""
    raizes = {n.split("/")[0] for n in d}
    return {n.split("/", 1)[1]: x for n, x in d.items()} if len(raizes) == 1 and all("/" in n for n in d) else d


def _caderno(texto: str) -> str:
    """As células de código, na ordem. Linhas de comando do Jupyter viram comentário."""
    out = []
    for c in json.loads(texto).get("cells", []):
        if c.get("cell_type") != "code":
            continue
        fonte = "".join(c["source"]) if isinstance(c.get("source"), list) else str(c.get("source", ""))
        if fonte.lstrip().startswith("%%") and not fonte.lstrip().startswith(("%%time", "%%capture")):
            continue
        out.append("\n".join(f"# {l}" if l.lstrip().startswith(("%", "!")) else l for l in fonte.splitlines()))
    return "\n\n".join(out)


def em_texto(dados: dict[str, bytes]) -> dict[str, str]:
    """Só o que é texto. Um caderno entra como um arquivo de Python."""
    out = {}
    for n, x in dados.items():
        if n.endswith(".npz"):
            continue
        try:
            t = x.decode("utf-8-sig").replace("\r\n", "\n")
            out[n if not n.endswith(".ipynb") else f"{n[:-6]}.py"] = _caderno(t) if n.endswith(".ipynb") else t
        except (UnicodeDecodeError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out
