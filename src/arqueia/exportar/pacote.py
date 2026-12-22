"""Monta o zip de um modelo: números em formato aberto e um programa curto que os usa fora da Arqueia."""

from __future__ import annotations

import io
import json
import zipfile
from importlib.resources import files
from typing import Any

import numpy as np

from arqueia.armazenamento.arquivos import empacotar
from arqueia.familias.tabela.explicar import tipico

LEIA = """{nome}
{risco}

Modelo criado na Arqueia. {placar}.

Conteúdo
  modelo.json   o desenho do modelo, como foi medido e o que ele espera receber
  pesos.npz     os números que ele aprendeu, em formato NumPy sem código
{programas}
Como usar
  1. Instale o Python e o NumPy: pip install numpy
  2. Nesta pasta, rode: {comando}
"""


def _fonte(pacote: str, nome: str) -> str:
    return (files(pacote) / nome).read_text(encoding="utf-8")


def montar(ficha: dict[str, Any], pesos: dict[str, np.ndarray]) -> bytes:
    fam = ficha["familia"]
    prever = _fonte("arqueia.familias.tabela", "prever.py")
    if fam == "texto":
        arqs, comando = {"escrever.py": _fonte("arqueia.exportar", "escrever.py")}, 'python escrever.py "comece aqui"'
        if ficha["modelo"]["midia"]:
            comando = "python escrever.py 0"
    elif fam == "tabela":
        caso = tipico(ficha["modelo"]["preparo"])
        arqs, comando = {"prever.py": prever, "usar.py": _fonte("arqueia.exportar", "usar_tabela.py"), "exemplo.json": json.dumps([caso], ensure_ascii=False, indent=1)}, "python usar.py casos.csv"
    else:
        metodos = _fonte("arqueia.familias.serie", "metodos.py").replace("from arqueia.familias.tabela import prever as pv", "import prever as pv")
        arqs, comando = {"prever.py": prever, "metodos.py": metodos, "usar.py": _fonte("arqueia.exportar", "usar_serie.py")}, "python usar.py 7"
    corpo = {k: ficha[k] for k in ("familia", "nome", "modelo", "medidas", "leitura", "criado") if k in ficha}
    leia = LEIA.format(nome=ficha["nome"], risco="=" * len(ficha["nome"]), placar=ficha["leitura"]["placar"].capitalize(), programas="".join(f"  {n}\n" for n in arqs), comando=comando)
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("LEIA-ME.txt", leia)
        z.writestr("modelo.json", json.dumps(corpo, ensure_ascii=False, indent=1))
        z.writestr("pesos.npz", empacotar({k: v for k, v in pesos.items() if k != "erros"}))
        for n, t in arqs.items():
            z.writestr(n, t)
    return s.getvalue()
