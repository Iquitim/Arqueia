"""As contas de cada peça do modelo de texto, na ida e na volta. Só NumPy.

Cada camada guarda, na ida, o que a volta precisa. ``ver`` recebe os valores intermediários
quando a pessoa está olhando por dentro.
"""

from __future__ import annotations

from typing import Any

import numpy as np

F = np.float32
EPS = F(1e-6)
Pesos = dict[str, np.ndarray]


class Camada:
    def __init__(self, nome: str, pesos: Pesos, grads: Pesos) -> None:
        self.nome, self.w, self.g = nome, pesos, grads

    def peso(self, k: str) -> np.ndarray:
        return self.w[f"{self.nome}.{k}"]

    def soma_grad(self, k: str, v: np.ndarray) -> None:
        chave = f"{self.nome}.{k}"
        if chave in self.g:
            self.g[chave] += v
        else:
            self.g[chave] = v.astype(F, copy=True)


def _achatar(x: np.ndarray) -> np.ndarray:
    return x.reshape(-1, x.shape[-1])


class Norma(Camada):
    """RMSNorm: divide pela intensidade média dos números e aplica um ganho aprendido."""

    def ida(self, x: np.ndarray, ver: dict[str, Any] | None = None) -> np.ndarray:
        self.x = x
        self.r = np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + EPS)
        if ver is not None:
            ver.update(norma_entra=x, norma_rms=self.r, norma_ganho=self.peso("ganho"))
        return x / self.r * self.peso("ganho")

    def volta(self, dy: np.ndarray) -> np.ndarray:
        x, r = self.x, self.r
        self.soma_grad("ganho", (dy * x / r).reshape(-1, x.shape[-1]).sum(0))
        g = dy * self.peso("ganho")
        return g / r - x * (np.sum(g * x, axis=-1, keepdims=True) / (x.shape[-1] * r**3))


def girar(t: int, dh: int) -> tuple[np.ndarray, np.ndarray]:
    """Senos e cossenos da posição rotativa (RoPE)."""
    f = 1.0 / (10000 ** (np.arange(0, dh, 2) / dh))
    a = np.outer(np.arange(t), f)
    return np.cos(a).astype(F), np.sin(a).astype(F)


def aplicar_giro(x: np.ndarray, cos: np.ndarray, sen: np.ndarray, sentido: int = 1) -> np.ndarray:
    a, b = x[..., 0::2], x[..., 1::2]
    out = np.empty_like(x)
    out[..., 0::2] = a * cos - sentido * b * sen
    out[..., 1::2] = b * cos + sentido * a * sen
    return out


class Atencao(Camada):
    def __init__(self, nome: str, pesos: Pesos, grads: Pesos, cabecas: int, rotativa: bool) -> None:
        super().__init__(nome, pesos, grads)
        self.h, self.rotativa = cabecas, rotativa

    def _dividir(self, x: np.ndarray) -> np.ndarray:
        b, t, d = x.shape
        return x.reshape(b, t, self.h, d // self.h).transpose(0, 2, 1, 3)

    @staticmethod
    def _reunir(x: np.ndarray) -> np.ndarray:
        b, h, t, dh = x.shape
        return x.transpose(0, 2, 1, 3).reshape(b, t, h * dh)

    def ida(self, x: np.ndarray, ver: dict[str, Any] | None = None) -> np.ndarray:
        t, dh = x.shape[1], x.shape[2] // self.h
        self.x = x
        q, k, v = (self._dividir(x @ self.peso(p)) for p in ("q", "k", "v"))
        if self.rotativa:
            self.cos, self.sen = girar(t, dh)
            q, k = aplicar_giro(q, self.cos, self.sen), aplicar_giro(k, self.cos, self.sen)
        s = q @ k.transpose(0, 1, 3, 2) / F(np.sqrt(dh))
        s[..., np.triu(np.ones((t, t), bool), 1)] = -np.inf
        a = np.exp(s - s.max(-1, keepdims=True))
        a /= a.sum(-1, keepdims=True)
        self.q, self.k, self.v, self.a = q, k, v, a
        self.junto = self._reunir(a @ v)
        if ver is not None:
            ver.update(q=q, k=k, v=v, notas=s, atencao=a, junto=self.junto)
        return self.junto @ self.peso("o")

    def volta(self, dy: np.ndarray) -> np.ndarray:
        self.soma_grad("o", _achatar(self.junto).T @ _achatar(dy))
        dj = self._dividir(dy @ self.peso("o").T)
        a, dh = self.a, self.q.shape[-1]
        dv = a.transpose(0, 1, 3, 2) @ dj
        da = dj @ self.v.transpose(0, 1, 3, 2)
        ds = a * (da - np.sum(a * da, axis=-1, keepdims=True)) / F(np.sqrt(dh))
        dq, dk = ds @ self.k, ds.transpose(0, 1, 3, 2) @ self.q
        if self.rotativa:
            dq, dk = aplicar_giro(dq, self.cos, self.sen, -1), aplicar_giro(dk, self.cos, self.sen, -1)
        dx = np.zeros_like(self.x)
        plano = _achatar(self.x).T
        for p, d in (("q", dq), ("k", dk), ("v", dv)):
            g = self._reunir(d)
            self.soma_grad(p, plano @ _achatar(g))
            dx += g @ self.peso(p).T
        return dx


def _gelu(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """GELU na aproximação por tangente hiperbólica, e a sua derivada."""
    c = F(np.sqrt(2 / np.pi))
    x2 = x * x
    th = np.tanh(c * (x + F(0.044715) * x * x2))
    return F(0.5) * x * (1 + th), F(0.5) * (1 + th) + F(0.5) * x * (1 - th * th) * c * (1 + F(3 * 0.044715) * x2)


class Densa(Camada):
    def __init__(self, nome: str, pesos: Pesos, grads: Pesos, ativacao: str) -> None:
        super().__init__(nome, pesos, grads)
        self.ativ = ativacao

    def ida(self, x: np.ndarray, ver: dict[str, Any] | None = None) -> np.ndarray:
        self.x = x
        z = x @ self.peso("a") + self.peso("ab")
        if self.ativ == "gelu":
            h, self.dz = _gelu(z)
        elif self.ativ == "relu":
            self.dz = (z > 0).astype(F)
            h = z * self.dz
        else:
            s = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
            self.port = x @ self.peso("p")
            self.sw, self.dz = z * s, s + z * s * (1 - s)
            h = self.sw * self.port
        self.h = h
        if ver is not None:
            ver.update(antes_curva=z, depois_curva=h)
            if self.ativ == "swiglu":
                ver.update(porta=self.port)
        return h @ self.peso("b") + self.peso("bb")

    def volta(self, dy: np.ndarray) -> np.ndarray:
        self.soma_grad("b", _achatar(self.h).T @ _achatar(dy))
        self.soma_grad("bb", _achatar(dy).sum(0))
        dh = dy @ self.peso("b").T
        plano, extra = _achatar(self.x).T, 0
        if self.ativ == "swiglu":
            dp = dh * self.sw
            self.soma_grad("p", plano @ _achatar(dp))
            extra = dp @ self.peso("p").T
            dh = dh * self.port
        dz = dh * self.dz
        self.soma_grad("a", plano @ _achatar(dz))
        self.soma_grad("ab", _achatar(dz).sum(0))
        return dz @ self.peso("a").T + extra


class Vizinhanca(Camada):
    """Convolução causal: mistura os últimos pedaços com pesos aprendidos e passa pela GELU."""

    def __init__(self, nome: str, pesos: Pesos, grads: Pesos, janela: int) -> None:
        super().__init__(nome, pesos, grads)
        self.janela = janela

    def ida(self, x: np.ndarray, ver: dict[str, Any] | None = None) -> np.ndarray:
        self.x = x
        z = np.zeros_like(x)
        for i in range(self.janela):
            z[:, i:] += x[:, : x.shape[1] - i] @ self.peso(f"m{i}")
        z += self.peso("b")
        y, self.dz = _gelu(z)
        if ver is not None:
            ver.update(antes_curva=z, depois_curva=y)
        return y

    def volta(self, dy: np.ndarray) -> np.ndarray:
        dz = dy * self.dz
        self.soma_grad("b", _achatar(dz).sum(0))
        dx = np.zeros_like(self.x)
        for i in range(self.janela):
            t = self.x.shape[1] - i
            self.soma_grad(f"m{i}", _achatar(self.x[:, :t]).T @ _achatar(dz[:, i:]))
            dx[:, :t] += dz[:, i:] @ self.peso(f"m{i}").T
        return dx
