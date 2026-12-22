"""Imagens, sons e vídeos pequenos viram sequências de tokens, e voltam. O mesmo Transformer aprende todos.

- Imagem: cada quadradinho é um token, escolhido de uma paleta aprendida.
- Som: cada fatia curta é um token, escolhido de uma coleção de timbres aprendida.
- Vídeo: os quadros, um depois do outro, na mesma paleta.
"""

from __future__ import annotations

import base64
import hashlib
import io
import re
import wave
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from arqueia.dominio.entradas import MAX_ARQUIVOS, MAX_MIDIA_MB, MAX_TIPOS, MIN_EXEMPLOS
from arqueia.erros import ErroArqueia

IMAGENS, SONS, VIDEOS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}, {".wav"}, {".gif"}
MAX_TOTAL = MAX_MIDIA_MB * 1024 * 1024
TAXA, FATIA, PULO = 8000, 256, 128
LADO, CORES, QUADROS, LADO_VIDEO, TIMBRES, SEGUNDOS = 12, 16, 8, 8, 96, 1.5


def abrir_pacotes(arquivos: list[tuple[str, bytes]]) -> list[tuple[str, bytes]]:
    """Aceita arquivos soltos ou um zip com pastas. Nada é gravado em disco aqui."""
    out: list[tuple[str, bytes]] = []
    total = 0
    for nome, bruto in arquivos:
        if Path(nome).suffix.lower() != ".zip":
            out.append((nome, bruto))
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(bruto)) as z:
                for i in z.infolist():
                    if i.is_dir() or PurePosixPath(i.filename).suffix.lower() not in IMAGENS | SONS | VIDEOS:
                        continue
                    total += i.file_size
                    if len(out) >= MAX_ARQUIVOS or total > MAX_TOTAL:
                        raise ErroArqueia("O zip é grande demais. O limite é de 5 mil arquivos e 300 MB depois de aberto.")
                    out.append((i.filename, z.read(i)))
        except (zipfile.BadZipFile, RuntimeError) as e:
            raise ErroArqueia("Não consegui abrir este zip.", repr(e)) from e
    return out[:MAX_ARQUIVOS]


def _rotulo(nome: str) -> str:
    """O tipo de cada exemplo vem da pasta ou do começo do nome: gato_01.png é “gato”."""
    p = PurePosixPath(nome.replace("\\", "/"))
    if len(p.parts) > 1:
        return p.parts[-2][:30]
    base = re.split(r"[\d_()-]", p.stem.strip(), maxsplit=1)[0].strip()
    return base[:30] or "exemplo"


def importar(arquivos: list[tuple[str, bytes]], lado: int = LADO, cores: int = CORES) -> tuple[dict[str, Any], np.ndarray]:
    """(descrição, sequências). A primeira posição de cada sequência é o tipo do exemplo."""
    arquivos = abrir_pacotes(arquivos)
    grupos = {k: [a for a in arquivos if Path(a[0]).suffix.lower() in v] for k, v in (("imagem", IMAGENS), ("som", SONS), ("video", VIDEOS))}
    tipo = max(grupos, key=lambda k: len(grupos[k]))
    lote = grupos[tipo]
    if len(lote) < MIN_EXEMPLOS:
        raise ErroArqueia(f"Encontrei {len(lote)} arquivos que consigo usar. São precisos ao menos {MIN_EXEMPLOS} exemplos do mesmo tipo: PNG, JPG, WAV ou GIF.")
    partes, rotulos, ruins = [], [], 0
    ler = {"imagem": lambda b: _pixels(b, lado, 1), "video": lambda b: _pixels(b, LADO_VIDEO, QUADROS), "som": _espectro}[tipo]
    for nome, bruto in lote:
        try:
            partes.append(ler(bruto))
            rotulos.append(_rotulo(nome))
        except (OSError, ValueError, EOFError, wave.Error, SyntaxError):
            ruins += 1
    if len(partes) < MIN_EXEMPLOS:
        raise ErroArqueia("A maior parte dos arquivos não pôde ser lida. Confira se são imagens, sons WAV ou GIFs válidos.")
    if tipo == "som":
        n = int(np.clip(np.median([len(p) for p in partes]), 8, int(SEGUNDOS * TAXA / PULO)))
        silencio = np.full((1, partes[0].shape[1]), min(float(p.min()) for p in partes))
        partes = [np.concatenate([p, np.repeat(silencio, max(0, n - len(p)), 0)])[:n] for p in partes]
    livro, ids = _livro(np.stack([p.reshape(-1, p.shape[-1]) for p in partes]), TIMBRES if tipo == "som" else cores)
    nomes = sorted(set(rotulos))[:MAX_TIPOS]
    k = len(livro)
    seq = np.column_stack([[k + (nomes.index(r) if r in nomes else 0) for r in rotulos], ids]).astype(np.int16)
    desc = {"tipo": tipo, "livro": np.round(livro, 4).tolist(), "rotulos": nomes, "lado": LADO_VIDEO if tipo == "video" else lado, "quadros": QUADROS if tipo == "video" else 1, "exemplos": len(seq), "tamanho": int(ids.shape[1]), "ruins": ruins}
    return desc, seq


def _pixels(bruto: bytes, lado: int, quadros: int) -> np.ndarray:
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = 60_000_000
    with Image.open(io.BytesIO(bruto)) as im:
        total = getattr(im, "n_frames", 1)
        out = []
        for i in range(quadros):
            im.seek(min(total - 1, i * total // quadros))
            q = im.convert("RGBA")
            fundo = Image.new("RGBA", q.size, "white")
            fundo.alpha_composite(q)
            m = min(q.size)
            x, y = (q.width - m) // 2, (q.height - m) // 2
            out.append(np.asarray(fundo.convert("RGB").crop((x, y, x + m, y + m)).resize((lado, lado), Image.Resampling.BOX), float))
    return np.concatenate([o.reshape(-1, 3) for o in out])


def _espectro(bruto: bytes) -> np.ndarray:
    with wave.open(io.BytesIO(bruto)) as w:
        larg, can, taxa = w.getsampwidth(), w.getnchannels(), w.getframerate()
        dado = w.readframes(min(w.getnframes(), taxa * 10))
    if larg == 2:
        x = np.frombuffer(dado, "<i2").astype(float) / 32768
    elif larg == 1:
        x = np.frombuffer(dado, np.uint8).astype(float) / 128 - 1
    else:
        raise ValueError("largura de amostra não suportada")
    x = x[: len(x) // can * can].reshape(-1, can).mean(1)
    if taxa != TAXA:
        x = np.interp(np.arange(0, len(x) / taxa, 1 / TAXA), np.arange(len(x)) / taxa, x)
    x = x / max(1e-3, np.abs(x).max()) * 0.9
    if len(x) < FATIA * 4:
        raise ValueError("som curto demais")
    return np.log(np.abs(_fatiar(x)) + 1e-2)


def _fatiar(x: np.ndarray) -> np.ndarray:
    n = 1 + (len(x) - FATIA) // PULO
    i = np.arange(FATIA)[None] + PULO * np.arange(n)[:, None]
    return np.fft.rfft(x[i] * np.hanning(FATIA), axis=1)


def _livro(x: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Escolhe os ``k`` tokens que melhor representam todos, e troca cada um pelo mais próximo."""
    from sklearn.cluster import KMeans

    plano = x.reshape(-1, x.shape[-1])
    r = np.random.default_rng(3)
    amostra = plano[r.choice(len(plano), min(len(plano), 30_000), replace=False)]
    k = min(k, len(np.unique(amostra.round(1), axis=0)))
    m = KMeans(k, n_init=2, max_iter=60, random_state=3).fit(amostra)
    ordem = np.argsort(m.cluster_centers_.mean(1))
    novo = np.empty(k, int)
    novo[ordem] = np.arange(k)
    ids = np.concatenate([m.predict(plano[i : i + 100_000]) for i in range(0, len(plano), 100_000)])
    return m.cluster_centers_[ordem], novo[ids].reshape(x.shape[:2])


def vocabulario(desc: dict[str, Any]) -> list[str]:
    nome = "som" if desc["tipo"] == "som" else "cor"
    return [f"{nome} {i + 1}" for i in range(len(desc["livro"]))] + list(desc["rotulos"])


def dividir(seq: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exemplos iguais caem sempre na mesma parte."""
    h = np.array([hashlib.sha256(s.tobytes()).digest()[0] % 10 for s in seq])
    ps = [seq[h < 8], seq[h == 8], seq[h == 9]]
    if min(len(p) for p in ps) < 2:
        n = len(seq)
        ps = [seq[: int(n * 0.8)], seq[int(n * 0.8) : int(n * 0.9)], seq[int(n * 0.9) :]]
    return tuple(p.astype(np.int64) for p in ps)  # type: ignore[return-value]


def mostrar(desc: dict[str, Any], ids: list[int]) -> dict[str, Any]:
    """Tokens → algo que a tela mostra: quadros de cores ou um WAV."""
    k = len(desc["livro"])
    ids = [min(i, k - 1) for i in ids][: desc["tamanho"]]
    livro = np.array(desc["livro"])
    if desc["tipo"] != "som":
        hexa = ["#" + "".join(f"{int(np.clip(round(c), 0, 255)):02x}" for c in cor) for cor in livro]
        q = desc["lado"] ** 2
        cheio = ids + [k - 1] * (desc["tamanho"] - len(ids))
        return {"tipo": desc["tipo"], "lado": desc["lado"], "quadros": [[hexa[i] for i in cheio[j : j + q]] for j in range(0, desc["tamanho"], q)]}
    x = _ondas(np.exp(livro[ids]) - 1e-2)
    s = io.BytesIO()
    with wave.open(s, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes())
    forma = np.abs(x[: len(x) // 120 * 120].reshape(120, -1)).max(1) if len(x) >= 120 else np.abs(x)
    return {"tipo": "som", "wav": "data:audio/wav;base64," + base64.b64encode(s.getvalue()).decode(), "forma": np.round(forma, 3).tolist()}


def mostrar_escritos(desc: dict[str, Any] | None, escritos: list[list[Any]]) -> list[list[Any]]:
    """As amostras do treino guardam tokens. A tela recebe o desenho ou o som de cada uma."""
    return [[p, mostrar(desc, s) if isinstance(s, list) else s] for p, s in escritos] if desc else escritos


def _ondas(mag: np.ndarray) -> np.ndarray:
    """Griffin-Lim: procura uma onda que tenha as intensidades pedidas."""
    n = FATIA + PULO * (len(mag) - 1)
    jan, r = np.hanning(FATIA), np.random.default_rng(0)
    fase = np.exp(2j * np.pi * r.random(mag.shape))
    x = np.zeros(n)
    for _ in range(40):
        q = np.fft.irfft(np.maximum(mag, 0) * fase, FATIA, axis=1) * jan
        x, soma = np.zeros(n), np.zeros(n)
        for i, f in enumerate(q):
            x[i * PULO : i * PULO + FATIA] += f
            soma[i * PULO : i * PULO + FATIA] += jan**2
        x /= np.maximum(soma, 1e-2)
        e = _fatiar(x)
        fase = e / np.maximum(np.abs(e), 1e-9)
    return x / max(1e-3, np.abs(x).max()) * 0.8
