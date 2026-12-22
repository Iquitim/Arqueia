"""Refaz as listas de bibliotecas do complemento de fine-tuning, com versão e SHA-256 de cada uma. Rode no Windows de 64 bits.

uv run python ferramentas/travar_treino.py

Não use --python-platform: com ele, o uv deixa de fora as bibliotecas CUDA que o PyTorch pede só no Windows.
Depois de mudar algo aqui, aumente VERSAO em src/arqueia/abertos/complemento.py e refaça a prova de fine-tuning.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "src/arqueia/abertos/treino"
PECAS = ["torch==2.16.0", "transformers==5.27.1", "peft==0.22.0", "accelerate==1.16.0", "safetensors", "gguf", "sentencepiece"]
PLACA = ["bitsandbytes==0.51.0"]
CUDA = ["--index", "https://download.pytorch.org/whl/cu132", "--index-strategy", "unsafe-best-match"]
PRECISA = {"placa": ("torch==2.16.0+cu132", "nvidia-cublas", "nvidia-cudnn-cu13", "bitsandbytes"), "processador": ("torch==2.16.0",)}


def main() -> None:
    for nome, pecas, mais in (("placa", PECAS + PLACA, CUDA), ("processador", PECAS, [])):
        with tempfile.TemporaryDirectory() as d:
            entrada = Path(d) / "pecas.in"
            entrada.write_text("\n".join(pecas), encoding="utf-8")
            saida = DESTINO / f"{nome}.txt"
            saida.unlink(missing_ok=True)
            subprocess.run(["uv", "pip", "compile", str(entrada), "--generate-hashes", "--python-version", "3.13", *mais, "--no-header", "--no-annotate", "-q", "-o", str(saida)], check=True)  # noqa: S603, S607 (só no desenvolvimento, sem texto de fora)
        texto = saida.read_text(encoding="utf-8")
        if falta := [p for p in PRECISA[nome] if p not in texto]:
            sys.exit(f"{nome}: faltou {', '.join(falta)}")
        print(nome, texto.count("=="), "bibliotecas")


if __name__ == "__main__":
    main()
