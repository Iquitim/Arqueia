"""Monta o modelo de texto a partir das peças do canvas e calcula ida, volta e escrita."""

from __future__ import annotations

from typing import Any

import numpy as np

from arqueia.erros import ErroArqueia
from arqueia.familias.texto.amostragem import Amostragem, sortear
from arqueia.familias.texto.camadas import Atencao, Densa, F, Norma, Vizinhanca

PADRAO = Amostragem()
COM_CORPO = ("atencao", "densa", "vizinhanca")


def _formas(pecas: list[dict[str, Any]], vocab: int, contexto: int) -> dict[str, tuple[int, ...]]:
    """O tamanho de cada tabela de pesos. É daqui que sai a contagem de parâmetros."""
    d = next(int(p["params"]["d"]) for p in pecas if p["tipo"] == "embedding")
    f: dict[str, tuple[int, ...]] = {}
    for p in pecas:
        i, t, a = p["id"], p["tipo"], p["params"]
        if t == "embedding":
            f[f"{i}.tabela"] = (vocab, d)
            if a["posicao"] == "aprendida":
                f[f"{i}.posicao"] = (contexto, d)
        elif t == "atencao":
            f |= {f"{i}.{k}": (d, d) for k in "qkvo"}
        elif t == "densa":
            e = int(d * a["expansao"])
            f |= {f"{i}.a": (d, e), f"{i}.ab": (e,), f"{i}.b": (e, d), f"{i}.bb": (d,)}
            if a["ativacao"] == "swiglu":
                f[f"{i}.p"] = (d, e)
        elif t == "vizinhanca":
            f |= {f"{i}.m{k}": (d, d) for k in range(int(a["janela"]))} | {f"{i}.b": (d,)}
        elif t == "norma":
            f[f"{i}.ganho"] = (d,)
        elif t == "proxima":
            f[f"{i}.vies"] = (vocab,)
            if not a["divide"]:
                f[f"{i}.saida"] = (d, vocab)
        if t in COM_CORPO and a["norma"] != "sem":
            f[f"{i}.n.ganho"] = (d,)
    return f


def com_vies(saida: dict[str, Any]) -> bool:
    """Os modelos de antes da 0.2.3 não dizem, e sempre têm o viés na saída."""
    return bool(saida["params"].get("vies", True))


def contar(pecas: list[dict[str, Any]], vocab: int, contexto: int) -> dict[str, int]:
    """Pesos por peça, sem criar o modelo."""
    out: dict[str, int] = {}
    sem = {f"{p['id']}.vies" for p in pecas if p["tipo"] == "proxima" and not com_vies(p)}
    for k, forma in _formas(pecas, vocab, contexto).items():
        if k in sem:  # fica no arquivo, sempre em zero
            continue
        i = k.split(".", 1)[0]
        out[i] = out.get(i, 0) + int(np.prod(forma))
    return out


def herdar(base: dict[str, Any], pesos: dict[str, np.ndarray], pecas: list[dict[str, Any]], vocab: int, contexto: int) -> dict[str, np.ndarray]:
    """Fine-tuning: os pesos de um modelo pronto, postos nas peças deste desenho. As peças se correspondem pela ordem."""
    de = _formas(base["pecas"], base["vocab"], base["contexto"])
    if [p["tipo"] for p in base["pecas"]] == [p["tipo"] for p in pecas]:
        nomes = {a["id"]: b["id"] for a, b in zip(base["pecas"], pecas, strict=True)}
        novo = {f"{nomes[k.split('.', 1)[0]]}.{k.split('.', 1)[1]}": pesos[k] for k in de}
        if {k: v.shape for k, v in novo.items()} == _formas(pecas, vocab, contexto):
            for p in pecas:
                if p["tipo"] == "proxima" and not com_vies(p):
                    novo[f"{p['id']}.vies"] = np.zeros_like(novo[f"{p['id']}.vies"])
            return novo
    raise ErroArqueia("Fine-tuning continua os mesmos pesos, então as peças precisam ser iguais às do modelo de partida. Use o desenho dele ou treine do zero.")


def juntar(redes: list[ModeloTexto]) -> dict[str, np.ndarray]:
    """Os pesos de uma ou mais redes de mesmo desenho, em um arquivo só: ``w/``, ``w2/``, ``w3/``…"""
    return {f"w{i or ''}/{k}": v for i, q in zip([0, *range(2, len(redes) + 1)], redes, strict=True) for k, v in q.w.items()}


def separar(pesos: dict[str, np.ndarray]) -> list[dict[str, np.ndarray]]:
    """O contrário de ``juntar``. Os arquivos antigos têm uma rede só."""
    out: dict[int, dict[str, np.ndarray]] = {}
    for k, v in pesos.items():
        antes, _, nome = k.partition("/")
        if nome and antes[0] == "w" and (antes == "w" or antes[1:].isdigit()):
            out.setdefault(int(antes[1:] or 1), {})[nome] = v
    return [out[i] for i in sorted(out)]


class ModeloTexto:
    """``pecas``: lista ordenada de {id, tipo, params, de}. ``de`` diz quem alimenta cada peça."""

    def __init__(self, pecas: list[dict[str, Any]], vocab: int, contexto: int, semente: int = 1, pesos: dict[str, np.ndarray] | None = None) -> None:
        self.pecas, self.vocab, self.contexto = pecas, vocab, contexto
        self.emb = next(p for p in pecas if p["tipo"] == "embedding")
        self.fim = next(p for p in pecas if p["tipo"] == "proxima")
        self.d = int(self.emb["params"]["d"])
        self.rotativa = self.emb["params"]["posicao"] == "rotativa"
        formas = _formas(pecas, vocab, contexto)
        if pesos is None:
            self.w = self._sortear(formas, semente)
        else:
            if {k: v.shape for k, v in pesos.items()} != formas:
                raise ErroArqueia("Os pesos guardados não combinam com o desenho deste modelo.")
            self.w = {k: v.astype(F, copy=False) for k, v in pesos.items()}
        self.g: dict[str, np.ndarray] = {}
        self.corpo, self.normas = {}, {}
        for p in pecas:
            self._montar(p)

    def _sortear(self, formas: dict[str, tuple[int, ...]], semente: int) -> dict[str, np.ndarray]:
        r = np.random.default_rng(semente)
        fundo = max(1, sum(p["tipo"] in COM_CORPO for p in self.pecas))
        w = {}
        for k, forma in formas.items():
            fim = k.rsplit(".", 1)[1]
            if fim == "ganho":
                w[k] = np.ones(forma, F)
            elif len(forma) == 1:
                w[k] = np.zeros(forma, F)
            else:
                escala = 0.05 if fim in ("tabela", "posicao", "saida") else 1 / np.sqrt(forma[0])
                if fim == "o" or (fim == "b"):  # as saídas dos ramos começam pequenas, e o treino fica estável
                    escala /= np.sqrt(2 * fundo)
                w[k] = r.normal(0, escala, forma).astype(F)
        return w

    def tabela_inicial(self, semente: int) -> np.ndarray:
        """Os embeddings como nasceram, antes do primeiro passo. O sorteio depende só da semente, então dá para refazê-lo."""
        k, so = f"{self.emb['id']}.tabela", {}
        for q, forma in _formas(self.pecas, self.vocab, self.contexto).items():
            so[q] = forma
            if q == k:
                break
        return self._sortear(so, semente)[k]

    def _montar(self, p: dict[str, Any]) -> None:
        i, t, a = p["id"], p["tipo"], p["params"]
        if t == "atencao":
            self.corpo[i] = Atencao(i, self.w, self.g, int(a["cabecas"]), self.rotativa)
        elif t == "densa":
            self.corpo[i] = Densa(i, self.w, self.g, a["ativacao"])
        elif t == "vizinhanca":
            self.corpo[i] = Vizinhanca(i, self.w, self.g, int(a["janela"]))
        elif t == "norma":
            self.corpo[i] = Norma(i, self.w, self.g)
        if t in COM_CORPO and a["norma"] != "sem":
            self.normas[i] = Norma(f"{i}.n", self.w, self.g)

    def replica(self) -> ModeloTexto:
        """Outro trabalhador com os mesmos pesos na memória e contas próprias."""
        r = ModeloTexto(self.pecas, self.vocab, self.contexto, pesos=self.w)
        r.w = self.w
        for c in (*r.corpo.values(), *r.normas.values()):
            c.w = self.w
        return r

    @property
    def parametros(self) -> int:
        return sum(contar(self.pecas, self.vocab, self.contexto).values())

    # ------------------------------------------------------------ ida
    def ida(self, ids: np.ndarray, fora: frozenset[str] = frozenset(), ver: dict[str, dict[str, Any]] | None = None) -> np.ndarray:
        """``ids`` (lote, tempo) → notas de cada token do vocabulário. ``fora``: peças desligadas na inspeção."""
        self.ids, self.fora = ids, fora
        s: dict[str, np.ndarray] = {}
        for p in self.pecas:
            i, t = p["id"], p["tipo"]
            v = ver.setdefault(i, {}) if ver is not None else None
            if t == "tokenizador":
                continue
            if t == "embedding":
                x = self.w[f"{i}.tabela"][ids]
                if p["params"]["posicao"] == "aprendida":
                    x = x + self.w[f"{i}.posicao"][: ids.shape[1]]
            elif t == "somar":
                x = sum(s[q] for q in p["de"])
            else:
                x = s[p["de"][0]]
                if t == "proxima":
                    if v is not None:
                        v["sai"] = x
                    return self.projetar(x)
                if i not in fora:
                    x = self._ramo(p, x, v)
            s[i] = x
            if v is not None:
                v["sai"] = x
        raise ErroArqueia("Falta a peça Próximo token.")

    def _ramo(self, p: dict[str, Any], x: np.ndarray, ver: dict[str, Any] | None) -> np.ndarray:
        i, a = p["id"], p["params"]
        if p["tipo"] == "norma":
            return self.corpo[i].ida(x, ver)
        n = self.normas.get(i)
        y = n.ida(x, ver) if n and a["norma"] == "antes" else x
        if ver is not None:
            ver["entra"] = y
        y = self.corpo[i].ida(y, ver)
        if ver is not None:
            ver["ramo"] = y
        if a["atalho"]:
            y = x + y
        return n.ida(y, ver) if n and a["norma"] == "depois" else y

    def tabela_saida(self) -> np.ndarray:
        """(d, vocabulário): quanto cada número final aponta para cada token."""
        return self.w[f"{self.emb['id']}.tabela"].T if self.fim["params"]["divide"] else self.w[f"{self.fim['id']}.saida"]

    def projetar(self, x: np.ndarray) -> np.ndarray:
        self.ultimo = x
        return x @ self.tabela_saida() + self.w[f"{self.fim['id']}.vies"]

    # ------------------------------------------------------------ volta
    def aprender(self, ids: np.ndarray, alvos: np.ndarray, suaviza: float = 0.0, desde: int = 0) -> float:
        """Ida e volta de um lote. ``alvos`` com -1 não contam. Deixa os gradientes em ``self.g``.

        ``suaviza``: parte da chance pedida que é dividida entre os tokens a partir de ``desde``. O erro devolvido é sempre o comum, comparável com o da prova.
        """
        self.g.clear()
        z = self.ida(ids)
        vale = alvos >= 0
        n = max(1, int(vale.sum()))
        pr = np.exp(z - z.max(-1, keepdims=True))
        pr /= pr.sum(-1, keepdims=True)
        b, t = np.nonzero(vale)
        certo = pr[b, t, alvos[b, t]]
        erro = float(-np.log(np.maximum(certo, 1e-12)).mean())
        pr[b, t, alvos[b, t]] -= F(1 - suaviza)
        if suaviza:
            pr[..., desde:] -= F(suaviza / (self.vocab - desde))
        pr *= vale[..., None] / F(n)
        self._voltar(pr.astype(F, copy=False))
        return erro

    def _soma(self, k: str, v: np.ndarray) -> None:
        if k in self.g:
            self.g[k] += v
        else:
            self.g[k] = v.astype(F, copy=True)

    def _voltar(self, dz: np.ndarray) -> None:
        d: dict[str, np.ndarray] = {}

        def manda(q: str, v: np.ndarray) -> None:
            d[q] = d[q] + v if q in d else v

        plano = dz.reshape(-1, dz.shape[-1])
        gs = self.ultimo.reshape(-1, self.d).T @ plano
        if self.fim["params"]["divide"]:
            self._soma(f"{self.emb['id']}.tabela", gs.T)
        else:
            self._soma(f"{self.fim['id']}.saida", gs)
        if com_vies(self.fim):
            self._soma(f"{self.fim['id']}.vies", plano.sum(0))
        manda(self.fim["de"][0], dz @ self.tabela_saida().T)
        for p in reversed(self.pecas):
            i, t = p["id"], p["tipo"]
            if t in ("tokenizador", "proxima") or i not in d:
                continue
            dy = d.pop(i)
            if t == "embedding":
                g = np.zeros_like(self.w[f"{i}.tabela"])
                np.add.at(g, self.ids.ravel(), dy.reshape(-1, self.d))
                self._soma(f"{i}.tabela", g)
                if p["params"]["posicao"] == "aprendida":
                    gp = np.zeros_like(self.w[f"{i}.posicao"])
                    gp[: dy.shape[1]] = dy.sum(0)
                    self._soma(f"{i}.posicao", gp)
            elif t == "somar":
                for q in p["de"]:
                    manda(q, dy)
            else:
                manda(p["de"][0], self._volta_ramo(p, dy))

    def _volta_ramo(self, p: dict[str, Any], dy: np.ndarray) -> np.ndarray:
        i, a = p["id"], p["params"]
        if p["tipo"] == "norma":
            return self.corpo[i].volta(dy)
        n = self.normas.get(i)
        if n and a["norma"] == "depois":
            dy = n.volta(dy)
        dx = self.corpo[i].volta(dy)
        if n and a["norma"] == "antes":
            dx = n.volta(dx)
        return dx + dy if a["atalho"] else dx

    # ------------------------------------------------------------ escrita
    def escrever(self, ids: list[int], quantos: int, a: Amostragem = PADRAO, semente: int | None = None, parar: int | None = None, proibidos: tuple[int, ...] = (0,)) -> list[int]:
        """Continua a sequência, um token por vez."""
        r = np.random.default_rng(semente)
        out = list(ids)
        for _ in range(quantos):
            z = self.ida(np.array([out[-self.contexto :]], np.int64))[0, -1].astype(np.float64)
            z[list(proibidos)] = -np.inf
            n = sortear(z, a, r)
            if n == parar:
                break
            out.append(n)
        return out[len(ids) :]
