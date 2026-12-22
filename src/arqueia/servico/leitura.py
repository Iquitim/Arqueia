"""Leitura honesta dos resultados: supera o básico? decorou? a diferença entre versões pode ser acaso?"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def num(v: float, casas: int = 1) -> str:
    """Número no jeito brasileiro."""
    if abs(v) >= 1000:
        casas = 0
    s = f"{v:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return s.rstrip("0").rstrip(",") if "," in s else s


def pct(v: float) -> str:
    return "mais de 99%" if 99 < v < 100 else "menos de 1%" if 0 < v < 1 else f"{num(v, 0)}%"


def tarefa(m: dict[str, Any]) -> str:
    return "classificar" if "matriz" in m else "estimar"


def placar(fam: str, m: dict[str, Any]) -> str:
    """Uma linha para o bloco."""
    if fam == "texto":
        p = m.get("pratica")
        if m.get("decide"):
            return f"decide certo em {p['certos']} de {p['total']} pedidos novos"
        if q := m.get("instrucao"):
            return f"segue a instrução em {q['certos']} de {q['total']} textos novos"
        return f"acerta {p['certos']} de {p['total']} na prática" if p else f"acerta {pct(m['acerto'])} dos próximos"
    if fam == "serie":
        return f"erra {num(m['relativo'])}% em média"
    return f"acerta {pct(m['acerto'])}" if tarefa(m) == "classificar" else f"erra {num(m['erro'], 2)} em média"


def _nivel(fam: str, m: dict[str, Any]) -> tuple[int, str]:
    """0: não supera o básico; 1: supera por pouco; 2: supera bem."""
    if fam == "tabela" and tarefa(m) == "classificar":
        ganho, p = m["acerto"] - m["basico"], max(0.01, min(0.99, m["acerto"] / 100))
        folga = 100 * math.sqrt(p * (1 - p) / max(1, m["ajuste"]))
        base = f"Responder sempre “{m['comum']}” acertaria {pct(m['basico'])}."
        return (0 if ganho <= folga else 1 if ganho < max(2 * folga, 0.25 * (100 - m["basico"])) else 2), base
    erro, basico = m["erro"], m["erro_basico"] if fam == "texto" else m["basico"]
    queda = 1 - erro / basico if basico > 0 else 0.0
    if fam == "texto":
        if m.get("decide"):
            return (0 if queda <= 0.05 else 1 if m["final"] < 50 else 2), f"Escolher sempre a opção mais comum acertaria {pct(m['basico'])}."
        base = f"Olhando só o token anterior, daria para acertar {pct(m['basico'])}."
        pouco = queda < 0.15 or m["acerto"] - m["basico"] < 0.25 * (100 - m["basico"])
        return (0 if queda <= 0.02 else 1 if pouco else 2), base
    # Em série, o básico sai na mesma unidade do placar: por cento do valor médio.
    base = f"Repetir o valor anterior erraria {num(m['relativo'] * basico / erro if erro > 0 else 0.0)}%." if fam == "serie" else f"Responder sempre {num(m['meio'], 2)}, o valor do meio, erraria {num(basico, 2)}."
    return (0 if queda <= 0.03 else 1 if queda < 0.2 else 2), base


TITULOS = ("Ainda não supera o básico", "Supera o básico por pouco", "Supera bem o básico")


def _decorou(fam: str, m: dict[str, Any], curva: list[list[float]] | None) -> str | None:
    if fam == "tabela" and tarefa(m) == "classificar":
        if m["acerto_estudo"] - m["acerto"] > 12:
            return f"Ele acerta {pct(m['acerto_estudo'])} dos casos que estudou e {pct(m['acerto'])} dos novos. Está decorando: simplifique o modelo ou traga mais dados."
    elif fam in ("tabela", "serie"):
        if m["erro_estudo"] < 0.6 * m["erro"]:
            return f"Ele erra {num(m['erro_estudo'], 2)} no que estudou e {num(m['erro'], 2)} no que é novo. Está decorando: simplifique o modelo ou traga mais dados."
    elif m["melhor_passo"] < 0.7 * m["passos"] and curva and curva[-1][1] > 1.03 * m["erro"]:
        return f"Depois do passo {m['melhor_passo']} ele começou a decorar. A Arqueia ficou com o ponto anterior a isso."
    return None


def ler(fam: str, m: dict[str, Any], curva: list[list[float]] | None = None) -> dict[str, Any]:
    n, base = _nivel(fam, m)
    out = {"nivel": n, "titulo": TITULOS[n], "placar": placar(fam, m), "basico": base, "notas": []}
    if d := _decorou(fam, m, curva):
        out["notas"].append(d)
    if fam == "tabela" and tarefa(m) == "classificar" and m["ajuste"] < 100:
        out["notas"].append(f"A prova teve só {m['ajuste']} casos. O resultado pode mudar bastante com dados novos.")
    if fam == "tabela" and tarefa(m) == "classificar" and m["acerto"] > 99.5 and m["basico"] < 95:
        out["notas"].append("Acerto quase total é raro. Confira se alguma coluna já entrega a resposta.")
    out["notas"] += m.get("avisos", [])
    return out


def comparar(a: dict[str, Any], ea: np.ndarray, b: dict[str, Any], eb: np.ndarray) -> dict[str, Any]:
    """``a`` contra ``b``, caso a caso. Menos de dois erros-padrão de diferença é empate."""
    if a["impressao"] != b["impressao"] or len(ea) != len(eb):
        return {"quem": "outro", "texto": "Dados diferentes, não dá para comparar"}
    d = ea - eb
    ep = float(d.std(ddof=1)) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    if abs(d.mean()) <= 2 * ep or abs(d.mean()) < 1e-12:
        return {"quem": "empate", "texto": "Empate"}
    return {"quem": "melhor", "texto": "Melhor"} if d.mean() < 0 else {"quem": "pior", "texto": "Pior"}
