"""Vale a pena ser uma equipe? Os mesmos pedidos para ela e para um agente só, contados do mesmo jeito."""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from math import comb
from typing import Any

from arqueia.dominio.contas import simples
from arqueia.equipe.repasse import numeros, valor


@dataclass
class Resposta:
    texto: str
    tokens: int = 0
    passos: int = 1


def acertou(resposta: str, esperado: str) -> bool:
    """Todas as partes de ``esperado``, separadas por ponto e vírgula, precisam aparecer. Um número vale pelo valor, e não por como foi escrito."""
    t, ns = simples(resposta), {valor(n) for n in numeros(resposta)}
    partes = [p.strip() for p in esperado.split(";") if p.strip()]

    def tem(p: str) -> bool:
        q = simples(p)
        return valor(p) in ns if numeros(p) == [p] else bool(re.search(rf"(?<!\w){re.escape(q)}(?!\w)", t))

    return bool(partes) and all(tem(p) for p in partes)


@dataclass
class Placar:
    certos: int = 0
    segundos: float = 0.0
    tokens: int = 0
    casos: list[dict[str, Any]] = field(default_factory=list)


def rodar(casos: list[tuple[str, str]], quem: dict[str, Callable[[str], Resposta]], andou: Callable[[int], None] = lambda _: None, relogio: Callable[[], float] = time.monotonic) -> dict[str, Placar]:
    """Alterna os dois a cada pedido: assim, o computador esquentar ou ficar ocupado pesa igual para ambos."""
    out = {k: Placar() for k in quem}
    n = 0
    for i, (pedido, esperado) in enumerate(casos):
        for k in list(quem) if i % 2 == 0 else list(quem)[::-1]:
            t0 = relogio()
            r = quem[k](pedido)
            s, ok, p = relogio() - t0, acertou(r.texto, esperado), out[k]
            p.certos += ok
            p.segundos += s
            p.tokens += r.tokens
            p.casos.append({"pedido": pedido, "esperado": esperado, "resposta": r.texto[:2000], "certo": ok, "segundos": round(s, 2), "tokens": r.tokens, "passos": r.passos})
            n += 1
            andou(n)
    return out


def _vezes(a: float, b: float) -> str:
    v = a / b
    return f"{v:.1f}".replace(".", ",") if v < 10 else f"{v:.0f}"


def veredito(equipe: Placar, so: Placar) -> dict[str, Any]:
    """Diz com todas as letras quando a equipe não compensa."""
    a, b = ([c["certo"] for c in p.casos] for p in (equipe, so))
    ganhou, perdeu = sum(x and not y for x, y in zip(a, b, strict=True)), sum(y and not x for x, y in zip(a, b, strict=True))
    n = ganhou + perdeu
    acaso = min(1.0, 2 * sum(comb(n, i) for i in range(min(ganhou, perdeu) + 1)) / 2**n) if n else 1.0
    custo = []
    if equipe.segundos > 1.2 * so.segundos > 0:
        custo.append(f"levou {_vezes(equipe.segundos, so.segundos)} vezes o tempo")
    if equipe.tokens > 1.2 * so.tokens > 0:
        custo.append(f"gastou {_vezes(equipe.tokens, so.tokens)} vezes os tokens")
    mais = f" Ela {' e '.join(custo)}." if custo else ""
    if ganhou > perdeu:
        quem, titulo, texto = "equipe", "A equipe acertou mais", f"Foram {equipe.certos} de {len(a)}, contra {so.certos} do agente sozinho.{mais}"
    elif ganhou < perdeu:
        quem, titulo, texto = "so", "A equipe não compensa", f"O agente sozinho acertou {so.certos} de {len(a)}, e a equipe, {equipe.certos}.{mais}"
    else:
        quem, titulo, texto = "empate", "A equipe não compensa" if custo else "Deu empate", f"Os dois acertaram {so.certos} de {len(a)}.{mais}"
    if n and acaso > 0.05:
        texto += " Com tão poucos pedidos, a diferença ainda pode ser acaso."
    return {"quem": quem, "titulo": titulo, "texto": texto, "acaso": acaso > 0.05}
