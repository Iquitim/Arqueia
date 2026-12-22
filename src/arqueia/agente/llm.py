"""Os dois jeitos de rodar um LLM aberto, com a mesma cara: o motor da Arqueia e o Ollama da pessoa."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from arqueia.agente import rede

Falas = list[dict[str, Any]]


@dataclass
class Resposta:
    texto: str
    crua: dict[str, Any]  # a fala do modelo, para voltar a ele no próximo passo
    chamadas: list[tuple[str, str, dict[str, Any] | None]] = field(default_factory=list)  # (id, ferramenta, argumentos); None quando não dá para ler
    conta: list[int] | None = None
    pensou: str = ""
    avisos: list[str] = field(default_factory=list)


class Motor(Protocol):
    """O que o agente precisa do motor dos modelos abertos."""

    def e_aberto(self, ref: str) -> bool: ...
    def nome(self, ref: str) -> str: ...
    def adaptador(self, ajuste: str, ref: str) -> Path | None: ...
    def conversar(self, ref: str, falas: Falas, ferramentas: list[dict[str, Any]] | None = None, *, adaptador: Path | None = None, **x: Any) -> dict[str, Any]: ...


def pedir_ollama(modelo: str, falas: Falas, tools: list[dict[str, Any]]) -> Resposta:
    m, n = rede.ollama_conversa(modelo, falas, tools)
    cs = []
    for q in m.get("tool_calls") or []:
        fn = q.get("function") or {}
        cs.append(("", str(fn.get("name")), fn.get("arguments") if isinstance(fn.get("arguments"), dict) else {}))
    return Resposta(str(m.get("content", "")).strip(), m, cs, n)


def _argumentos(t: str) -> dict[str, Any] | None:
    try:
        d = json.loads(t or "{}")
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def pedir_aberto(motor: Motor, ref: str, falas: Falas, tools: list[dict[str, Any]], adaptador: Path | None, pensar: bool, cancelou: Callable[[], bool]) -> Resposta | None:
    """``None``: a pessoa cancelou no meio."""
    r = motor.conversar(ref, falas, tools or None, adaptador=adaptador, pensar=pensar, maximo=4096 if pensar else 1536, cancelou=cancelou)
    if r["cancelado"]:
        return None
    cs = [(c["id"], c["function"]["name"], _argumentos(c["function"]["arguments"])) for c in r["chamadas"]]
    texto = r["texto"]
    if r["cortou"] and not cs:
        texto = f"{texto}\n\n(A resposta ficou longa demais e foi cortada aqui.)" if texto else "Ele usou todo o espaço raciocinando e não chegou a responder. Desligue o raciocínio nos ajustes do LLM ou faça um pedido mais direto."
    u = r["uso"]
    # Argumentos ilegíveis voltariam ao modelo do mesmo jeito e o motor recusaria a conversa inteira.
    limpas = [{**c, "function": {**c["function"], "arguments": c["function"]["arguments"] if a is not None else "{}"}} for c, (_, _, a) in zip(r["chamadas"], cs, strict=True)]
    crua: dict[str, Any] = {"role": "assistant", "content": r["texto"], **({"tool_calls": limpas} if limpas else {})}
    return Resposta(texto, crua, cs, [u["prompt_tokens"], u["completion_tokens"]] if {"prompt_tokens", "completion_tokens"} <= set(u) else None, r["pensou"], r["avisos"])


def devolver(chamada: str, nome: str, saiu: str) -> dict[str, Any]:
    return {"role": "tool", "content": saiu, **({"tool_call_id": chamada, "name": nome} if chamada else {"tool_name": nome})}

