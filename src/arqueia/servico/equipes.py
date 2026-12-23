"""O estado de uma equipe para a tela: quem participa, o que falta e quanto um pedido pode custar."""

from __future__ import annotations

from typing import Any

from arqueia.dominio.grafo import Grafo
from arqueia.equipe import contrato, verificar
from arqueia.equipe.contrato import Contrato


def faltas(g: Grafo, k: Contrato, usos: dict[str, int]) -> dict[str, str]:
    """O que impede cada agente de trabalhar."""
    out = {}
    for m in k.membros:
        if m.tipo == "fora":
            if not m.modelo:
                out[m.id] = f"Diga o endereço de {m.nome}."
        elif pr := g.problemas(m.no):
            out[m.id] = pr[0]["texto"]
        elif m.nucleo == "slm" and m.modelo not in usos:
            out[m.id] = f"{g.no(m.modelo).rotulo}, o núcleo de {m.nome}, ainda não aprendeu a decidir. Treine-o."
    return out


def situacao(g: Grafo, cap: str, usos: dict[str, int]) -> dict[str, Any] | None:
    k = contrato.ler(g, cap)
    if k is None:
        return None
    avisos = verificar.verificar(k, faltas(g, k, usos))
    return {
        "forma": k.forma, "avisos": avisos, "custo": verificar.estimar(k),
        "membros": [{"id": m.id, "no": m.no, "nome": m.nome, "nucleo": m.nucleo, "funcao": m.funcao} for m in k.membros],
    }


def impede(g: Grafo, k: Contrato, usos: dict[str, int]) -> str | None:
    return next((a["texto"] for a in verificar.verificar(k, faltas(g, k, usos)) if a["grave"]), None)
