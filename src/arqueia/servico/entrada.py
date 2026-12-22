"""Recebe arquivos da pessoa, mostra o que encontrou e guarda no projeto."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio.tabela import Tabela, importar, ler_texto
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md

MAX_TEXTO = 100 * 1024 * 1024


def guardar_tabela(dep: Deposito, pid: str, t: Tabela) -> str:
    s = io.BytesIO()
    t.gravar(s)  # type: ignore[arg-type]
    return dep.guardar_dado(pid, s.getvalue(), "npz")


def guardar_midia(dep: Deposito, pid: str, desc: dict[str, Any], seq: np.ndarray) -> str:
    return dep.guardar_dado(pid, aq.empacotar({"desc": np.array(json.dumps(desc)), "seq": seq}), "npz")


def receber(dep: Deposito, pid: str, tipo: str, arquivos: list[tuple[str, bytes]], op: dict[str, int] | None = None) -> str:
    """``tipo``: o do bloco que vai usar os dados. Devolve o nome guardado."""
    if not arquivos:
        raise ErroArqueia("Nenhum arquivo chegou. Tente de novo.")
    if tipo in ("tabela", "serie"):
        return guardar_tabela(dep, pid, importar(*arquivos[0]))
    if tipo == "midia":
        op = op or {}
        return guardar_midia(dep, pid, *md.importar(arquivos, max(8, min(20, op.get("lado", md.LADO))), max(4, min(32, op.get("cores", md.CORES)))))
    if tipo != "textos":
        raise ErroArqueia("Este bloco não recebe arquivos.")
    partes = []
    for nome, bruto in arquivos:
        if Path(nome).suffix.lower() not in (".txt", ".md", ".csv"):
            raise ErroArqueia(f"Não leio {Path(nome).suffix or 'este arquivo'} como texto. Use arquivos .txt ou .md.")
        if len(bruto) > MAX_TEXTO:
            raise ErroArqueia("O arquivo passa de 100 MB. Traga uma parte menor.")
        partes.append(ler_texto(bruto).replace("\r\n", "\n").strip())
    texto = "\n".join(partes)
    if len(texto) < 500:
        raise ErroArqueia(f"O texto tem só {len(texto)} letras. São precisas ao menos 500, e bons resultados pedem muito mais.")
    return dep.guardar_dado(pid, texto.encode(), "txt")


def previa(dep: Deposito, pid: str, tipo: str, nome: str) -> dict[str, Any]:
    p = dep.dado(pid, nome)
    if tipo in ("tabela", "serie"):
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
