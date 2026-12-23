"""Une um fine-tuning ao modelo original, em um GGUF só (RF-1013).

O ajuste mexe só na atenção. Essas matrizes são abertas, somadas ao ajuste e guardadas em 8 bits; o resto do arquivo é copiado
como está. Assim o resultado é o mesmo modelo que a pessoa testou na Arqueia, sem precisar das peças de treino.
"""

from __future__ import annotations

import mmap
import struct
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia

F32, F16, Q8_0, Q4_K, Q6_K, BF16 = 0, 1, 8, 12, 14, 30
# tipo: (números por bloco, bytes por bloco)
BLOCO = {F32: (1, 4), F16: (1, 2), Q8_0: (32, 34), Q4_K: (256, 144), Q6_K: (256, 210), BF16: (1, 2)}
_FIXO = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
ESTRANHO = "Este arquivo não é um modelo que a Arqueia saiba unir."


@dataclass
class Peso:
    nome: str
    forma: tuple[int, ...]  # como no NumPy: a última dimensão é a que varia primeiro
    tipo: int
    pos: int


class Leitor:
    """O cabeçalho de um GGUF e os pesos dele, sem carregar o arquivo inteiro."""

    def __init__(self, caminho: Path) -> None:
        if caminho.stat().st_size < 24:
            raise ErroArqueia(ESTRANHO)
        with caminho.open("rb") as f:
            self.b = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            self._ler()
        except (struct.error, UnicodeDecodeError, KeyError, IndexError, OverflowError) as e:
            self.b.close()
            raise ErroArqueia(ESTRANHO, repr(e)) from e

    def _ler(self) -> None:
        self._p = 4
        versao, n, self.n_campos = self._um("I"), self._um("Q"), self._um("Q")
        if self.b[:4] != b"GGUF" or versao < 2:
            raise ErroArqueia(ESTRANHO)
        inicio, self.campos = self._p, {}
        for _ in range(self.n_campos):
            k = self._texto()
            self.campos[k] = self._valor(self._um("I"))
        self.crus = self.b[inicio : self._p]  # os campos seguem para o arquivo novo sem mudar um byte
        self.pesos: dict[str, Peso] = {}
        for _ in range(n):
            nome = self._texto()
            dims = [self._um("Q") for _ in range(self._um("I"))]
            self.pesos[nome] = Peso(nome, tuple(reversed(dims)), self._um("I"), self._um("Q"))
        self.alinha = int(self.campos.get("general.alignment", 32))
        self.dados = self._p + (-self._p % self.alinha)

    def _um(self, f: str) -> Any:
        v = struct.unpack_from(f"<{f}", self.b, self._p)[0]
        self._p += struct.calcsize(f"<{f}")
        return v

    def _texto(self) -> str:
        n = self._um("Q")
        t = self.b[self._p : self._p + n].decode("utf-8", "replace")
        self._p += n
        return t

    def _valor(self, tipo: int) -> Any:
        if tipo == 8:
            return self._texto()
        if tipo != 9:
            return self._um(_FIXO[tipo])
        dentro, n = self._um("I"), self._um("Q")
        if dentro in _FIXO:  # listas de números não interessam aqui: só pula
            self._p += n * struct.calcsize(f"<{_FIXO[dentro]}")
            return None
        for _ in range(n):
            self._valor(dentro)
        return None

    def fim(self, p: Peso) -> int:
        """Onde os bytes deste peso acabam. Vale para qualquer tipo, até os que não sabemos abrir."""
        depois = [q.pos for q in self.pesos.values() if q.pos > p.pos]
        return self.dados + min(depois) if depois else len(self.b)

    def abrir(self, p: Peso) -> np.ndarray:
        if p.tipo not in BLOCO:
            raise ErroArqueia("O modelo original está guardado de um jeito que a Arqueia não sabe unir. Leve o ajuste separado.")
        por, bytes_ = BLOCO[p.tipo]
        n = int(np.prod(p.forma)) // por
        i = self.dados + p.pos
        return _abrir(p.tipo, np.frombuffer(self.b[i : i + n * bytes_], np.uint8).reshape(n, bytes_)).reshape(p.forma)

    def fechar(self) -> None:
        self.b.close()


# ------------------------------------------------------------ guardar menor
def _f16(b: np.ndarray) -> np.ndarray:
    return b.copy().view("<f2").astype(np.float32)


def _abrir(tipo: int, b: np.ndarray) -> np.ndarray:
    n = len(b)
    if tipo == F32:
        return b.copy().view("<f4")
    if tipo == F16:
        return _f16(b)
    if tipo == BF16:
        return (b.copy().view("<u2").astype(np.uint32) << 16).view(np.float32)
    if tipo == Q8_0:
        return b[:, 2:].copy().view(np.int8).astype(np.float32) * _f16(b[:, :2])
    if tipo == Q4_K:
        d, m, x, y, z = _f16(b[:, :2]), _f16(b[:, 2:4]), b[:, 4:8], b[:, 8:12], b[:, 12:16]
        escala = np.concatenate([x & 63, (z & 15) | ((x >> 2) & 48)], 1).astype(np.float32) * d
        minimo = np.concatenate([y & 63, (z >> 4) | ((y >> 2) & 48)], 1).astype(np.float32) * m
        q = b[:, 16:].reshape(n, 4, 32)
        q = np.stack([q & 15, q >> 4], 2).reshape(n, 8, 32).astype(np.float32)
        return q * escala[:, :, None] - minimo[:, :, None]
    baixo, alto, escala, d = b[:, :128].reshape(n, 2, 64), b[:, 128:192].reshape(n, 2, 32), b[:, 192:208].copy().view(np.int8).astype(np.float32), _f16(b[:, 208:])
    q = np.concatenate([baixo & 15, baixo >> 4], 2).reshape(n, 2, 4, 32)
    q = q | (np.stack([(alto >> s) & 3 for s in (0, 2, 4, 6)], 2) << 4)
    return (q.reshape(n, 16, 16).astype(np.float32) - 32) * (escala * d)[:, :, None]


def em_8_bits(x: np.ndarray) -> bytes:
    b = x.reshape(-1, 32)
    maior = np.abs(b).max(1, keepdims=True)
    d = maior / 127
    q = b * np.divide(1, d, out=np.zeros_like(d), where=d > 0)
    inteiro = np.floor(np.abs(q))
    q = (np.sign(q) * (inteiro + np.floor(2 * (np.abs(q) - inteiro)))).astype(np.int8)  # arredonda como o llama.cpp
    return np.concatenate([d.astype("<f2").view(np.uint8).reshape(-1, 2), q.view(np.uint8)], 1).tobytes()


# ------------------------------------------------------------ unir
def _mudancas(aj: Leitor, base: Leitor) -> dict[str, tuple[Peso, Peso]]:
    pares = {n.removesuffix(".lora_a"): (p, aj.pesos[n.removesuffix("a") + "b"]) for n, p in aj.pesos.items() if n.endswith(".lora_a")}
    if not pares or len(pares) * 2 != len(aj.pesos) or set(pares) - set(base.pesos) or aj.campos.get("general.architecture") != base.campos.get("general.architecture"):
        raise ErroArqueia("Este ajuste foi feito para outro modelo.")
    return pares


def unir(original: Path, ajuste: Path, saida: Path, andou: Callable[[float], None] = lambda _: None) -> None:
    """Escreve ``saida``. O original e o ajuste só são lidos."""
    base, aj = Leitor(original), None
    try:
        aj = Leitor(ajuste)
        _escrever(base, aj, _mudancas(aj, base), saida, andou)
    except BaseException:
        saida.unlink(missing_ok=True)
        raise
    finally:
        base.fechar()
        if aj:
            aj.fechar()


def _escrever(base: Leitor, aj: Leitor, muda: dict[str, tuple[Peso, Peso]], saida: Path, andou: Callable[[float], None]) -> None:
    alfa = float(aj.campos["adapter.lora.alpha"])
    tipos = {n: Q8_0 if n in muda and p.forma[-1] % 32 == 0 else F16 if n in muda else p.tipo for n, p in base.pesos.items()}
    tamanho, pos, onde = {}, 0, {}
    for n, p in base.pesos.items():
        por, bytes_ = BLOCO.get(tipos[n], (1, 0))
        tamanho[n] = int(np.prod(p.forma)) // por * bytes_ if n in muda else base.fim(p) - base.dados - p.pos
        onde[n] = pos
        pos += tamanho[n] + (-tamanho[n] % base.alinha)
    with saida.open("wb") as f:
        f.write(b"GGUF" + struct.pack("<IQQ", 3, len(base.pesos), base.n_campos) + base.crus)
        for n, p in base.pesos.items():
            b = n.encode()
            f.write(struct.pack("<Q", len(b)) + b + struct.pack(f"<I{len(p.forma)}QIQ", len(p.forma), *reversed(p.forma), tipos[n], onde[n]))
        f.write(b"\0" * (-f.tell() % base.alinha))
        for i, (n, p) in enumerate(base.pesos.items()):
            if n in muda:
                a, b = (aj.abrir(q) for q in muda[n])
                w = base.abrir(p) + (b @ a) * np.float32(alfa / a.shape[0])
                f.write(em_8_bits(w) if tipos[n] == Q8_0 else w.astype("<f2").tobytes())
            else:
                ini, passo = base.dados + p.pos, 1 << 24
                for k in range(ini, ini + tamanho[n], passo):
                    f.write(base.b[k : min(k + passo, ini + tamanho[n])])
            f.write(b"\0" * (-tamanho[n] % base.alinha))
            andou((i + 1) / len(base.pesos))
