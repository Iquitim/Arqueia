"""O que um bloco entrega ao seguinte, e como ele pega o que recebeu."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from arqueia.dominio.grafo import No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.servico.leitura import num
from arqueia.servico.modelos import Pronto

MAX_TELA = 200


@dataclass
class Saida:
    linha: str
    corpo: dict[str, Any] = field(default_factory=dict)
    tabela: Tabela | None = None

    def ver(self) -> dict[str, Any]:
        d = {"linha": self.linha, "corpo": self.corpo}
        if self.tabela is not None:
            t = self.tabela
            d["tabela"] = {"nomes": t.nomes, "tipos": t.tipos, "linhas": [list(q.values()) for q in t.linhas(0, MAX_TELA)], "n": t.n}
        return d


def plural(n: int, um: str, varios: str) -> str:
    return f"{num(n, 0)} {um if n == 1 else varios}"


def tabela(e: list[Any], no: No) -> Tabela:
    t = next((q for q in e if isinstance(q, Tabela)), None)
    if t is None:
        raise ErroArqueia(f"Ligue uma tabela a {no.rotulo}.")
    return t


def modelos(e: list[Any], no: No, fam: str) -> list[Pronto]:
    ms = [q for q in e if isinstance(q, Pronto)]
    if not ms:
        raise ErroArqueia(f"Ligue um modelo a {no.rotulo}.")
    if any(m.fam != fam for m in ms):
        raise ErroArqueia(f"{no.rotulo} não usa esse tipo de modelo.")
    return ms


def coluna(t: Tabela, c: str | None, rotulo: str) -> np.ndarray:
    return t.numeros(c, rotulo) if c else np.ones(t.n)


def numero(v: Any, rotulo: str) -> float:
    """Ajuste digitado: vazio vale zero, e o que não é número recebe uma mensagem clara."""
    try:
        q = float(v or 0)
    except (TypeError, ValueError) as e:
        raise ErroArqueia(f"{rotulo} precisa ser um número.") from e
    if not np.isfinite(q):
        raise ErroArqueia(f"{rotulo} precisa ser um número.")
    return q
