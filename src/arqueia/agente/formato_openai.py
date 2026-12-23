"""O formato de conversa da API da OpenAI, que a Arqueia atende para programas e para os frameworks de agentes."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from arqueia.erros import ErroArqueia

MAX_FALAS, MAX_LETRAS = 200, 20_000


def _conteudo(c: Any) -> str:
    if isinstance(c, list):
        c = "\n".join(str(p.get("text", "")) for p in c if isinstance(p, dict) and p.get("type") in ("text", "input_text"))
    return str(c or "")[:MAX_LETRAS]


def falas(ms: Any) -> list[dict[str, Any]]:
    if not isinstance(ms, list) or not ms or len(ms) > MAX_FALAS or not all(isinstance(m, dict) for m in ms):
        raise ErroArqueia(f"messages precisa ser uma lista de 1 a {MAX_FALAS} mensagens.")
    out = []
    for m in ms:
        papel = {"developer": "system"}.get(str(m.get("role")), str(m.get("role")))
        if papel not in ("system", "user", "assistant", "tool"):
            raise ErroArqueia("Cada mensagem precisa de role: system, user, assistant ou tool.")
        out.append({"role": papel, "content": _conteudo(m.get("content")), **{k: m[k] for k in ("tool_calls", "tool_call_id", "name") if m.get(k)}})
    return out


def aos_poucos(base: dict[str, Any], m: dict[str, Any], fim: str, uso: dict[str, int] | None) -> Iterator[str]:
    """A resposta já está pronta. Vai inteira em um pedaço, como manda o formato."""
    delta = {**m, **({"tool_calls": [{"index": i, **c} for i, c in enumerate(m["tool_calls"])]} if m.get("tool_calls") else {})}
    for d, f in ((delta, None), ({}, fim)):
        yield f"data: {json.dumps({**base, 'choices': [{'index': 0, 'delta': d, 'finish_reason': f}]}, ensure_ascii=False)}\n\n"
    if uso:
        yield f"data: {json.dumps({**base, 'choices': [], 'usage': uso})}\n\n"
    yield "data: [DONE]\n\n"
