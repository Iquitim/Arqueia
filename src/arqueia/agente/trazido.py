"""Código que veio de um projeto importado. Só vira ferramenta depois que a pessoa o lê e liga, neste computador."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from arqueia.agente.ferramentas import Ferramenta, nome_tecnico
from arqueia.agente.voz import Aprovacoes
from arqueia.dominio.grafo import No

Executor = Callable[[str, str, str, dict[str, Any]], str]  # código, função, framework, argumentos


def marca(n: No) -> str:
    """Muda se uma letra do código mudar: aí é preciso ler e ligar de novo. O projeto não leva esta marca."""
    return Aprovacoes.chave("codigo", str(n.params["codigo"]), str(n.params["funcao"]))


def ligado(n: No, apr: Aprovacoes) -> bool:
    return bool(n.params["funcao"]) and apr.tem(marca(n))


def esquema(n: No) -> dict[str, Any]:
    props, precisa = {}, []
    for nome, tipo, falta, como in n.params["parametros"]:
        props[str(nome)] = {"type": str(tipo), **({"description": str(como)} if como else {}), **({"items": {}} if tipo == "array" else {})}
        if falta:
            precisa.append(str(nome))
    return {"type": "object", "properties": props, "required": precisa}


def ferramenta(n: No, executar: Executor, visita: bool) -> Ferramenta:
    p = n.params
    return Ferramenta(
        nome_tecnico(n.rotulo), n.id, n.rotulo, str(p["como"]) or f"Usa {n.rotulo}.", esquema(n),
        lambda a: executar(str(p["codigo"]), str(p["funcao"]), str(p["de"]), a), "fora",
        fora="código em Python, neste computador" if visita else "", extra={"nome": n.rotulo},
    )
