"""Monta o zip de um modelo: números em formato aberto e um programa curto que os usa fora da Arqueia."""

from __future__ import annotations

import io
import json
import zipfile
from importlib.metadata import version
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
  1. Instale o Python e, no terminal, rode: pip install {pede}
  2. Nesta pasta, rode: {comando}
"""


def _fonte(pacote: str, nome: str) -> str:
    return (files(pacote) / nome).read_text(encoding="utf-8")


def montar(ficha: dict[str, Any], pesos: dict[str, np.ndarray], prompt: str = "") -> bytes:
    pede = "numpy"
    fam = ficha["familia"]
    prever = _fonte("arqueia.familias.tabela", "prever.py")
    if fam == "texto":
        arqs, comando = {"escrever.py": _fonte("arqueia.exportar", "escrever.py")}, 'python escrever.py "comece aqui"'
        if ficha["modelo"].get("instrucoes"):
            comando = 'python escrever.py "comece aqui" "formal"'.replace("formal", str(next((i for i, _ in ficha["modelo"]["instrucoes"]["lista"]), "formal")).replace('"', ""))
        if ficha["modelo"]["midia"]:
            comando = "python escrever.py 0"
        elif ficha["modelo"].get("decisoes"):
            comando = 'python escrever.py "seu pedido"'
    elif fam == "tabela":
        caso = tipico(ficha["modelo"]["preparo"])
        arqs, comando = {"prever.py": prever, "usar.py": _fonte("arqueia.exportar", "usar_tabela.py"), "exemplo.json": json.dumps([caso], ensure_ascii=False, indent=1)}, "python usar.py casos.csv"
    else:
        metodos = _fonte("arqueia.familias.serie", "metodos.py").replace("from arqueia.familias.tabela import prever as pv", "import prever as pv")
        arqs, comando = {"prever.py": prever, "metodos.py": metodos, "usar.py": _fonte("arqueia.exportar", "usar_serie.py")}, "python usar.py 7"
        if any(p["tipo"] == "lebre" for p in ficha["modelo"]["pecas"]):
            arqs["metodos.py"] = metodos.replace("from arqueia.familias.serie import adaptativa", "import adaptativa")
            arqs["adaptativa.py"] = _fonte("arqueia.familias.serie", "adaptativa.py")
            pede = f"numpy lebre=={version('lebre')}"
    corpo = {k: ficha[k] for k in ("familia", "nome", "modelo", "medidas", "leitura", "criado") if k in ficha}
    if fam == "texto":
        corpo["prompt"] = prompt
    leia = LEIA.format(nome=ficha["nome"], risco="=" * len(ficha["nome"]), placar=ficha["leitura"]["placar"].capitalize(), programas="".join(f"  {n}\n" for n in arqs), comando=comando, pede=pede)
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("LEIA-ME.txt", leia)
        z.writestr("modelo.json", json.dumps(corpo, ensure_ascii=False, indent=1))
        z.writestr("pesos.npz", empacotar({k: v for k, v in pesos.items() if k not in ("erros", "antes")}))
        for n, t in arqs.items():
            z.writestr(n, t)
    return s.getvalue()
