"""Recebe arquivos da pessoa, mostra o que encontrou e guarda no projeto."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio import entradas as en
from arqueia.dominio.tabela import Tabela, importar, ler_texto
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it

MAX_TEXTO = en.MAX_TEXTO_MB * 1024 * 1024


def guardar_tabela(dep: Deposito, pid: str, t: Tabela) -> str:
    s = io.BytesIO()
    t.gravar(s)  # type: ignore[arg-type]
    return dep.guardar_dado(pid, s.getvalue(), "npz")


def guardar_midia(dep: Deposito, pid: str, desc: dict[str, Any], seq: np.ndarray) -> str:
    return dep.guardar_dado(pid, aq.empacotar({"desc": np.array(json.dumps(desc)), "seq": seq}), "npz")


def decisoes(t: Tabela) -> Tabela:
    """Aceita qualquer planilha com o pedido e o que usar: pelos títulos ou, na falta deles, pelas duas primeiras colunas."""
    if len(t.nomes) < 2:
        raise ErroArqueia("Traga uma planilha com duas colunas: o pedido e o que usar para atender.")
    a, b = ("pedido", "usar") if {"pedido", "usar"} <= set(t.nomes) else t.nomes[:2]
    origem = t.col["origem"].tolist() if "origem" in t.nomes else [""] * t.n
    return Tabela.de_dicts([dict(zip(dc.COLUNAS, (str(p), str(u), str(o)), strict=True)) for p, u, o in zip(t.col[a].tolist(), t.col[b].tolist(), origem, strict=True)], en.MAX_CELULA)


_SINONIMOS = {"instrucao": "instrução", "prompt": "instrução", "texto": "resposta", "saída": "resposta", "saida": "resposta", "pedido": "entrada"}


def com_instrucao(t: Tabela) -> Tabela | None:
    """A planilha no formato de textos com instrução, ou nada quando ela não tem essa coluna."""
    nomes = {_SINONIMOS.get(n.lower(), n.lower()): n for n in t.nomes}
    if "instrução" not in nomes:
        return None
    if "resposta" not in nomes:
        raise ErroArqueia("A planilha tem a coluna instrução, mas falta a coluna resposta: o texto que ele deve escrever.")
    vazio = [""] * t.n
    cs = [t.col[nomes[c]].tolist() if c in nomes else vazio for c in en.COLUNAS_INSTRUCAO]
    return Tabela.de_dicts([dict(zip(en.COLUNAS_INSTRUCAO, map(str, l), strict=True)) for l in zip(*cs, strict=True)], en.MAX_CELULA_TEXTO)


def _textos(arquivos: list[tuple[str, bytes]]) -> tuple[bytes, str]:
    """(conteúdo, extensão). Planilha com a coluna instrução fica como tabela. O resto vira texto corrido."""
    nome, bruto = arquivos[0]
    ext = Path(nome).suffix.lower()
    if ext in (".csv", ".xlsx", ".xlsm") and len(arquivos) == 1 and len(bruto) <= MAX_TEXTO:
        try:
            t = com_instrucao(importar(nome, bruto, en.MAX_CELULA_TEXTO))
        except ErroArqueia:
            if ext != ".csv" or "instru" in ler_texto(bruto[:2000]).split("\n", 1)[0].lower():
                raise
            t = None  # um .csv qualquer sempre foi aceito como texto
        if t is not None:
            letras = len("\n".join(map(it.em_texto, it.linhas(t))))
            _tamanho(letras)
            s = io.BytesIO()
            t.gravar(s)  # type: ignore[arg-type]
            return s.getvalue(), "npz"
        if ext != ".csv":
            raise ErroArqueia("Para textos, a planilha precisa das colunas instrução, entrada e resposta. Sem instruções, use um arquivo .txt com um exemplo por linha.")
    partes = []
    for nome, bruto in arquivos:
        if Path(nome).suffix.lower() not in (".txt", ".md", ".csv"):
            raise ErroArqueia(f"Não leio {Path(nome).suffix or 'este arquivo'} como texto. Use arquivos .txt ou .md.")
        if len(bruto) > MAX_TEXTO:
            raise ErroArqueia(f"O arquivo passa de {en.MAX_TEXTO_MB} MB. Traga uma parte menor.")
        partes.append(ler_texto(bruto).replace("\r\n", "\n").strip())
    texto = "\n".join(partes)
    _tamanho(len(texto))
    return texto.encode(), "txt"


def _tamanho(letras: int) -> None:
    if letras < en.MIN_LETRAS:
        raise ErroArqueia(f"O texto tem só {letras} letras. São precisas ao menos {en.MIN_LETRAS}, e bons resultados pedem muito mais.")


def receber(dep: Deposito, pid: str, tipo: str, arquivos: list[tuple[str, bytes]], op: dict[str, int] | None = None) -> str:
    """``tipo``: o do bloco que vai usar os dados. Devolve o nome guardado."""
    if not arquivos:
        raise ErroArqueia("Nenhum arquivo chegou. Tente de novo.")
    if tipo in ("tabela", "serie"):
        return guardar_tabela(dep, pid, importar(*arquivos[0]))
    if tipo == "decisoes":
        return guardar_tabela(dep, pid, decisoes(importar(*arquivos[0], en.MAX_CELULA)))
    if tipo == "midia":
        op = op or {}
        return guardar_midia(dep, pid, *md.importar(arquivos, max(8, min(20, op.get("lado", md.LADO))), max(4, min(32, op.get("cores", md.CORES)))))
    if tipo != "textos":
        raise ErroArqueia("Este bloco não recebe arquivos.")
    return dep.guardar_dado(pid, *_textos(arquivos))


def previa(dep: Deposito, pid: str, tipo: str, nome: str) -> dict[str, Any]:
    p = dep.dado(pid, nome)
    if tipo in ("tabela", "serie", "decisoes") or tipo == "textos" and p.suffix == ".npz":
        t = Tabela.ler(p)
        return {"tipo": "tabela", "resumo": t.resumo(), "nomes": t.nomes, "tipos": t.tipos, "linhas": [list(q.values()) for q in t.linhas(0, 50)]}
    if tipo == "midia":
        d = aq.desempacotar(p.read_bytes())
        desc, seq = json.loads(str(d["desc"])), d["seq"]
        k = len(desc["livro"])
        quais = np.linspace(0, len(seq) - 1, min(12, len(seq))).astype(int)
        return {"tipo": "midia", "desc": {q: v for q, v in desc.items() if q != "livro"}, "pedacos": k, "exemplos": [{"rotulo": desc["rotulos"][int(seq[i, 0]) - k], **md.mostrar(desc, seq[i, 1:].tolist())} for i in quais]}
    texto = p.read_text(encoding="utf-8")
    linhas = [l for l in texto.split("\n") if l.strip()]
    return {"tipo": "texto", "letras": len(texto), "palavras": len(texto.split()), "linhas": len(linhas), "diferentes": len(set(linhas)), "comeco": "\n".join(linhas[:40])[:4000]}
