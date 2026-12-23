"""Usa um modelo de tabela exportado da Arqueia. Só depende do NumPy.

No terminal:      python usar.py casos.csv
No seu programa:  from usar import responder
                  responder([{"coluna": 10}])
"""

import csv
import json
import sys
from pathlib import Path

from prever import carregar, prever

aqui = Path(__file__).parent
modelo, estados = carregar(aqui)


def responder(casos):
    """Um dicionário por caso, com as colunas do modelo. Coluna que falta conta como vazia.

    Devolve ``{"resposta": ..., "chances": {...}}`` por caso. Quem estima números não tem chances.
    """
    respostas, chances = prever(modelo, estados, casos)
    if chances is None:
        return [{"resposta": float(r)} for r in respostas]
    return [{"resposta": str(r), "chances": dict(zip(modelo["classes"], map(float, c), strict=True))} for r, c in zip(respostas, chances, strict=True)]


def ler_csv(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:  # noqa: PTH123
        texto = f.read()
    casos = list(csv.DictReader(texto.splitlines(), delimiter=";" if texto.split("\n")[0].count(";") else ","))
    for c in casos:
        for p in modelo["preparo"]:
            if p["tipo"] == "numero" and "," in (c.get(p["coluna"]) or ""):
                c[p["coluna"]] = c[p["coluna"]].replace(".", "").replace(",", ".")
    return casos


if __name__ == "__main__":
    for r in responder(ler_csv(sys.argv[1]) if len(sys.argv) > 1 else json.loads((aqui / "exemplo.json").read_text(encoding="utf-8"))):
        print(r["resposta"], " ".join(f"{c}={q:.3f}" for c, q in r.get("chances", {}).items()))
