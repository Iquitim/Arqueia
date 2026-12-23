"""Um SLM em GGUF, o formato do Ollama, do llama.cpp e do LM Studio (RF-1014).

Só cabe o desenho da família Llama. ``porque_nao`` diz em palavras o que impede, para a tela mostrar.
"""

from __future__ import annotations

import struct
from typing import Any

import numpy as np

ALINHA = 32
U32, F32, BOOL, TEXTO, LISTA, U64, I32 = 4, 6, 7, 8, 9, 10, 5
COMUM, SOLTO = 1, 2  # tipo de cada token: normal e desconhecido
EPSILON = 1e-6

Pesos = dict[str, np.ndarray]


# ------------------------------------------------------------ o que cabe
def _meio(m: dict[str, Any]) -> list[dict[str, Any]] | None:
    """As peças entre o embedding e a normalização final, se estiverem em fila."""
    ps = m["pecas"]
    em_fila = all(p["de"] == ([ps[i - 1]["id"]] if i else []) for i, p in enumerate(ps))
    if not em_fila or [p["tipo"] for p in ps[:2]] != ["tokenizador", "embedding"] or [p["tipo"] for p in ps[-2:]] != ["norma", "proxima"]:
        return None
    return ps[2:-2]


def porque_nao(m: dict[str, Any]) -> list[str]:
    """O que falta para este SLM abrir no Ollama. Lista vazia: cabe."""
    if m.get("midia"):
        return ["Ele cria imagens, sons ou vídeos, e o Ollama só escreve textos."]
    if m.get("decisoes"):
        return ["Ele decide entre opções, e o Ollama só escreve textos."]
    falta = []
    if m["dicionario"]["modo"] != "parte":
        falta.append("Os tokens precisam ser por parte (BPE).")
    emb, fim, meio = next(p for p in m["pecas"] if p["tipo"] == "embedding"), next(p for p in m["pecas"] if p["tipo"] == "proxima"), _meio(m)
    if emb["params"]["posicao"] != "rotativa":
        falta.append("A posição precisa ser rotativa (RoPE).")
    if fim["params"].get("vies", True):
        falta.append("A saída não pode ter viés.")
    if meio is None or not meio or len(meio) % 2 or any(p["tipo"] != ("densa" if i % 2 else "atencao") for i, p in enumerate(meio)):
        return [*falta, "As camadas precisam alternar atenção e feed-forward, em fila, com uma normalização no fim."]
    if any(p["params"]["norma"] != "antes" or not p["params"]["atalho"] for p in meio):
        falta.append("Cada peça precisa de normalização antes e de conexão residual.")
    if any(p["params"]["ativacao"] != "swiglu" for p in meio[1::2]):
        falta.append("O feed-forward precisa usar SwiGLU.")
    if len({p["params"]["cabecas"] for p in meio[::2]}) > 1 or len({p["params"]["expansao"] for p in meio[1::2]}) > 1:
        falta.append("Todas as camadas precisam ter o mesmo número de cabeças e a mesma expansão.")
    return falta


# ------------------------------------------------------------ tokens
def _letras_de_bytes() -> dict[int, str]:
    """O alfabeto do GPT-2: cada byte vira uma letra visível, e o espaço vira Ġ."""
    vis = [*range(33, 127), *range(161, 173), *range(174, 256)]
    return {**{b: chr(b) for b in vis}, **{b: chr(256 + n) for n, b in enumerate(b for b in range(256) if b not in vis)}}


BYTES = _letras_de_bytes()


def _visivel(t: str) -> str:
    return "".join(BYTES[b] for b in t.encode())


def tokens(d: dict[str, Any]) -> tuple[list[str], list[str]]:
    """O vocabulário e as junções, com os mesmos números da Arqueia.

    Uma letra que ela nunca viu fica de fora do pedido. Dar uma vaga a cada byte desconhecido mudaria as chances de todos os outros.
    """
    lista = ["<unk>", *(_visivel(t) for t in d["lista"][1:])]
    juncoes = []
    for t in d["lista"][1:]:  # uma letra acentuada são dois bytes ou mais: as primeiras junções a refazem
        if len(t) == 1:
            bs = [BYTES[b] for b in t.encode()]
            juncoes += [f"{''.join(bs[:i])} {bs[i]}" for i in range(1, len(bs))]
    juncoes = list(dict.fromkeys([*juncoes, *(f"{_visivel(a)} {_visivel(b)}" for a, b in d["juncoes"])]))
    return lista, juncoes


# ------------------------------------------------------------ o arquivo
def _texto(t: str) -> bytes:
    b = t.encode()
    return struct.pack("<Q", len(b)) + b


def _campo(k: str, tipo: int, v: Any, dentro: int = 0) -> bytes:
    formato = {U32: "<I", I32: "<i", F32: "<f", BOOL: "<?", U64: "<Q"}

    def um(x: Any, t: int) -> bytes:
        return _texto(x) if t == TEXTO else struct.pack(formato[t], x)

    corpo = struct.pack("<IQ", dentro, len(v)) + b"".join(um(x, dentro) for x in v) if tipo == LISTA else um(v, tipo)
    return _texto(k) + struct.pack("<I", tipo) + corpo


def arquivo(campos: list[bytes], pesos: Pesos) -> bytes:
    """GGUF versão 3, tudo em precisão simples. As dimensões vão da que mais varia para a que menos varia."""
    cabeca, dados, pos = [], [], 0
    for k, v in pesos.items():
        b = np.ascontiguousarray(v, "<f4").tobytes()
        cabeca.append(_texto(k) + struct.pack(f"<I{v.ndim}QIQ", v.ndim, *reversed(v.shape), 0, pos))
        b += b"\0" * (-len(b) % ALINHA)
        dados.append(b)
        pos += len(b)
    antes = b"GGUF" + struct.pack("<IQQ", 3, len(pesos), len(campos)) + b"".join(campos) + b"".join(cabeca)
    return antes + b"\0" * (-len(antes) % ALINHA) + b"".join(dados)


CONVERSA = "{% for m in messages %}{% if m['role'] == 'system' %}Instrução: {{ m['content'] }}. {% else %}{{ m['content'] }}{% endif %}{% endfor %}"


def montar(m: dict[str, Any], w: Pesos, nome: str) -> bytes:
    """Só chame depois de ``porque_nao`` devolver uma lista vazia."""
    meio, ps = _meio(m) or [], m["pecas"]
    lista, juncoes = tokens(m["dicionario"])
    tabela = w[f"{ps[1]['id']}.tabela"]
    d, h = tabela.shape[1], int(meio[0]["params"]["cabecas"])
    ats, dens = [p["id"] for p in meio[::2]], [p["id"] for p in meio[1::2]]
    campos = [
        _campo("general.architecture", TEXTO, "llama"), _campo("general.name", TEXTO, nome), _campo("general.file_type", U32, 0),
        _campo("llama.context_length", U32, m["contexto"]), _campo("llama.embedding_length", U32, d), _campo("llama.block_count", U32, len(ats)),
        _campo("llama.feed_forward_length", U32, w[f"{dens[0]}.a"].shape[1]), _campo("llama.attention.head_count", U32, h), _campo("llama.attention.head_count_kv", U32, h),
        _campo("llama.attention.layer_norm_rms_epsilon", F32, EPSILON), _campo("llama.rope.dimension_count", U32, d // h), _campo("llama.rope.freq_base", F32, 10000.0),
        _campo("llama.vocab_size", U32, len(lista)), _campo("tokenizer.ggml.model", TEXTO, "gpt2"), _campo("tokenizer.ggml.pre", TEXTO, "gpt-2"),
        _campo("tokenizer.ggml.tokens", LISTA, lista, TEXTO), _campo("tokenizer.ggml.token_type", LISTA, [SOLTO] + [COMUM] * (len(lista) - 1), I32),
        _campo("tokenizer.ggml.merges", LISTA, juncoes, TEXTO), _campo("tokenizer.ggml.unknown_token_id", U32, 0), _campo("tokenizer.ggml.eos_token_id", U32, 1),
        _campo("tokenizer.ggml.add_bos_token", BOOL, False), _campo("tokenizer.chat_template", TEXTO, CONVERSA),
    ]  # fmt: skip
    out = {"token_embd.weight": tabela}
    for i, (a, f) in enumerate(zip(ats, dens, strict=True)):
        out[f"blk.{i}.attn_norm.weight"], out[f"blk.{i}.ffn_norm.weight"] = w[f"{a}.n.ganho"], w[f"{f}.n.ganho"]
        for k, n in zip("qkvo", ("attn_q", "attn_k", "attn_v", "attn_output"), strict=True):
            out[f"blk.{i}.{n}.weight"] = w[f"{a}.{k}"].T
        for k, n in (("a", "ffn_gate"), ("p", "ffn_up"), ("b", "ffn_down")):
            out[f"blk.{i}.{n}.weight"] = w[f"{f}.{k}"].T
        out[f"blk.{i}.ffn_gate.bias"], out[f"blk.{i}.ffn_down.bias"] = w[f"{f}.ab"], w[f"{f}.bb"]
    out["output_norm.weight"] = w[f"{ps[-2]['id']}.ganho"]
    if not ps[-1]["params"]["divide"]:
        out["output.weight"] = w[f"{ps[-1]['id']}.saida"].T
    return arquivo(campos, out)
