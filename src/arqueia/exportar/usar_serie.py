"""Usa uma previsão exportada da Arqueia. Depende do NumPy e, se o modelo usar a LEBRE, do pacote lebre.

No terminal:      python usar.py 7            os próximos 7 períodos
No seu programa:  from usar import proximos
                  proximos(7)
"""

import sys
from pathlib import Path

import numpy as np
from metodos import futuro
from prever import carregar

modelo, estados = carregar(Path(__file__).parent)


def proximos(quantos=None):
    """Os valores previstos para os períodos que vêm depois do último que o modelo conhece."""
    return [float(v) for v in futuro(modelo["pecas"], np.array(modelo["y"]), estados, quantos or modelo["horizonte"], modelo.get("x"))]


if __name__ == "__main__":
    for v in proximos(int(sys.argv[1]) if len(sys.argv) > 1 else None):
        print(round(v, 4))
