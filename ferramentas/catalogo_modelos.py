"""Fotografa os modelos do catálogo: revisão, tamanho e SHA-256 de cada arquivo, direto do Hugging Face.

uv run python ferramentas/catalogo_modelos.py

Os textos e as notas são escritos à mão em src/arqueia/abertos/modelos.py. O que se mede fica em arquivos.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import httpx

DESTINO = Path(__file__).resolve().parents[1] / "src/arqueia/abertos/arquivos.json"
# id: (repositório do GGUF, [arquivos], repositório original para fine-tuning)
MODELOS = {
    "granite-4-350m": ("ibm-granite/granite-4.0-350m-GGUF", ["granite-4.0-350m-Q4_K_M.gguf", "granite-4.0-350m-Q8_0.gguf"], None),
    "qwen3-06b": ("Qwen/Qwen3-0.6B-GGUF", ["Qwen3-0.6B-Q8_0.gguf"], "Qwen/Qwen3-0.6B"),
    "qwen35-08b": ("ggml-org/Qwen3.5-0.8B-GGUF", ["Qwen3.5-0.8B-Q8_0.gguf"], "Qwen/Qwen3.5-0.8B"),
    "smollm3-3b": ("ggml-org/SmolLM3-3B-GGUF", ["SmolLM3-Q4_K_M.gguf", "SmolLM3-Q8_0.gguf"], "HuggingFaceTB/SmolLM3-3B"),
    "ministral3-3b": ("mistralai/Ministral-3-3B-Instruct-2512-GGUF", ["Ministral-3-3B-Instruct-2512-Q4_K_M.gguf", "Ministral-3-3B-Instruct-2512-Q8_0.gguf"], None),
    "granite42-3b": ("ibm-granite/granite-4.2-3b-GGUF", ["granite-4.2-3b-Q4_K_M.gguf", "granite-4.2-3b-Q8_0.gguf"], "ibm-granite/granite-4.2-3b"),
    "gemma4-e2b": ("ggml-org/gemma-4-E2B-it-GGUF", ["gemma-4-E2B-it-Q4_0.gguf", "gemma-4-E2B-it-Q8_0.gguf"], None),
    "qwen35-4b": ("ggml-org/Qwen3.5-4B-GGUF", ["Qwen3.5-4B-Q4_K_M.gguf", "Qwen3.5-4B-Q8_0.gguf"], None),
    "gemma4-e4b": ("google/gemma-4-E4B-it-qat-q4_0-gguf", ["gemma-4-E4B_q4_0-it.gguf"], None),
    "ministral3-8b": ("mistralai/Ministral-3-8B-Instruct-2512-GGUF", ["Ministral-3-8B-Instruct-2512-Q4_K_M.gguf"], None),
    "granite42-8b": ("ibm-granite/granite-4.2-8b-GGUF", ["granite-4.2-8b-Q4_K_M.gguf"], None),
    "gemma4-12b": ("google/gemma-4-12B-it-qat-q4_0-gguf", ["gemma-4-12b-it-qat-q4_0.gguf"], None),
    "gpt-oss-20b": ("ggml-org/gpt-oss-20b-GGUF", ["gpt-oss-20b-MXFP4.gguf"], None),
    "qwen38-27b": ("ggml-org/Qwen3.8-27B-GGUF", ["Qwen3.8-27B-Q4_K_M.gguf"], None),
}
SERVE = (".safetensors", ".json", ".jinja", "merges.txt")


def _repo(c: httpx.Client, repo: str) -> dict:
    r = c.get(f"https://huggingface.co/api/models/{repo}", params={"blobs": "true"})
    r.raise_for_status()
    d = r.json()
    if d.get("gated"):
        raise SystemExit(f"{repo} pede cadastro e não entra no catálogo.")
    return d


def _um(c: httpx.Client, repo: str, rev: str, s: dict) -> dict:
    lfs = s.get("lfs")
    sha = lfs["sha256"] if lfs else hashlib.sha256(c.get(f"https://huggingface.co/{repo}/resolve/{rev}/{s['rfilename']}").raise_for_status().content).hexdigest()
    return {"nome": s["rfilename"], "tamanho": s["size"], "sha256": sha}


def main() -> None:
    out = {}
    with httpx.Client(follow_redirects=True, timeout=60, headers={"User-Agent": "Arqueia"}) as c:
        for k, (repo, nomes, original) in MODELOS.items():
            d = _repo(c, repo)
            por = {s["rfilename"]: s for s in d["siblings"]}
            q = {"repo": repo, "rev": d["sha"], "licenca": d["cardData"]["license"], "contexto": d["gguf"]["context_length"], "parametros": d["gguf"]["total"], "arquivos": [_um(c, repo, d["sha"], por[n]) for n in nomes]}
            if original:
                o = _repo(c, original)
                q["original"] = {"repo": original, "rev": o["sha"], "licenca": o["cardData"]["license"], "arquivos": [_um(c, original, o["sha"], s) for s in o["siblings"] if s["rfilename"].endswith(SERVE) and "/" not in s["rfilename"]]}
            out[k] = q
            print(k, q["licenca"], sum(a["tamanho"] for a in q["arquivos"][:1]) >> 20, "MB")
    DESTINO.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
