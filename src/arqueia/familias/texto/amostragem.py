"""Do logit à escolha: temperatura, top-k e top-p, nesta ordem, como nos modelos grandes."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

QUASE_ZERO = 0.01  # daqui para baixo, a temperatura vale zero


@dataclass(frozen=True)
class Amostragem:
    """``temperatura`` 0 escolhe sempre o mais provável. ``top_k`` 0 e ``top_p`` 1 não cortam nada."""

    temperatura: float = 0.8
    top_k: int = 0
    top_p: float = 1.0

    @property
    def certa(self) -> bool:
        return self.temperatura <= QUASE_ZERO

    @property
    def corta(self) -> bool:
        return not self.certa and (self.top_k > 0 or self.top_p < 1)


def softmax(z: np.ndarray, temperatura: float = 1.0) -> np.ndarray:
    """Logits → chances, sem corte. A temperatura zero põe tudo no maior."""
    z = z.astype(np.float64)
    if temperatura <= QUASE_ZERO:
        return (np.arange(z.shape[-1]) == z.argmax(-1)[..., None]).astype(np.float64)
    p = np.exp((z - z.max(-1, keepdims=True)) / temperatura)
    return p / p.sum(-1, keepdims=True)


def cortar(p: np.ndarray, a: Amostragem) -> np.ndarray:
    """Zera quem fica fora do top-k e do top-p e refaz a soma para 1. Ao menos um token sempre fica."""
    if not a.corta:
        return p
    ordem = np.argsort(-p, axis=-1, kind="stable")
    q = np.take_along_axis(p, ordem, -1)
    if a.top_k > 0:
        q[..., a.top_k :] = 0
        q /= q.sum(-1, keepdims=True)
    if a.top_p < 1:
        q[np.cumsum(q, -1) - q >= a.top_p] = 0  # a soma de quem veio antes já chegou lá
        q /= q.sum(-1, keepdims=True)
    out = np.zeros_like(p)
    np.put_along_axis(out, ordem, q, -1)
    return out


def sortear(z: np.ndarray, a: Amostragem, r: np.random.Generator) -> int:
    if a.certa:
        return int(z.argmax())
    p = cortar(softmax(z, a.temperatura), a)
    return int(r.choice(len(p), p=p / p.sum()))
