"""Abre o arquivo recém-escrito e compara as respostas com as do modelo original, antes de entregar (RF-1017)."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia
from arqueia.exportar import escrever
from arqueia.exportar.onnx_tabela import saidas
from arqueia.familias.tabela import prever as pv

CASOS, SEQUENCIAS = 1000, 40
MARGEM_TABELA, MARGEM_TEXTO = 1e-6, 1e-3
NUNCA_VISTA = "valor que o modelo nunca viu"


def sessao(dado: bytes) -> Any:
    import onnxruntime as ort

    o = ort.SessionOptions()
    o.log_severity_level = 3
    return ort.InferenceSession(dado, o, providers=["CPUExecutionProvider"])


def casos_sorteados(preparo: list[dict[str, Any]], quantos: int = CASOS, semente: int = 3) -> list[dict[str, Any]]:
    """Casos dentro e um pouco fora do que ele estudou, com vazios e valores nunca vistos."""
    r, casos = np.random.default_rng(semente), []
    for _ in range(quantos):
        c: dict[str, Any] = {}
        for p in preparo:
            sorte = r.random()
            if sorte < 0.1:
                c[p["coluna"]] = None
            elif p["tipo"] == "numero":
                folga = 0.1 * (p["max"] - p["min"]) or 1.0
                c[p["coluna"]] = round(float(r.uniform(p["min"] - folga, p["max"] + folga)), int(r.integers(0, 4)))
            else:
                c[p["coluna"]] = NUNCA_VISTA if sorte < 0.2 else str(r.choice(p["valores"]))
        casos.append(c)
    return casos


def entradas(preparo: list[dict[str, Any]], casos: list[dict[str, Any]]) -> dict[str, np.ndarray]:
    out = {}
    for p in preparo:
        vs = [c.get(p["coluna"]) for c in casos]
        if p["tipo"] == "numero":
            out[p["coluna"]] = np.array([[np.nan if v in (None, "") else float(v)] for v in vs], np.float64)
        else:
            out[p["coluna"]] = np.array([["" if v is None else str(v)] for v in vs], object)
    return out


def _recusar(o_que: str, detalhe: str) -> ErroArqueia:
    return ErroArqueia(f"O arquivo ONNX foi escrito, mas {o_que}. Por isso a Arqueia não o entregou. A versão em Python continua disponível.", detalhe)


def tabela(dado: bytes, m: dict[str, Any], estados: dict[str, Any], quantos: int = CASOS) -> dict[str, Any]:
    casos = casos_sorteados(m["preparo"], quantos)
    certo, chances = pv.prever(m, estados, casos)
    resposta, extra = saidas(m)
    s = sessao(dado)
    r = dict(zip([o.name for o in s.get_outputs()], s.run(None, entradas(m["preparo"], casos)), strict=True))
    if chances is None:
        dif = np.abs(r[resposta] - certo) / np.maximum(1, np.abs(certo))
        iguais, maior = int((dif <= MARGEM_TABELA).sum()), float(dif.max())
    else:
        iguais, maior = int((r[resposta].astype(str) == np.asarray(certo).astype(str)).sum()), float(np.abs(r[extra] - chances).max())
    if iguais < quantos or not maior <= MARGEM_TABELA:
        raise _recusar(f"respondeu diferente em {quantos - iguais} de {quantos} casos de teste", f"maior diferença: {maior:.2e}")
    return {"casos": quantos, "iguais": iguais, "maior_diferenca": maior}


def _chances(m: dict[str, Any], redes: list[dict[str, np.ndarray]], ids: np.ndarray) -> np.ndarray:
    soma = 0
    for w in redes:
        z = escrever.notas(m, w, ids)[-1][m["decisoes"]["sep"] + 1 :].astype(float)
        e = np.exp(z - z.max())
        soma = soma + e / e.sum()
    return soma / len(redes)


def texto(dado: bytes, m: dict[str, Any], redes: list[dict[str, np.ndarray]], quantas: int = SEQUENCIAS) -> dict[str, Any]:
    """Sequências sorteadas de tokens. Conta as posições em que os dois escolheriam o mesmo próximo token."""
    s, r = sessao(dado), np.random.default_rng(1)
    total = iguais = 0
    maior, escala = 0.0, 1.0
    for n in range(quantas):
        ids = r.integers(0, m["vocab"], m["contexto"] if n == 0 else int(r.integers(1, m["contexto"] + 1)))
        certo = _chances(m, redes, ids)[None] if m.get("decisoes") else escrever.notas(m, redes[0], ids)
        dele = np.atleast_2d(s.run(None, {"tokens": ids.astype(np.int64)})[0])
        maior, escala = max(maior, float(np.abs(certo - dele).max())), max(escala, float(np.abs(certo).max()))
        # Duas notas quase iguais podem trocar de lugar no último algarismo: vale o quanto a escolhida fica abaixo da maior.
        perde = certo.max(1) - np.take_along_axis(certo, dele.argmax(1)[:, None], 1)[:, 0]
        iguais += int((perde <= MARGEM_TEXTO).sum())
        total += len(certo)
    if iguais < total or not maior <= MARGEM_TEXTO * escala:
        raise _recusar(f"escolheu diferente em {total - iguais} de {total} posições de teste", f"maior diferença nas notas: {maior:.2e}")
    return {"casos": total, "iguais": iguais, "maior_diferenca": maior}
