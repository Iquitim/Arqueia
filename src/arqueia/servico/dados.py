"""A janela de dados: mostra tudo o que um bloco guarda e grava as mudanças como um dado novo.

O dado guardado nunca muda no lugar. Assim, desfazer no canvas volta ao anterior, e uma versão antiga continua fiel ao que estudou.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio.entradas import MAX_CELULA, MAX_CELULA_TEXTO, MAX_TIPOS, MIN_EXEMPLOS, MIN_LETRAS
from arqueia.dominio.tabela import MAX_COLUNAS, MAX_LINHAS, Tabela, ler_data, ler_numero, valor
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it
from arqueia.servico.entrada import MAX_TEXTO, guardar_midia, guardar_tabela

LINHAS_POR_VEZ, MIDIAS_POR_VEZ, LETRAS_POR_PARTE = 400, 60, 200_000
TIPOS = {"numero": "um número", "data": "uma data, como 25/12/2026", "tipo": "um texto"}


# ---------------------------------------------------------------- tabelas e séries
def _ordem(t: Tabela, ordem: str, desce: bool, busca: str) -> np.ndarray:
    """Quais linhas aparecem, e em que sequência. Os números são sempre os da tabela guardada."""
    quais = np.arange(t.n)
    if busca := busca.strip().lower():
        n = ler_numero(busca)
        acha = np.zeros(t.n, bool)
        for c in t.nomes:
            if t.tipos[c] == "numero":
                acha |= (t.col[c] == n) if n is not None else False
            else:
                acha |= np.char.find(np.char.lower(t.col[c]), busca) >= 0
        if d := ler_data(busca):
            for c in t.nomes:
                if t.tipos[c] == "data":
                    acha |= t.col[c] == d.isoformat()
        quais = quais[acha]
    if ordem:
        if ordem not in t.tipos:
            raise ErroArqueia(f"A tabela não tem a coluna {ordem}.")
        v = t.col[ordem][quais]
        vazio = np.isnan(v) if t.tipos[ordem] == "numero" else v == ""
        cheios = np.nonzero(~vazio)[0]
        o = cheios[np.argsort(v[cheios], kind="stable")]
        quais = quais[np.concatenate([o[::-1] if desce else o, np.nonzero(vazio)[0]])]  # os vazios vão sempre para o fim
    return quais


def linhas(t: Tabela, ini: int, n: int, ordem: str = "", desce: bool = False, busca: str = "") -> dict[str, Any]:
    quais = _ordem(t, ordem, desce, busca) if ordem or busca.strip() else None
    total = t.n if quais is None else len(quais)
    ini = max(0, min(ini, total))
    parte = (np.arange(ini, min(total, ini + min(n, LINHAS_POR_VEZ))) if quais is None else quais[ini : ini + min(n, LINHAS_POR_VEZ)]).tolist()
    return {"total": total, "todas": t.n, "nomes": t.nomes, "tipos": t.tipos, "ini": ini, "quais": parte, "linhas": [[valor(t.col[c][i]) for c in t.nomes] for i in parte]}


def ler_celula(texto: Any, tipo: str, limite: int = MAX_CELULA) -> Any:
    """O que a pessoa escreveu, no tipo da coluna. Vazio é aceito em todas."""
    s = "" if texto is None else str(texto).strip()
    if tipo == "numero":
        if not s:
            return np.nan
        n = ler_numero(s)
        if n is None or not np.isfinite(n):
            raise ErroArqueia(f"“{s[:40]}” não é um número. Escreva como 1234,5 ou deixe vazio.")
        return n
    if tipo == "data":
        d = ler_data(s) if s else None
        if s and d is None:
            raise ErroArqueia(f"“{s[:40]}” não é uma data. Escreva como 25/12/2026 ou deixe vazio.")
        return d.isoformat() if d else ""
    if len(s) > limite:
        raise ErroArqueia(f"O texto tem {len(s)} letras. Cada célula guarda até {limite}.")
    return s


def _converter(v: np.ndarray, de: str, para: str, nome: str) -> np.ndarray:
    if de == para:
        return v
    textos = ["" if q is None else str(q).replace(".", ",") if de == "numero" else str(q) for q in map(valor, v)]
    if para == "tipo":
        return np.array(textos)
    out, ruins = [], 0
    for s in textos:
        try:
            out.append(ler_celula(s, para))
        except ErroArqueia:
            ruins += 1
    if ruins:
        raise ErroArqueia(f"{ruins} {'valor' if ruins == 1 else 'valores'} de {nome} não {'é' if ruins == 1 else 'são'} {TIPOS[para]}. Corrija antes de trocar o tipo.")
    return np.array(out, np.float64 if para == "numero" else str)


def mudar_tabela(t: Tabela, m: dict[str, Any], limite: int = MAX_CELULA) -> Tabela:
    """``m``: ``colunas`` (como ficam: de onde vêm, nome e tipo), ``celulas`` [linha, coluna, valor], ``apagar`` e ``novas`` (linhas do fim).

    Nas células, a linha é a da tabela guardada, ou ``n + k`` para a k-ésima linha nova. A coluna é a posição em ``colunas``.
    """
    pedidas = m.get("colunas") or [{"de": c, "nome": c, "tipo": t.tipos[c]} for c in t.nomes]
    novas = int(m.get("novas") or 0)
    if not pedidas:
        raise ErroArqueia("A tabela precisa de ao menos uma coluna.")
    if len(pedidas) > MAX_COLUNAS or not 0 <= novas <= MAX_LINHAS:
        raise ErroArqueia(f"O limite é de {MAX_COLUNAS} colunas e de 1 milhão de linhas.")
    nomes = [" ".join(str(c["nome"]).split())[:80] for c in pedidas]
    if not all(nomes):
        raise ErroArqueia("Toda coluna precisa de um nome.")
    if rep := next((n for i, n in enumerate(nomes) if n in nomes[:i]), None):
        raise ErroArqueia(f"Há duas colunas chamadas {rep}. Mude o nome de uma.")
    total, por = t.n + novas, {}
    for i, j, v in m.get("celulas") or []:
        if not (0 <= int(i) < total and 0 <= int(j) < len(pedidas)):
            raise ErroArqueia("Uma das mudanças aponta para uma célula que não existe mais. Abra os dados de novo.")
        por.setdefault(int(j), []).append((int(i), v))
    fica = np.ones(total, bool)
    if apagar := [int(i) for i in m.get("apagar") or [] if 0 <= int(i) < total]:
        fica[apagar] = False
    if not fica.any():
        raise ErroArqueia("A tabela precisa de ao menos uma linha.")
    col, tipos = {}, {}
    for j, (c, nome) in enumerate(zip(pedidas, nomes, strict=True)):
        tipo, de = c["tipo"], c.get("de")
        if tipo not in TIPOS or (de is not None and de not in t.tipos):
            raise ErroArqueia("Uma das colunas não existe mais. Abra os dados de novo.")
        vazio = np.nan if tipo == "numero" else ""
        mudou = por.get(j, [])
        # Trocar o tipo confere só o que vai ficar: célula corrigida ou linha apagada não atrapalha.
        base = t.col[de].copy() if de is not None else np.full(t.n, vazio)
        if de is not None and t.tipos[de] != tipo:
            some = [i for i, _ in mudou if i < t.n] + [i for i in apagar if i < t.n]
            base[some] = np.nan if t.tipos[de] == "numero" else ""
            base = _converter(base, t.tipos[de], tipo, nome)
        v = np.concatenate([base, np.full(novas, vazio)]).astype(np.float64 if tipo == "numero" else object)
        for i, q in mudou:
            if fica[i]:
                try:
                    v[i] = ler_celula(q, tipo, limite)
                except ErroArqueia as e:
                    raise ErroArqueia(f"Coluna {nome}: {e.mensagem}") from e
        v = v[fica]
        # De objeto para texto, a largura acompanha a célula mais longa, e nada é cortado.
        col[nome], tipos[nome] = (v if tipo == "numero" else v.astype(str)), tipo
    return Tabela(nomes, tipos, col, [])


# ---------------------------------------------------------------- textos
def cortes(texto: str) -> list[int]:
    """Onde cada parte começa. O corte cai no fim de uma linha, quando há uma por perto."""
    out, i = [0], 0
    while len(texto) - i > LETRAS_POR_PARTE:
        j = texto.rfind("\n", i + LETRAS_POR_PARTE // 2, i + LETRAS_POR_PARTE)
        i = j + 1 if j >= 0 else i + LETRAS_POR_PARTE
        out.append(i)
    return out


def parte_do_texto(texto: str, qual: int, busca: str = "") -> dict[str, Any]:
    ini = cortes(texto)
    qual = max(0, min(qual, len(ini) - 1))
    fins = [*ini[1:], len(texto)]
    out: dict[str, Any] = {"partes": len(ini), "parte": qual, "texto": texto[ini[qual] : fins[qual]], "letras": len(texto), "linha": texto.count("\n", 0, ini[qual]) + 1}
    if busca:
        b = busca.lower()
        # Onde a busca aparece: quantas vezes em cada parte, para pular direto para ela.
        out["achados"] = [texto[a:z].lower().count(b) for a, z in zip(ini, fins, strict=True)]
    return out


def mudar_texto(texto: str, partes: dict[int, str]) -> str:
    ini = cortes(texto)
    fins = [*ini[1:], len(texto)]
    if any(not 0 <= i < len(ini) for i in partes):
        raise ErroArqueia("Uma das partes mudadas não existe mais. Abra os dados de novo.")
    novo = "".join(partes.get(i, texto[a:z]) for i, (a, z) in enumerate(zip(ini, fins, strict=True))).replace("\r\n", "\n")
    if len(novo.strip()) < MIN_LETRAS:
        raise ErroArqueia(f"O texto ficaria com {len(novo.strip())} letras. São precisas ao menos {MIN_LETRAS}.")
    if len(novo.encode()) > MAX_TEXTO:
        raise ErroArqueia("O texto passaria de 100 MB.")
    return novo


# ---------------------------------------------------------------- imagens, sons e vídeos
def midias(desc: dict[str, Any], seq: np.ndarray, ini: int, n: int, rotulo: str = "") -> dict[str, Any]:
    k = len(desc["livro"])
    quais = np.arange(len(seq))
    if rotulo:
        if rotulo not in desc["rotulos"]:
            raise ErroArqueia("Este tipo não existe nos dados.")
        quais = np.nonzero(seq[:, 0] == k + desc["rotulos"].index(rotulo))[0]
    conta = np.bincount(np.clip(seq[:, 0] - k, 0, None), minlength=len(desc["rotulos"]))
    ini = max(0, min(ini, len(quais)))
    parte = quais[ini : ini + min(n, MIDIAS_POR_VEZ)].tolist()
    itens = [{"i": i, "rotulo": desc["rotulos"][int(seq[i, 0]) - k], **md.mostrar(desc, seq[i, 1:].tolist())} for i in parte]
    if desc["tipo"] == "imagem":
        for q in itens:
            q["ids"] = seq[q["i"], 1:].tolist()
    cores = [] if desc["tipo"] == "som" else [f"rgb({', '.join(str(int(np.clip(round(c), 0, 255))) for c in cor)})" for cor in desc["livro"]]
    return {"total": len(quais), "todas": len(seq), "ini": ini, "itens": itens, "midia": desc["tipo"], "lado": desc["lado"], "cores": cores, "rotulos": [[r, int(q)] for r, q in zip(desc["rotulos"], conta, strict=True)]}


def mudar_midia(desc: dict[str, Any], seq: np.ndarray, m: dict[str, Any]) -> tuple[dict[str, Any], np.ndarray]:
    """``m``: ``rotulos`` {exemplo: tipo}, ``apagar`` [exemplos] e ``pintar`` {exemplo: [cor de cada quadradinho]}."""
    seq, k = seq.copy(), len(desc["livro"])
    nome = [desc["rotulos"][int(i) - k] for i in seq[:, 0]]

    def existe(i: Any) -> int:
        if not 0 <= int(i) < len(seq):
            raise ErroArqueia("Um dos exemplos mudados não existe mais. Abra os dados de novo.")
        return int(i)

    for i, r in (m.get("rotulos") or {}).items():
        r = " ".join(str(r).split())[:30]
        if not r:
            raise ErroArqueia("Todo exemplo precisa de um tipo.")
        nome[existe(i)] = r
    if (pintar := m.get("pintar") or {}) and desc["tipo"] != "imagem":
        raise ErroArqueia("Só dá para pintar imagens.")
    for i, ids in pintar.items():
        if len(ids) != seq.shape[1] - 1 or not all(isinstance(q, int) and 0 <= q < k for q in ids):
            raise ErroArqueia("O desenho mudado não tem o tamanho certo.")
        seq[existe(i), 1:] = ids
    fica = np.ones(len(seq), bool)
    fica[[existe(i) for i in m.get("apagar") or []]] = False
    if fica.sum() < MIN_EXEMPLOS:
        raise ErroArqueia(f"Ficariam {int(fica.sum())} exemplos. São precisos ao menos {MIN_EXEMPLOS}.")
    nome = [n for n, f in zip(nome, fica, strict=True) if f]
    rotulos = [r for r in desc["rotulos"] if r in nome] + sorted(set(nome) - set(desc["rotulos"]))
    if len(rotulos) > MAX_TIPOS:
        raise ErroArqueia(f"São no máximo {MAX_TIPOS} tipos.")
    seq = seq[fica]
    seq[:, 0] = [k + rotulos.index(n) for n in nome]
    return {**desc, "rotulos": rotulos, "exemplos": len(seq), "ruins": 0}, seq


# ---------------------------------------------------------------- o que a tela pede
def _midia(dep: Deposito, pid: str, nome: str) -> tuple[dict[str, Any], np.ndarray]:
    d = aq.desempacotar(dep.dado(pid, nome).read_bytes())
    return json.loads(str(d["desc"])), d["seq"]


def limite_de(tipo: str) -> int:
    return MAX_CELULA_TEXTO if tipo == "textos" else MAX_CELULA


def salvar(dep: Deposito, pid: str, tipo: str, nome: str, m: dict[str, Any]) -> str:
    if tipo == "textos" and nome.endswith(".npz"):
        t = mudar_tabela(Tabela.ler(dep.dado(pid, nome)), m, limite_de(tipo))
        if (n := len("\n".join(map(it.em_texto, it.linhas(t))))) < MIN_LETRAS:
            raise ErroArqueia(f"O texto ficaria com {n} letras. São precisas ao menos {MIN_LETRAS}.")
        return guardar_tabela(dep, pid, t)
    if tipo in ("tabela", "serie", "decisoes"):
        t = mudar_tabela(Tabela.ler(dep.dado(pid, nome)), m)
        if tipo == "decisoes":
            dc.linhas(t)  # recusa se faltar uma das colunas
        return guardar_tabela(dep, pid, t)
    if tipo == "midia":
        return guardar_midia(dep, pid, *mudar_midia(*_midia(dep, pid, nome), m))
    if tipo != "textos":
        raise ErroArqueia("Este bloco não guarda dados.")
    velho = dep.dado(pid, nome).read_text(encoding="utf-8")
    return dep.guardar_dado(pid, mudar_texto(velho, {int(i): str(t) for i, t in (m.get("partes") or {}).items()}).encode(), "txt")


def ver_midia(dep: Deposito, pid: str, nome: str, ini: int, n: int, rotulo: str) -> dict[str, Any]:
    return midias(*_midia(dep, pid, nome), ini, n, rotulo)


def ver_texto(dep: Deposito, pid: str, nome: str, parte: int, busca: str) -> dict[str, Any]:
    return parte_do_texto(dep.dado(pid, nome).read_text(encoding="utf-8"), parte, busca)
