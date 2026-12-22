"""Usa um modelo de tabela exportado da Arqueia. Só depende do NumPy.

    python usar.py casos.csv
"""

import csv
import json
import sys
from pathlib import Path

from prever import carregar, prever

aqui = Path(__file__).parent
modelo, estados = carregar(aqui)
if len(sys.argv) > 1:
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:  # noqa: PTH123
        texto = f.read()
    casos = list(csv.DictReader(texto.splitlines(), delimiter=";" if texto.split("\n")[0].count(";") else ","))
    for c in casos:
        for p in modelo["preparo"]:
            if p["tipo"] == "numero" and "," in (c.get(p["coluna"]) or ""):
                c[p["coluna"]] = c[p["coluna"]].replace(".", "").replace(",", ".")
else:
    casos = json.loads((aqui / "exemplo.json").read_text(encoding="utf-8"))
respostas, chances = prever(modelo, estados, casos)
for i, r in enumerate(respostas):
    print(r, "" if chances is None else " ".join(f"{c}={q:.3f}" for c, q in zip(modelo["classes"], chances[i], strict=True)))
