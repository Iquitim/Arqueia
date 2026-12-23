"""Usa um modelo de texto exportado da Arqueia. Depende só do NumPy, ou também do onnxruntime se a pasta tiver um modelo.onnx.

    python escrever.py "Era uma vez"
    python escrever.py "Era uma vez" "instrução"
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np


def cortar(texto, d):
    if d["modo"] == "letra":
        return list(texto)
    if d["modo"] == "palavra":
        return re.findall(r"\n|\w+|[^\w\s]", texto)
    ordem = {tuple(j): i for i, j in enumerate(d["juncoes"])}
    out = []
    for w in re.findall(r"\n| ?\w+| ?[^\w\s]+| +", texto):
        ps = list(w)
        while len(ps) > 1:
            o, i = min((ordem.get((ps[i], ps[i + 1]), len(ordem)), i) for i in range(len(ps) - 1))
            if o == len(ordem):
                break
            ps[i : i + 2] = [ps[i] + ps[i + 1]]
        out += ps
    return out


def juntar(ps, d):
    if d["modo"] != "palavra":
        return "".join(ps)
    s = ""
    for p in ps:
        s += p if not s or s[-1] in "([{“«\n" or p in ".,;:!?)]}”»%\n" else f" {p}"
    return s


def norma(w, i, x):
    return x / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-6) * w[f"{i}.ganho"]


def gelu(x):
    return 0.5 * x * (1 + np.tanh(np.sqrt(2 / np.pi) * (x + 0.044715 * x**3)))


def girar(x):
    t, dh = x.shape[-2:]
    a = np.outer(np.arange(t), 1 / 10000 ** (np.arange(0, dh, 2) / dh))
    y = np.empty_like(x)
    y[..., 0::2] = x[..., 0::2] * np.cos(a) - x[..., 1::2] * np.sin(a)
    y[..., 1::2] = x[..., 1::2] * np.cos(a) + x[..., 0::2] * np.sin(a)
    return y


def atencao(w, i, x, h, rotativa):
    t, d = x.shape
    q, k, v = ((x @ w[f"{i}.{n}"]).reshape(t, h, d // h).transpose(1, 0, 2) for n in "qkv")
    if rotativa:
        q, k = girar(q), girar(k)
    s = q @ k.transpose(0, 2, 1) / np.sqrt(d // h)
    s[:, np.triu(np.ones((t, t), bool), 1)] = -np.inf
    a = np.exp(s - s.max(-1, keepdims=True))
    a /= a.sum(-1, keepdims=True)
    return (a @ v).transpose(1, 0, 2).reshape(t, d) @ w[f"{i}.o"]


def densa(w, i, x, curva):
    z = x @ w[f"{i}.a"] + w[f"{i}.ab"]
    if curva == "swiglu":
        z = z / (1 + np.exp(-np.clip(z, -30, 30))) * (x @ w[f"{i}.p"])
    else:
        z = gelu(z) if curva == "gelu" else np.maximum(z, 0)
    return z @ w[f"{i}.b"] + w[f"{i}.bb"]


def vizinhanca(w, i, x, janela):
    z = np.tile(w[f"{i}.b"], (len(x), 1)).astype(x.dtype)
    for n in range(min(janela, len(x))):
        z[n:] += x[: len(x) - n] @ w[f"{i}.m{n}"]
    return gelu(z)


def notas(m, w, ids):
    """As notas de cada token do vocabulário para vir depois de cada posição."""
    s, rot, emb = {}, False, None
    for p in m["pecas"]:
        i, t, a = p["id"], p["tipo"], p["params"]
        if t == "tokenizador":
            continue
        if t == "embedding":
            emb, rot = i, a["posicao"] == "rotativa"
            x = w[f"{i}.tabela"][ids]
            if a["posicao"] == "aprendida":
                x = x + w[f"{i}.posicao"][: len(ids)]
        elif t == "somar":
            x = sum(s[q] for q in p["de"])
        elif t == "norma":
            x = norma(w, i, s[p["de"][0]])
        elif t == "proxima":
            x = s[p["de"][0]]
            return x @ (w[f"{emb}.tabela"].T if a["divide"] else w[f"{i}.saida"]) + w[f"{i}.vies"]
        else:
            antes = s[p["de"][0]]
            x = norma(w, f"{i}.n", antes) if a["norma"] == "antes" else antes
            if t == "atencao":
                x = atencao(w, i, x, int(a["cabecas"]), rot)
            elif t == "densa":
                x = densa(w, i, x, a["ativacao"])
            else:
                x = vizinhanca(w, i, x, int(a["janela"]))
            if a["atalho"]:
                x = x + antes
            if a["norma"] == "depois":
                x = norma(w, f"{i}.n", x)
        s[i] = x
    raise ValueError("Modelo sem saída.")


def carregar(pasta):
    f = json.loads((Path(pasta) / "modelo.json").read_text(encoding="utf-8"))
    m = {**f["modelo"], "prompt": f.get("prompt", "")}
    with np.load(Path(pasta) / "pesos.npz", allow_pickle=False) as z:
        return m, {k[2:]: z[k] for k in z.files if k.startswith("w/")}


def comite(pasta):
    """Quem decide são várias redes de mesmo desenho, pela média das chances. Os pesos delas são w/, w2/, w3/ e assim por diante."""
    redes = {}
    for k, v in np.load(pasta / "pesos.npz", allow_pickle=False).items():
        qual, nome = k.split("/", 1)
        redes.setdefault(qual, {})[nome] = v
    return list(redes.values())


def continuar(m, w, ids, quantos=60, temperatura=0.7, parar=None, proibidos=(0,), semente=None, top_k=0, top_p=1.0, conta=None):
    """Temperatura 0 escolhe sempre o mais provável. top_k 0 e top_p 1 não cortam nada."""
    r, ids, n0 = np.random.default_rng(semente), list(ids), len(ids)
    for _ in range(quantos):
        z = (conta or notas)(m, w, np.array(ids[-m["contexto"] :]))[-1].astype(float)
        z[list(proibidos)] = -np.inf
        if temperatura <= 0.01:
            n = int(z.argmax())
        else:
            p = np.exp((z - z.max()) / temperatura)
            p /= p.sum()
            ordem = np.argsort(-p, kind="stable")
            if top_k > 0:
                p[ordem[top_k:]] = 0
                p /= p.sum()
            if top_p < 1:
                p[ordem[np.cumsum(p[ordem]) - p[ordem] >= top_p]] = 0
            n = int(r.choice(len(p), p=p / p.sum()))
        if n == parar:
            break
        ids.append(n)
    return ids[n0:]


class Modelo:
    """O modelo de uma pasta exportada. Lê os pesos com o NumPy ou, se houver ``modelo.onnx``, usa o onnxruntime.

    from escrever import Modelo
    m = Modelo("pasta")
    m.escrever("Era uma vez")      um SLM de textos
    m.decidir("qual vai atrasar")  um SLM que decide: [(opção, chance), ...]
    m.gerar(0)                     um SLM de imagens, sons ou vídeos: os números dos tokens
    """

    def __init__(self, pasta=None):
        pasta = Path(pasta or Path(__file__).parent)
        self.sessao, self.redes = None, [None]
        if (pasta / "modelo.onnx").is_file():
            import onnxruntime

            f = json.loads((pasta / "modelo.json").read_text(encoding="utf-8"))
            self.m = {**f["modelo"], "prompt": f.get("prompt", "")}
            self.sessao = onnxruntime.InferenceSession(str(pasta / "modelo.onnx"), providers=["CPUExecutionProvider"])
        else:
            self.m, _ = carregar(pasta)
            self.redes = [{k: v.astype(np.float32) for k, v in w.items()} for w in comite(pasta)]
        self.numero = {p: i for i, p in enumerate((self.m["dicionario"] or {"lista": []})["lista"])}

    def _conta(self, m, w, ids):
        return notas(m, w, ids) if self.sessao is None else self.sessao.run(None, {"tokens": np.asarray(ids, np.int64)})[0]

    def escrever(self, texto, instrucao=None, quantos=60, temperatura=0.7, semente=None):
        """O que vem depois de ``texto``. O prompt de sistema entra antes do texto, do mesmo jeito que entrou no treino."""
        d, antes = self.m["dicionario"], " ".join((self.m["prompt"] if instrucao is None else instrucao).split()).rstrip(". ")
        ids = [self.numero.get(p, 0) for p in cortar((f"Instrução: {antes}. " if antes else "") + texto, d)]
        dele = ids[len(ids) - len(cortar(texto, d)) :]
        saiu = continuar(self.m, self.redes[0], ids, quantos, temperatura, self.numero.get("\n"), semente=semente, conta=self._conta)
        inteiro, comeco = (juntar([d["lista"][i] for i in q], d) for q in (dele + saiu, dele))
        return inteiro[len(comeco) :]

    def decidir(self, pedido):
        """Cada opção é um token especial. O softmax sobre eles, na média das redes, é a chance de cada uma."""
        q = self.m["decisoes"]
        limpo = "".join(c for c in unicodedata.normalize("NFD", pedido.lower()) if not unicodedata.combining(c))
        conhece = {p: i for p, i in self.numero.items() if i < q["sep"]}
        ids = [conhece.get(p, 0) for p in cortar(re.sub("[?!]", " ", limpo).strip(), self.m["dicionario"])][: self.m["contexto"] - 1] + [q["sep"]]
        if self.sessao is not None:
            chances = self._conta(self.m, None, ids)
        else:
            z = [notas(self.m, w, np.array(ids))[-1][q["sep"] + 1 :].astype(float) for w in self.redes]
            chances = np.mean([np.exp(x - x.max()) / np.exp(x - x.max()).sum() for x in z], 0)
        return sorted(((r, float(c)) for r, c in zip(q["rotulos"], chances, strict=True)), key=lambda x: -x[1])

    def gerar(self, tipo=0, temperatura=0.7, semente=None):
        """Os números dos tokens, na ordem do livro que está em modelo.json."""
        k = len(self.m["midia"]["livro"])
        return continuar(self.m, self.redes[0], [k + tipo], self.m["midia"]["tamanho"], temperatura, proibidos=range(k, self.m["vocab"]), semente=semente, conta=self._conta)


if __name__ == "__main__":
    modelo = Modelo()
    if modelo.m["midia"]:
        print(modelo.gerar(int(sys.argv[1]) if len(sys.argv) > 1 else 0))
    elif modelo.m.get("decisoes"):
        for opcao, chance in modelo.decidir(" ".join(sys.argv[1:])):
            print(f"{100 * chance:5.1f}%  {opcao}")
    else:
        inicio = sys.argv[1] if len(sys.argv) > 1 else modelo.m["dicionario"]["lista"][2]
        print(inicio + modelo.escrever(inicio, sys.argv[2] if len(sys.argv) > 2 else None))
