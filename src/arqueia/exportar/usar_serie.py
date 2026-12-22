"""Usa uma previsão exportada da Arqueia. Só depende do NumPy.

    python usar.py 7            prevê os próximos 7 períodos
"""

import sys
from pathlib import Path

import numpy as np
from metodos import futuro
from prever import carregar

modelo, estados = carregar(Path(__file__).parent)
quantos = int(sys.argv[1]) if len(sys.argv) > 1 else modelo["horizonte"]
for v in futuro(modelo["pecas"], np.array(modelo["y"]), estados, quantos):
    print(round(float(v), 4))
