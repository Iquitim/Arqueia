"""Usar fora: para onde cada versão pode ir, o pacote de cada destino e a conferência antes de entregar (spec 010)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.abertos.motor import Motor, Pedido
from arqueia.erros import ErroArqueia
from arqueia.exportar import conferir, escrever, gguf_texto, onnx_tabela, onnx_texto, pacote
from arqueia.exportar import ficha as fc
from arqueia.familias.tabela.explicar import tipico
from arqueia.familias.texto import modelo as mt
from arqueia.servico.modelos import desachatar

FORMATOS = ("python", "onnx", "ollama")
MARGEM_GGUF = 0.05  # no logaritmo da chance; as contas do motor são em precisão simples e em outra ordem
SERIE_ONNX = "Uma previsão recalcula o passado a cada dado novo, e o ONNX só guarda contas fixas. Use em Python ou pelo serviço local."
SITE = {
    "serie": "Uma previsão recalcula o passado a cada dado novo. Faça a conta no seu servidor, em Python, e mande só o resultado para a página.",
    "texto": "O navegador não sabe cortar o texto em tokens como este modelo pede. Rode o modelo no seu servidor, em Python, e mande só a resposta para a página.",
}
SO_TEXTO = "O Ollama só abre modelos que escrevem textos."


def _f32(w: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {k: v.astype(np.float32) for k, v in w.items()}


def _pt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ------------------------------------------------------------ para onde pode ir
def destinos(ficha: dict[str, Any]) -> dict[str, Any]:
    fam, m = ficha["familia"], ficha["modelo"]
    falta = [SO_TEXTO] if fam != "texto" else gguf_texto.porque_nao(m)
    return {
        "nome": ficha["nome"], "n": ficha["n"], "familia": fam, "aviso": fc.leva_dados(ficha),
        "programa": {"serve": fam != "serie", "porque": [SERIE_ONNX] if fam == "serie" else [], "trechos": _trechos_onnx(fam, m)},
        "ollama": {"serve": not falta, "porque": falta, "conserto": fam == "texto" and not m.get("midia") and not m.get("decisoes") and bool(falta), "comando": pacote.nome_ollama(ficha["nome"])},
        "site": {"serve": fam == "tabela", "porque": [SITE[fam]] if fam in SITE else [], "trechos": {"JavaScript": pacote.exemplo_site(m["preparo"])} if fam == "tabela" else {}},
        "python": {"serve": True, "porque": [], "trechos": {"Python": _trecho_python(fam, m)}},
    }  # fmt: skip


def _trechos_onnx(fam: str, m: dict[str, Any]) -> dict[str, str]:
    if fam == "tabela":
        return dict(zip(("Python", "JavaScript"), pacote.exemplos_onnx(m["preparo"]), strict=True))
    return {"Python": _trecho_python(fam, m)} if fam == "texto" else {}


def _trecho_python(fam: str, m: dict[str, Any]) -> str:
    if fam == "tabela":
        return f"from usar import responder\n\nprint(responder([{json.dumps(tipico(m['preparo']), ensure_ascii=False)}]))\n"
    if fam == "serie":
        return f"from usar import proximos\n\nprint(proximos({m['horizonte']}))\n"
    pede = 'gerar(0)' if m.get("midia") else 'decidir("escreva aqui o pedido")' if m.get("decisoes") else 'escrever("comece aqui")'
    return f"from escrever import Modelo\n\nmodelo = Modelo()\nprint(modelo.{pede})\n"


# ------------------------------------------------------------ montar
def montar(ficha: dict[str, Any], pesos: dict[str, np.ndarray], prompt: str, formato: str, registros: Path) -> bytes:
    if formato == "python":
        return pacote.montar(ficha, pesos, prompt)
    if formato == "onnx":
        return _onnx(ficha, pesos, prompt)
    if formato == "ollama":
        return _ollama(ficha, pesos, prompt, registros)
    raise ErroArqueia("A Arqueia não conhece este destino.")


def _onnx(ficha: dict[str, Any], pesos: dict[str, np.ndarray], prompt: str) -> bytes:
    fam, m = ficha["familia"], ficha["modelo"]
    if fam == "serie":
        raise ErroArqueia(SERIE_ONNX)
    notas = {"nome": ficha["nome"], "versao": str(ficha.get("n", "")), "para_que": fc.para_que(ficha), "medido": ficha["leitura"]["placar"]}
    if fam == "tabela":
        estados = desachatar(pesos)
        dado = onnx_tabela.montar(m, estados, notas)
        r = conferir.tabela(dado, m, estados)
        return pacote.onnx(ficha, dado, f"Antes de entregar, a Arqueia mandou {_pt(r['casos'])} casos sorteados ao arquivo, com vazios e valores nunca vistos. Todas as respostas foram iguais às do modelo original.")
    redes = [_f32(w) for w in mt.separar(pesos)]
    dado = onnx_texto.montar(m, redes, notas)
    r = conferir.texto(dado, m, redes)
    return pacote.onnx(ficha, dado, f"Antes de entregar, a Arqueia comparou {_pt(r['casos'])} escolhas do arquivo com as do modelo original. Todas foram iguais.", prompt)


def _ollama(ficha: dict[str, Any], pesos: dict[str, np.ndarray], prompt: str, registros: Path) -> bytes:
    m = ficha["modelo"]
    if ficha["familia"] != "texto":
        raise ErroArqueia(SO_TEXTO)
    if falta := gguf_texto.porque_nao(m):
        raise ErroArqueia("Este desenho não abre no Ollama. " + " ".join(falta))
    w = _f32(mt.separar(pesos)[0])
    dado = gguf_texto.montar(m, w, ficha["nome"])
    r = conferir_gguf(dado, m, w, registros)
    fala = f"Antes de entregar, a Arqueia abriu o arquivo no llama.cpp e comparou {r['casos']} escolhas com as do modelo original. Todas foram iguais."
    if r["cortes"] < r["textos"]:
        fala += " Palavras que misturam letras, números e sublinhado são cortadas de outro modo, e ali o texto pode mudar."
    return pacote.ollama(ficha, dado, fala, prompt)


def conferir_gguf(dado: bytes, m: dict[str, Any], w: dict[str, np.ndarray], registros: Path, quantos: int = 24) -> dict[str, int]:
    """Abre em um motor só para isso, para não derrubar o LLM de uma conversa em andamento."""
    d, r = m["dicionario"], np.random.default_rng(1)
    n0, numero = len(d["lista"]), {p: i for i, p in enumerate(d["lista"])}
    motor = Motor(registros / "conferencia")
    with tempfile.TemporaryDirectory(prefix="arqueia-", ignore_cleanup_errors=True) as p:
        arq = Path(p) / "modelo.gguf"
        arq.write_bytes(dado)
        try:
            motor.abrir(Pedido(arq))
            iguais = cortes = 0
            for _ in range(quantos):
                ids = escrever.continuar(m, w, [int(r.integers(2, n0))], int(r.integers(1, m["contexto"] - 1)), 1.0, semente=int(r.integers(1 << 30)))
                ids = ids or [2]
                z = escrever.notas(m, w, np.array(ids))[-1].astype(float)
                l = z - z.max() - np.log(np.exp(z - z.max()).sum())
                o = motor.pedir("/completion", {"prompt": [int(i) for i in ids], "n_predict": 1, "temperature": 0, "n_probs": 20, "cache_prompt": False, "samplers": ["temperature"]})
                tops = o["completion_probabilities"][0]["top_logprobs"]
                # Empate técnico: vale o quanto a escolha dele fica abaixo da melhor nossa.
                iguais += l.max() - l[tops[0]["id"]] <= MARGEM_GGUF and all(abs(q["logprob"] - l[q["id"]]) <= MARGEM_GGUF for q in tops if q["logprob"] > -8)
                t = escrever.juntar([d["lista"][i] for i in ids if i], d)
                dele = motor.pedir("/tokenize", {"content": t})["tokens"]
                cortes += dele == [numero.get(q, 0) for q in escrever.cortar(t, d)]
        finally:
            motor.fechar()
    if iguais < quantos:
        raise ErroArqueia(f"O arquivo para o Ollama foi escrito, mas escolheu diferente em {quantos - iguais} de {quantos} testes. Por isso a Arqueia não o entregou. As versões em ONNX e em Python continuam disponíveis.")
    return {"casos": quantos, "textos": quantos, "cortes": cortes}
