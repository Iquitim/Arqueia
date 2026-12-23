"""O ambiente de cada framework: um Python separado, que só é baixado quando a pessoa pede (RF-1121 e 1122)."""

from __future__ import annotations

import hashlib
import shutil
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any

from arqueia.abertos.baixar import Baixa, Baixas
from arqueia.abertos.complemento import PYTHON, Separado
from arqueia.erros import ErroArqueia
from arqueia.frameworks.contrato import Tradutor
from arqueia.frameworks.projeto import travas
from arqueia.frameworks.tradutores import TODOS

PYTHON_OCUPA = 75_000_000  # o Python e o que ele deixa em volta, medido por nós
DE = "pypi.org e github.com"


class Ambientes:
    def __init__(self, raiz: Path, baixas: Baixas) -> None:
        self.raiz, self.baixas = raiz / "complementos" / "frameworks", baixas

    def de(self, t: Tradutor) -> Separado:
        # A versão é a impressão da lista: se ela mudar, o ambiente antigo deixa de valer.
        return Separado(self.raiz / t.id, hashlib.sha256(travas(t).encode()).hexdigest()[:16])

    def baixa_de(self, t: Tradutor) -> str:
        return f"framework:{t.id}"

    def ver(self) -> dict[str, Any]:
        out = {}
        for t in TODOS.values():
            a, b = self.de(t), self.baixas.todas.get(self.baixa_de(t))
            out[t.id] = {"tem": a.pronto, "ocupa": a.ocupa or t.ocupa + PYTHON_OCUPA, "de": DE, "python": PYTHON, "baixa": b.ver() if b and b.estado != "concluído" else None}
        return out

    def instalar(self, t: Tradutor) -> None:
        a = self.de(t)
        if a.pronto:
            return

        def depois(b: Baixa) -> None:
            if shutil.disk_usage(a.pasta).free < 2.5 * (t.ocupa + PYTHON_OCUPA):
                raise ErroArqueia(f"Falta espaço no disco para instalar o {t.nome}.")

            def conferir() -> None:
                r = a.testar(f"import {t.modulo}")
                if r.returncode:
                    raise ErroArqueia(f"O {t.nome} foi instalado, mas não abre neste computador.", r.stderr[-1500:])

            with as_file(files("arqueia.frameworks") / "travas" / f"{t.id}.txt") as lista:
                a._instalar(b, lista, f"Baixando o {t.nome} e as bibliotecas dele", conferir)

        self.baixas.comecar(Baixa(self.baixa_de(t), t.nome, [a._uv_zip()], depois))

    def remover(self, t: Tradutor) -> None:
        self.de(t).remover(lambda: self.baixas.esquecer(self.baixa_de(t), 15))
