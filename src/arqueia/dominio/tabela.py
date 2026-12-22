"""Tabela em memória: colunas de números, tipos ou datas. Lê CSV e Excel como eles aparecem no Brasil."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.dominio.entradas import MAX_CELULA
from arqueia.erros import ErroArqueia

MAX_LINHAS, MAX_COLUNAS = 1_000_000, 300
MAX_BYTES = 300 * 1024 * 1024
_BR = re.compile(r"^-?\d{1,3}(\.\d{3})*,\d+$|^-?\d+,\d+$")
_BR_INT = re.compile(r"^-?\d{1,3}(\.\d{3}){2,}$")
_EN = re.compile(r"^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")
_EN_MIL = re.compile(r"^-?\d{1,3}(,\d{3})+\.\d+$")
_VAZIOS = {"", "na", "n/a", "nan", "null", "none", "-", "#n/d"}


@dataclass
class Tabela:
    nomes: list[str]
    tipos: dict[str, str]  # numero, tipo ou data
    col: dict[str, np.ndarray]
    avisos: list[str] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.col[self.nomes[0]]) if self.nomes else 0

    def linha(self, i: int) -> dict[str, Any]:
        return {c: valor(self.col[c][i]) for c in self.nomes}

    def linhas(self, ini: int = 0, fim: int | None = None) -> list[dict[str, Any]]:
        return [self.linha(i) for i in range(ini, min(self.n, self.n if fim is None else fim))]

    def pegar(self, quais: np.ndarray) -> Tabela:
        return Tabela(self.nomes, self.tipos, {c: v[quais] for c, v in self.col.items()}, self.avisos)

    def com(self, nome: str, valores: Any) -> Tabela:
        """Uma tabela nova com mais uma coluna no fim. Troca a que já tiver esse nome."""
        a = np.asarray(valores)
        numero = a.dtype.kind in "fiub"
        nomes = [c for c in self.nomes if c != nome] + [nome]
        return Tabela(nomes, {**self.tipos, nome: "numero" if numero else "tipo"}, {**self.col, nome: a.astype(np.float64) if numero else a.astype(str)}, self.avisos)

    def numeros(self, c: str, para: str) -> np.ndarray:
        if c not in self.tipos:
            raise ErroArqueia(f"A tabela não tem a coluna {c}. Escolha outra em {para}.")
        if self.tipos[c] != "numero":
            raise ErroArqueia(f"A coluna {c} não é de números. Escolha outra em {para}.")
        return np.nan_to_num(self.col[c], nan=0.0)

    def resumo(self) -> dict[str, Any]:
        cs = []
        for c in self.nomes:
            v = self.col[c]
            if self.tipos[c] == "numero":
                ok = v[~np.isnan(v)]
                cs.append({"nome": c, "tipo": "numero", "vazios": int(len(v) - len(ok)), "diferentes": int(len(np.unique(ok))), "min": valor(ok.min()) if len(ok) else None, "max": valor(ok.max()) if len(ok) else None, "media": round(float(ok.mean()), 4) if len(ok) else None, "barras": np.histogram(ok, 16)[0].tolist() if len(ok) else []})
            else:
                us, ns = np.unique(v[v != ""], return_counts=True)
                o = np.argsort(-ns)[:12]
                cs.append({"nome": c, "tipo": self.tipos[c], "vazios": int((v == "").sum()), "diferentes": len(us), "valores": [[str(us[i]), int(ns[i])] for i in o]})
        return {"linhas": self.n, "colunas": cs, "avisos": self.avisos}

    # ------------------------------------------------------------ disco
    def gravar(self, destino: Path) -> None:
        np.savez_compressed(destino, nomes=np.array(self.nomes), tipos=np.array([self.tipos[c] for c in self.nomes]), avisos=np.array(self.avisos, dtype=str), **{f"c{i}": self.col[c] for i, c in enumerate(self.nomes)})

    @classmethod
    def ler(cls, origem: Path) -> Tabela:
        with np.load(origem, allow_pickle=False) as z:
            nomes = [str(c) for c in z["nomes"]]
            return cls(nomes, dict(zip(nomes, map(str, z["tipos"]), strict=True)), {c: z[f"c{i}"] for i, c in enumerate(nomes)}, [str(a) for a in z["avisos"]])

    def para_csv(self) -> str:
        s = io.StringIO()
        w = csv.writer(s, delimiter=";", lineterminator="\n")
        w.writerow(self.nomes)
        for i in range(self.n):
            w.writerow([_celula(v) for v in self.linha(i).values()])
        return s.getvalue()

    # ------------------------------------------------------------ montar
    @classmethod
    def de_linhas(cls, linhas: list[list[str]], avisos: list[str] | None = None, so_texto: int = 0) -> Tabela:
        """``so_texto``: guarda tudo como foi escrito, com até este número de letras por célula."""
        avisos = avisos or []
        linhas = [l for l in linhas if any(c.strip() for c in l)]
        if len(linhas) < 2:
            raise ErroArqueia("A tabela precisa de uma linha de títulos e de ao menos uma linha de dados.")
        largura = len(linhas[0])
        if largura > MAX_COLUNAS:
            raise ErroArqueia(f"A tabela tem {largura} colunas. O limite é {MAX_COLUNAS}.")
        nomes = _nomes(linhas[0])
        corpo = linhas[1:]
        tortas = sum(len(l) != largura for l in corpo)
        if tortas:
            avisos.append(f"{tortas} linhas tinham quantidade diferente de colunas e foram ajustadas.")
            corpo = [(l + [""] * largura)[:largura] for l in corpo]
        tipos, col = {}, {}
        for c, vs in zip(nomes, zip(*corpo, strict=True), strict=True):
            tipos[c], col[c] = ("tipo", np.array([v.strip()[:so_texto] for v in vs])) if so_texto else _tipar([v.strip() for v in vs])
        return cls(nomes, tipos, col, avisos)

    @classmethod
    def de_dicts(cls, ls: list[dict[str, Any]], so_texto: int = 0) -> Tabela:
        nomes = list(ls[0])
        return cls.de_linhas([nomes, *[[_celula(l[c], ".") for c in nomes] for l in ls]], so_texto=so_texto)


def valor(v: Any) -> Any:
    """Número limpo para a tela: sem ``nan`` e sem casas à toa."""
    if isinstance(v, (float, np.floating)):
        if np.isnan(v):
            return None
        return int(v) if float(v).is_integer() and abs(v) < 1e15 else round(float(v), 6)
    return str(v)


def _celula(v: Any, virgula: str = ",") -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return repr(v).replace(".", virgula)
    return str(v)


def _nomes(titulos: list[str]) -> list[str]:
    out: list[str] = []
    for i, t in enumerate(titulos):
        base = re.sub(r"\s+", " ", t.replace("\ufeff", "")).strip()[:80] or f"coluna {i + 1}"
        n, k = base, 2
        while n in out:
            n, k = f"{base} {k}", k + 1
        out.append(n)
    return out


def ler_numero(s: str) -> float | None:
    s = s.replace("R$", "").replace("\xa0", "").strip()
    pct = s.endswith("%")
    s = s.rstrip("%").strip()
    if _BR.match(s) or _BR_INT.match(s):
        s = s.replace(".", "").replace(",", ".")
    elif _EN_MIL.match(s):
        s = s.replace(",", "")
    elif not _EN.match(s):
        return None
    return float(s) / 100 if pct else float(s)


def ler_data(s: str) -> date | None:
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%Y-%m", "%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, f).date()  # noqa: DTZ007 (só a data interessa)
        except ValueError:
            continue
    return None


def _tipar(vs: list[str]) -> tuple[str, np.ndarray]:
    cheios = [v for v in vs if v.lower() not in _VAZIOS]
    if cheios:
        ns = [ler_numero(v) for v in cheios[:200]]
        if all(n is not None for n in ns):
            todos = [None if v.lower() in _VAZIOS else ler_numero(v) for v in vs]
            if sum(n is not None for n in todos) >= 0.98 * len(cheios):
                return "numero", np.array([np.nan if n is None else n for n in todos], np.float64)
        if all(ler_data(v) for v in cheios[:200]):
            ds = [ler_data(v) if v else None for v in vs]
            return "data", np.array([d.isoformat() if d else "" for d in ds])
    return "tipo", np.array(["" if v.lower() in _VAZIOS else v[:MAX_CELULA] for v in vs])


def ler_texto(bruto: bytes) -> str:
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return bruto.decode(cod)
        except UnicodeDecodeError:
            continue
    return bruto.decode("latin-1")


def importar(nome: str, bruto: bytes, so_texto: int = 0) -> Tabela:
    if len(bruto) > MAX_BYTES:
        raise ErroArqueia("O arquivo passa de 300 MB. Traga uma parte menor.")
    ext = Path(nome).suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        return Tabela.de_linhas(_excel(bruto), so_texto=so_texto)
    if ext not in (".csv", ".txt", ".tsv"):
        raise ErroArqueia("Este formato não é uma tabela que a Arqueia lê. Use CSV ou Excel (.xlsx).")
    texto = ler_texto(bruto)
    primeira = texto.split("\n", 1)[0]
    sep = max(";\t,|", key=primeira.count)
    avisos: list[str] = []
    linhas = []
    for l in csv.reader(io.StringIO(texto), delimiter=sep):
        if len(linhas) > MAX_LINHAS:
            avisos.append("A tabela passa de 1 milhão de linhas. Foram usadas as primeiras.")
            break
        linhas.append(l)
    return Tabela.de_linhas(linhas, avisos, so_texto)


def _excel(bruto: bytes) -> list[list[str]]:
    import openpyxl

    try:
        livro = openpyxl.load_workbook(io.BytesIO(bruto), read_only=True, data_only=True)
    except Exception as e:
        raise ErroArqueia("Não consegui abrir esta planilha. Salve de novo como .xlsx e tente outra vez.", repr(e)) from e
    out = []
    for l in livro.worksheets[0].iter_rows(values_only=True, max_row=MAX_LINHAS + 1, max_col=MAX_COLUNAS + 1):
        out.append(["" if v is None else v.strftime("%Y-%m-%d") if isinstance(v, (datetime, date)) else repr(v) if isinstance(v, float) else str(v) for v in l])
    while out and all(not l[-1] for l in out if l) and out[0]:
        out = [l[:-1] for l in out]
    return out
