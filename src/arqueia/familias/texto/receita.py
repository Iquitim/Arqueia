"""As contas da receita do treino: agenda da taxa, otimizadores e parada antecipada. Os textos e limites ficam em ``dominio/receita.py``."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia
from arqueia.familias.texto.camadas import F

PISO = 0.05  # a que fração do topo a taxa desce no fim
MOMENTO = 0.9


@dataclass(frozen=True)
class Receita:
    """O padrão é a receita recomendada, e dá os mesmos pesos da 0.2.1."""

    otimizador: str = "adamw"
    agenda: str = "cosseno"
    aquece: float = 0.05
    decai: float = 0.01
    corte: float = 1.0
    suaviza: float = 0.0
    paciencia: int = 0

    @staticmethod
    def de(params: Mapping[str, Any]) -> Receita:
        p = Receita()
        return Receita(
            str(params.get("otimizador", p.otimizador)), str(params.get("agenda", p.agenda)), params.get("aquece", 5) / 100, params.get("decai", 1) / 100,
            float(params.get("corte", p.corte)), params.get("suaviza", 0) / 100, int(params.get("paciencia", 0)),
        )

    def taxa(self, passo: int, total: int, topo: float) -> float:
        sobe = max(10, int(total * self.aquece)) if self.aquece else 0
        if passo < sobe:
            return topo * (passo + 1) / sobe
        if self.agenda == "constante":
            return topo
        q = min(1.0, (passo - sobe) / max(1, total - sobe))
        desce = 1 - q if self.agenda == "linear" else 0.5 * (1 + np.cos(np.pi * q))
        return topo * (PISO + (1 - PISO) * desce)

    def cansou(self, curva_prova: list[list[float]], melhor_passo: int) -> bool:
        """Depende só da curva guardada, então pausar e continuar não muda a decisão."""
        return self.paciencia > 0 and sum(p[0] > melhor_passo for p in curva_prova) >= self.paciencia


def corrigir(r: Receita, w: dict[str, np.ndarray], g: dict[str, np.ndarray], m1: dict[str, np.ndarray], m2: dict[str, np.ndarray], passo: int, taxa: float) -> None:
    """Um passo do otimizador, com limite no tamanho do gradiente e weight decay só nas matrizes."""
    norma = float(np.sqrt(sum(float((q * q).sum()) for q in g.values())))
    if not np.isfinite(norma):
        raise ErroArqueia("O treino disparou e os números ficaram infinitos. Diminua a taxa de aprendizado na receita ou volte ao recomendado.")
    corta = F(min(1.0, r.corte / (norma + 1e-6))) if r.corte else F(1)
    t = passo + 1
    c1, c2 = F(1 - 0.9**t), F(1 - 0.99**t)
    for k, q in g.items():
        q *= corta
        p, a = w[k], m1.setdefault(k, np.zeros_like(q))
        if p.ndim > 1:
            p *= F(1 - taxa * r.decai)
        if r.otimizador == "sgd":
            a *= F(MOMENTO)
            a += q
            p -= F(taxa) * a
            continue
        b = m2.setdefault(k, np.zeros_like(q))
        a += F(0.1) * (q - a)
        b += F(0.01) * (q * q - b)
        p -= F(taxa) * (a / c1) / (np.sqrt(b / c2) + F(1e-8))
