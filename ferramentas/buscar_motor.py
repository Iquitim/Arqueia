"""Traz o motor dos modelos abertos (llama.cpp, licença MIT) para a pasta terceiros. O pacote leva daqui.

uv run python ferramentas/buscar_motor.py
"""

from __future__ import annotations

import hashlib
import io
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "terceiros"
VERSAO = "b13605"
CASA = "https://github.com/ggml-org/llama.cpp"
MOTOR = (f"{CASA}/releases/download/{VERSAO}/llama-{VERSAO}-bin-win-vulkan-x64.zip", "bd759724743a8cdcada1f6ba3fc907b1930265446ed9bf53bba328decd2670d4")
FONTES = f"{CASA}/archive/refs/tags/{VERSAO}.tar.gz"
# O GitHub pode compactar de novo o mesmo código. Por isso a soma é do conteúdo, e não do pacote.
SOMA_FONTES = "e468ab58435649e7804f81a802d8d5f09a3f274cb4cc0bf331ea04135ff3fbd3"
LEVA = ("llama-server.exe", "llama-server-impl.dll", "llama-common.dll", "llama.dll", "mtmd.dll", "ggml.dll", "ggml-base.dll", "ggml-vulkan.dll", "libomp.dll", "LICENSE-LLVM-OpenMP")


def trazer(url: str) -> bytes:
    with httpx.Client(follow_redirects=True, timeout=120, headers={"User-Agent": "Arqueia"}) as c:
        return c.get(url).raise_for_status().content


def motor() -> None:
    url, sha = MOTOR
    b = trazer(url)
    if hashlib.sha256(b).hexdigest() != sha:
        sys.exit("O motor baixado não confere com a soma esperada.")
    pasta = DESTINO / "motor"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for n in z.namelist():
            if Path(n).name in LEVA or Path(n).name.startswith("ggml-cpu-"):
                (pasta / Path(n).name).write_bytes(z.read(n))
    print("motor:", len(list(pasta.iterdir())), "arquivos")


def conversor() -> None:
    """Só o que transforma um ajuste em GGUF, mais a licença."""
    out: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(trazer(FONTES))) as t:
        for m in t:
            n = m.name.split("/", 1)[-1]
            if m.isfile() and (n in ("convert_lora_to_gguf.py", "LICENSE") or (n.endswith(".py") and n.startswith(("conversion/", "gguf-py/gguf/")))):
                f = t.extractfile(m)
                out[n] = f.read() if f else b""
    h = hashlib.sha256()
    for n in sorted(out):
        h.update(n.encode() + b"\0" + hashlib.sha256(out[n]).digest())
    if h.hexdigest() != SOMA_FONTES:
        sys.exit(f"O conversor baixado não confere com a soma esperada: {h.hexdigest()}")
    shutil.rmtree(DESTINO / "conversor", ignore_errors=True)
    for n, b in out.items():
        p = DESTINO / "conversor" / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    shutil.copy2(DESTINO / "conversor/LICENSE", DESTINO / "motor/LICENSE-llama.cpp")
    print("conversor:", len(out), "arquivos")


if __name__ == "__main__":
    motor()
    conversor()
