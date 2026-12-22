"""As peças de treino dos modelos abertos: um Python separado, com PyTorch. Só vem para quem usa, e sai com um clique.

Quem instala é o ``uv``, com a versão e o SHA-256 de cada biblioteca já escolhidos pela Arqueia. O que não confere é recusado.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from arqueia.abertos.baixar import Arquivo, Baixa
from arqueia.erros import ErroArqueia

ID = "complemento"
PYTHON = "3.13"
VERSAO = "1"  # muda quando as bibliotecas mudam: o complemento antigo deixa de valer
UV = ("https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip", 15809813, "4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f")
RECEITAS = Path(__file__).parent / "treino"
PYTORCH = "https://download.pytorch.org/whl/cu132"
# O que cada um ocupa depois de instalado, medido por nós. Serve para avisar antes.
OCUPA = {"placa": 3_930_000_000, "processador": 1_300_000_000}
SAEM = re.compile(r"^(UV_|PIP_|PYTHON|VIRTUAL_ENV|CONDA|HF_|TRANSFORMERS_|SSL_CERT)", re.I)


def ambiente(**mais: str) -> dict[str, str]:
    """Sem as variáveis da pessoa que mudariam de onde as peças vêm ou o que o Python carrega."""
    return {**{k: v for k, v in os.environ.items() if not SAEM.match(k)}, "PYTHONUTF8": "1", **mais}


class Complemento:
    def __init__(self, raiz: Path) -> None:
        self.pasta = raiz / "complementos" / "fine-tuning"

    @property
    def _ficha(self) -> dict[str, Any]:
        try:
            return json.loads((self.pasta / "pronto.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    @property
    def python(self) -> Path:
        return self.pasta / "ambiente" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")

    def serve(self, tipo: str) -> bool:
        """O da placa também treina no processador. O contrário não vale."""
        f = self._ficha
        return f.get("versao") == VERSAO and f.get("tipo") in (tipo, "placa") and self.python.is_file()

    def ver(self) -> dict[str, Any]:
        f = self._ficha
        return {"tem": bool(f) and self.python.is_file(), "tipo": f.get("tipo"), "ocupa": f.get("ocupa", 0)}

    def baixa(self, tipo: str) -> Baixa:
        url, n, sha = UV
        return Baixa(ID, "Peças de treino", [Arquivo(url, self.pasta / "uv.zip", n, sha)], lambda b: self._instalar(b, tipo))

    def _instalar(self, b: Baixa, tipo: str) -> None:
        if shutil.disk_usage(self.pasta).free < 2.2 * OCUPA[tipo]:
            raise ErroArqueia("Falta espaço no disco para instalar as peças de treino.")
        uv = self.pasta / "uv.exe"
        with zipfile.ZipFile(self.pasta / "uv.zip") as z:
            uv.write_bytes(z.read("uv.exe"))
        (self.pasta / "pronto.json").unlink(missing_ok=True)
        shutil.rmtree(self.pasta / "ambiente", ignore_errors=True)
        env = ambiente(UV_NO_CONFIG="1", UV_CACHE_DIR=str(self.pasta / "cache"), UV_PYTHON_INSTALL_DIR=str(self.pasta / "python"), UV_PYTHON_PREFERENCE="only-managed", UV_NO_PROGRESS="1", UV_LINK_MODE="hardlink", UV_PYTHON_INSTALL_REGISTRY="0", UV_PYTHON_INSTALL_BIN="0")
        b.passo = "Instalando um Python só para isto"
        self._uv(b, env, "venv", "--python", PYTHON, str(self.pasta / "ambiente"))
        b.passo = "Baixando o PyTorch e as outras peças. É a parte mais longa"
        origem = ["--index", PYTORCH, "--index-strategy", "unsafe-best-match"] if tipo == "placa" else []
        self._uv(b, env, "pip", "sync", "--python", str(self.python), "--require-hashes", "--only-binary", ":all:", *origem, str(RECEITAS / f"{tipo}.txt"))
        b.passo = "Conferindo"
        r = subprocess.run([str(self.python), "-I", "-c", "import torch,peft,transformers;print(torch.cuda.is_available())"], capture_output=True, text=True, timeout=300, env=ambiente(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)  # noqa: S603 (é o Python do complemento)
        if r.returncode:
            raise ErroArqueia("As peças de treino foram instaladas, mas não abrem neste computador.", r.stderr[-1500:])
        if tipo == "placa" and r.stdout.strip() != "True":
            raise ErroArqueia("As peças de treino não conseguiram falar com a placa de vídeo. Atualize o driver da NVIDIA e tente de novo.")
        shutil.rmtree(self.pasta / "cache", ignore_errors=True)
        for resto in ("uv.exe", "uv.zip"):
            (self.pasta / resto).unlink(missing_ok=True)
        ocupa = sum(f.stat().st_size for f in self.pasta.rglob("*") if f.is_file())
        (self.pasta / "pronto.json").write_text(json.dumps({"versao": VERSAO, "tipo": tipo, "ocupa": ocupa}), encoding="utf-8")
        b.passo = ""

    def _uv(self, b: Baixa, env: dict[str, str], *args: str) -> None:
        log = self.pasta / "instalacao.log"
        with log.open("ab") as f:
            p = subprocess.Popen([str(self.pasta / "uv.exe"), *args], stdout=f, stderr=f, stdin=subprocess.DEVNULL, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # noqa: S603 (uv com SHA conferido)
            while p.poll() is None:
                if b.parar.wait(0.3):
                    p.kill()
                    p.wait(10)
                    raise ErroArqueia("Instalação interrompida. Dá para começar de novo quando quiser.")
        if p.returncode:
            raise ErroArqueia("Não consegui instalar as peças de treino. Confira a internet e tente de novo.", log.read_text(encoding="utf-8", errors="replace")[-1500:])

    def remover(self, parar: Callable[[], None]) -> None:
        parar()
        (self.pasta / "pronto.json").unlink(missing_ok=True)
        try:
            shutil.rmtree(self.pasta)
        except FileNotFoundError:
            pass
        except OSError as e:
            raise ErroArqueia("Uma das peças está em uso. Feche a Arqueia, abra de novo e remova.") from e
