"""Traz as bases do catálogo, direto da origem e só quando a pessoa pede. O que chega é lido como dado, e nunca executado."""

from __future__ import annotations

import csv
import gzip
import io
import json
import tarfile
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Any

import httpx
import numpy as np

from arqueia.abertos.baixar import cliente
from arqueia.abertos.bases import BASES, CONFERIDO, GRUPOS, LICENCAS, POR_ID, Base
from arqueia.dominio.entradas import COLUNAS_DECISAO, COLUNAS_INSTRUCAO, MAX_CELULA, MAX_CELULA_TEXTO
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md

LINHAS_HF = "https://datasets-server.huggingface.co"
UCI = "https://archive.ics.uci.edu/static/public"
BCB = "https://api.bcb.gov.br/dados/serie/bcdata.sgs"
FASHION = "https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/b2617bb6d3ffa2e429640350f613e3291e10b141/data/fashion"
FALA = "https://github.com/Jakobovski/free-spoken-digit-dataset/archive/refs/tags/v1.0.10.tar.gz"
VEM_DE = {"hf": "datasets-server.huggingface.co", "uci": "archive.ics.uci.edu", "bcb": "api.bcb.gov.br", "fashion": "raw.githubusercontent.com", "fala": "github.com"}
MAX_BYTES, MAX_ABERTO = 60 << 20, 200 << 20
POR_PAGINA, JUNTAS, MAX_AMOSTRA = 100, 4, 20_000
LETRAS_TEXTO = 900  # o começo de um artigo já ensina o estilo
ROUPAS = ("camiseta", "calça", "suéter", "vestido", "casaco", "sandália", "camisa", "tênis", "bolsa", "bota")
NUMEROS = ("zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove")
PREVIA, COMECO = 12, 48 << 10


@dataclass
class Trazido:
    base: Base
    dado: Tabela | str | tuple[dict[str, Any], np.ndarray]
    usou: int
    total: int


def ver(b: Base) -> dict[str, Any]:
    q = asdict(b)
    q.pop("extra")
    return {**q, "colunas": [{"origem": a, "nome": n, "diz": d} for a, n, d in b.colunas], "licenca": {"id": b.licenca, **asdict(LICENCAS[b.licenca])}, "vem_de": VEM_DE[b.casa], "maximo": MAX_AMOSTRA}


def catalogo() -> dict[str, Any]:
    return {"grupos": GRUPOS, "bases": [ver(b) for b in BASES], "conferido": CONFERIDO}


def fonte(b: Base, usou: int, total: int) -> dict[str, Any]:
    """O que acompanha o dado no projeto e no arquivo salvo."""
    l = LICENCAS[b.licenca]
    return {"id": b.id, "nome": b.nome, "licenca": l.nome, "texto": l.texto, "citar": b.citar, "pagina": b.pagina, "usou": usou, "total": total, "mudou": "A Arqueia pegou uma amostra, traduziu os nomes das colunas ou reduziu o tamanho dos exemplos."}


class Dados:
    def __init__(self, abrir: Callable[[], httpx.Client] = cliente, hoje: Callable[[], date] = date.today) -> None:
        self._abrir, self._hoje = abrir, hoje
        self._guarda: OrderedDict[str, bytes] = OrderedDict()  # os últimos arquivos inteiros, para a prévia não baixar duas vezes
        self._trava = threading.Lock()

    # ------------------------------------------------------------ rede
    def _pegar(self, c: httpx.Client, url: str, guardar: bool = True, **params: Any) -> bytes:
        chave = str(httpx.URL(url, params=params)) if params else url
        with self._trava:
            if chave in self._guarda:
                self._guarda.move_to_end(chave)
                return self._guarda[chave]
        b = self._insistir(c, chave)
        if guardar:
            with self._trava:
                self._guarda[chave] = b
                while len(self._guarda) > 4:
                    self._guarda.popitem(last=False)
        return b

    def _insistir(self, c: httpx.Client, url: str, ate: int = 0) -> bytes:
        """``ate``: basta o começo do arquivo, e o resto nem é baixado."""
        for tentativa in range(4):
            try:
                with c.stream("GET", url) as r:
                    if r.status_code == 200:
                        out = bytearray()
                        for p in r.iter_bytes():
                            out += p
                            if ate and len(out) >= ate:
                                break
                            if len(out) > MAX_BYTES:
                                raise ErroArqueia("A origem mandou bem mais do que o esperado. Parei por segurança.")
                        return bytes(out)
                    if r.status_code not in (429, 500, 502, 503, 504):
                        raise ErroArqueia(f"A origem não entrega mais esta base (resposta {r.status_code}). Tente outra.")
            except httpx.HTTPError as e:
                if tentativa == 3:
                    raise ErroArqueia("Não consegui falar com a origem desta base. Confira a internet e tente de novo.", repr(e)) from e
            time.sleep(1.5 * 2**tentativa)
        raise ErroArqueia("A origem está ocupada agora. Espere um minuto e tente de novo.")

    # ------------------------------------------------------------ por casa
    def _hf(self, c: httpx.Client, b: Base, n: int) -> tuple[list[dict[str, str]], int]:
        """Páginas espalhadas pela base inteira, para a amostra não ser só o começo."""
        dataset, config, split, onde = b.onde.split("|")
        q = {"dataset": dataset, "config": config, "split": split, **({"where": onde} if onde else {})}
        rota = f"{LINHAS_HF}/{'filter' if onde else 'rows'}"

        def pagina(ini: int, k: int) -> dict[str, Any]:
            return json.loads(self._pegar(c, rota, False, **q, offset=ini, length=k))

        primeira = pagina(0, min(n, POR_PAGINA))
        total = int(primeira["num_rows_total"])
        n = min(n, total)
        paginas = -(-n // POR_PAGINA)
        inicios = [int(i * max(0, total - POR_PAGINA) / max(1, paginas - 1)) for i in range(1, paginas)]
        with ThreadPoolExecutor(JUNTAS) as e:
            resto = list(e.map(lambda i: pagina(i, POR_PAGINA), inicios))
        linhas = {r["row_idx"]: r["row"] for p in (primeira, *resto) for r in p["rows"]}
        return list(linhas.values())[:n], total

    def _csv(self, c: httpx.Client, b: Base, so_comeco: bool = False) -> list[dict[str, str]]:
        url = f"{UCI}/{b.onde}/data.csv"
        if so_comeco and url not in self._guarda:
            bruto = self._insistir(c, url, COMECO)
            if len(bruto) >= COMECO:
                bruto = bruto[: bruto.rfind(b"\n")]  # a última linha pode ter vindo pela metade
        else:
            bruto = self._pegar(c, url)
        return list(csv.DictReader(io.StringIO(bruto.decode("utf-8", "replace"))))

    def _bcb(self, c: httpx.Client, b: Base) -> list[dict[str, str]]:
        hoje = self._hoje()
        por_dia = b.un == "dias"  # em séries diárias, a origem aceita até dez anos
        ini = hoje - timedelta(days=9 * 365) if por_dia else date(1996, 1, 1)
        fim = hoje if por_dia else hoje.replace(day=1) - timedelta(days=1)  # o mês de agora ainda não fechou
        ls = json.loads(self._pegar(c, f"{BCB}.{b.onde}/dados", formato="json", dataInicial=f"{ini:%d/%m/%Y}", dataFinal=f"{fim:%d/%m/%Y}"))
        if not isinstance(ls, list) or not ls:
            raise ErroArqueia("O Banco Central não devolveu esta série agora. Tente mais tarde.")
        return ls

    # ------------------------------------------------------------ montar
    def trazer(self, qual: str, n: int = 0) -> Trazido:
        b = POR_ID.get(qual)
        if b is None:
            raise ErroArqueia("Esta base não está no catálogo.")
        n = max(PREVIA, min(MAX_AMOSTRA, n or b.amostra or MAX_AMOSTRA))
        try:
            with self._abrir() as c:
                t = {"textos": self._textos, "decisoes": self._decisoes, "tabela": self._tabela, "serie": self._serie, "midia": self._midia}[b.bloco](c, b, n)
            if not t.usou:
                raise ErroArqueia("A origem respondeu, mas sem nenhum exemplo que dê para usar. Tente mais tarde ou escolha outra base.")
            return t
        except (KeyError, ValueError, IndexError, OSError, tarfile.TarError) as e:
            raise ErroArqueia("A base chegou em um formato que a Arqueia não esperava. A origem pode ter mudado.", repr(e)) from e

    def _textos(self, c: httpx.Client, b: Base, n: int) -> Trazido:
        ls, total = self._hf(c, b, n)
        if b.grupo == "textos":
            ts = [t for l in ls if (t := _comeco(str(l["text"]), junta=b.id == "tinystories"))]
            return Trazido(b, "\n".join(ts) + "\n", len(ts), total)
        nomes = {a: d for a, d, _ in b.colunas}
        out = []
        for l in ls:
            q = {**dict.fromkeys(COLUNAS_INSTRUCAO, ""), **{d: " ".join(str(l[a] or "").split()) for a, d in nomes.items()}}
            if q["resposta"] and max(map(len, q.values())) <= MAX_CELULA_TEXTO:
                out.append(q)
        return Trazido(b, Tabela.de_dicts(out, MAX_CELULA_TEXTO), len(out), total)

    def _decisoes(self, c: httpx.Client, b: Base, n: int) -> Trazido:
        ls, total = self._hf(c, b, n)
        out = [dict(zip(COLUNAS_DECISAO, (t, b.extra.get(str(l["label"]), str(l["label"])), b.nome), strict=True)) for l in ls if (t := " ".join(str(l["text"]).split())) and len(t) <= MAX_CELULA]
        return Trazido(b, Tabela.de_dicts(out, MAX_CELULA), len(out), total)

    def _tabela(self, c: httpx.Client, b: Base, n: int) -> Trazido:
        ls = self._csv(c, b, n == PREVIA)
        quais = range(min(n, len(ls))) if n == PREVIA else _amostra(len(ls), n)
        # A coluna que se prevê vai para o fim, onde a Arqueia a procura.
        cs = sorted(b.colunas, key=lambda q: q[1] == b.alvo)
        t = Tabela.de_linhas([[d for _, d, _ in cs], *[[_numero(ls[i][a]) for a, _, _ in cs] for i in quais]])
        return Trazido(b, t, t.n, b.total if n == PREVIA else len(ls))

    def _serie(self, c: httpx.Client, b: Base, n: int) -> Trazido:
        ls = self._bcb(c, b)
        t = Tabela.de_linhas([[d for _, d, _ in b.colunas], *[[str(l[a]) if a == "data" else _numero(str(l[a])) for a, _, _ in b.colunas] for l in ls]])
        return Trazido(b, t, t.n, t.n)

    def _midia(self, c: httpx.Client, b: Base, n: int) -> Trazido:
        arqs, total, lado = {"uci": self._digitos, "fashion": self._roupas, "fala": self._fala}[b.casa](c, b, max(24, min(n, 5000)))
        return Trazido(b, md.importar(arqs, lado), len(arqs), total)

    def _digitos(self, c: httpx.Client, b: Base, n: int) -> tuple[list[tuple[str, bytes]], int, int]:
        ls = self._csv(c, b)
        out = []
        for i in _amostra(len(ls), n):
            v = np.array([int(ls[i][f"Attribute{k}"]) for k in range(1, 65)]).reshape(8, 8)
            out.append((f"{NUMEROS[int(ls[i]['class'])]}/{i}.png", _png((255 - v * 255 // 16).astype(np.uint8))))
        return out, len(ls), 8

    def _roupas(self, c: httpx.Client, b: Base, n: int) -> tuple[list[tuple[str, bytes]], int, int]:
        x, y = (_abrir_gz(self._pegar(c, f"{FASHION}/t10k-{q}-ubyte.gz")) for q in ("images-idx3", "labels-idx1"))
        im, ro = np.frombuffer(x[16:], np.uint8).reshape(-1, 28, 28), np.frombuffer(y[8:], np.uint8)
        return [(f"{ROUPAS[ro[i]]}/{i}.png", _png(255 - im[i])) for i in _amostra(len(ro), n)], len(ro), md.LADO

    def _fala(self, c: httpx.Client, b: Base, n: int) -> tuple[list[tuple[str, bytes]], int, int]:
        out = []
        with tarfile.open(fileobj=io.BytesIO(_abrir_gz(self._pegar(c, FALA)))) as t:
            ms = sorted((m for m in t if m.isfile() and "/recordings/" in m.name and m.name.endswith(".wav") and m.size < 1 << 20), key=lambda m: m.name)
            for i in _amostra(len(ms), n):
                nome = ms[i].name.rsplit("/", 1)[-1]
                if f := t.extractfile(ms[i]):
                    out.append((f"{NUMEROS[int(nome[0])]}/{nome}", f.read()))
        return out, len(ms), md.LADO

    # ------------------------------------------------------------ prévia
    def previa(self, qual: str) -> dict[str, Any]:
        """Poucos exemplos de verdade, já do jeito que entram no bloco."""
        t = self.trazer(qual, PREVIA)
        fora: dict[str, Any] = {"total": t.total}
        if isinstance(t.dado, str):
            return {**fora, "tipo": "texto", "linhas": t.dado.strip().split("\n")[:6]}
        if isinstance(t.dado, Tabela):
            d = t.dado
            fim = d.n - 8 if t.base.bloco == "serie" else 0  # em série, o que interessa é o mais novo
            return {**fora, "tipo": "tabela", "nomes": d.nomes, "tipos": d.tipos, "linhas": [list(l.values()) for l in d.linhas(max(0, fim), max(0, fim) + 8)]}
        desc, seq = t.dado
        k = len(desc["livro"])
        return {**fora, "tipo": "midia", "exemplos": [{"rotulo": desc["rotulos"][int(seq[i, 0]) - k], **md.mostrar(desc, seq[i, 1:].tolist())} for i in range(min(PREVIA, len(seq)))]}


def _amostra(total: int, n: int) -> list[int]:
    """Sempre as mesmas linhas para o mesmo pedido, na ordem da origem."""
    return list(range(total)) if n >= total else sorted(np.random.default_rng(1).choice(total, n, replace=False).tolist())


def _numero(v: str) -> str:
    return "" if v == "NaN" else v


def _comeco(t: str, junta: bool) -> str:
    """Um exemplo por linha. De textos longos fica o começo, cortado no fim de uma frase."""
    if not junta:
        t = "\n".join(l for l in t.split("\n") if len(l.split()) > 5)
    t = " ".join(t.split())
    if len(t) <= LETRAS_TEXTO:
        return t
    fim = t.rfind(". ", 0, LETRAS_TEXTO)
    return t[: fim + 1] if fim > LETRAS_TEXTO // 3 else t[:LETRAS_TEXTO].rsplit(" ", 1)[0]


def _abrir_gz(b: bytes) -> bytes:
    with gzip.open(io.BytesIO(b)) as f:
        out = f.read(MAX_ABERTO + 1)
    if len(out) > MAX_ABERTO:
        raise ErroArqueia("O arquivo da origem é grande demais depois de aberto.")
    return out


def _png(v: np.ndarray) -> bytes:
    from PIL import Image

    s = io.BytesIO()
    Image.fromarray(v).save(s, "PNG")
    return s.getvalue()
