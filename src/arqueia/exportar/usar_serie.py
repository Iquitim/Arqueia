"""Usa uma previsão exportada da Arqueia. Depende do NumPy e, se o modelo usar a LEBRE, do pacote lebre.

    python usar.py 7            prevê os próximos 7 períodos
"""

import sys
from pathlib import Path

import numpy as np
from metodos import futuro
from prever import carregar

modelo, estados = carregar(Path(__file__).parent)
quantos = int(sys.argv[1]) if len(sys.argv) > 1 else modelo["horizonte"]
for v in futuro(modelo["pecas"], np.array(modelo["y"]), estados, quantos, modelo.get("x")):
    print(round(float(v), 4))
