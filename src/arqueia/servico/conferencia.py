"""Confere os dados de um SLM antes do treino, mostra como ele vai lê-los e monta os arquivos para preencher."""

from __future__ import annotations

import io
import json
import zipfile
from collections import Counter
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.dominio import entradas as en
from arqueia.dominio.grafo import Grafo, No
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto.pedacos import Dicionario
from arqueia.servico.leitura import num
from arqueia.servico.modelos import Modelos

MAX_AMOSTRA = 20_000
MAX_CONTEXTO, MAX_VOCABULARIO = 256, 6000  # os mesmos limites da peça Tokens
BOM, RUIM, IMPEDE = "bom", "atrapalha", "impede"


class _Lista:
    def __init__(self) -> None:
        self.itens: list[dict[str, Any]] = []

    def por(self, nivel: str, texto: str, **ir: Any) -> None:
        """``ir``: aonde o botão leva. ``busca`` e ``rotulo`` abrem os dados ali; ``ajuste`` muda a peça Tokens."""
        self.itens.append({"nivel": nivel, "texto": texto, **({"ir": ir} if ir else {})})


def _qtd(n: int, um: str, muitos: str) -> str:
    return f"{num(n, 0)} {um if n == 1 else muitos}"


def _pct(parte: int, todo: int) -> int:
    return round(100 * parte / max(1, todo))


def conferir(modelos: Modelos, pid: str, g: Grafo, cap: str) -> dict[str, Any]:
    c = g.no(cap)
    fonte = g.fonte(cap) if g.familia(cap) == "texto" else None
    if fonte is None or not fonte.params.get("arquivo"):
        raise ErroArqueia(f"{c.rotulo} ainda está sem dados.")
    tok = next((p.params for p in g.filhos(cap) if p.tipo == "tokenizador"), None)
    if tok is None:
        raise ErroArqueia("Falta a peça Tokens.")
    l = _Lista()
    if fonte.tipo == "midia":
        qual, amostras = _midia(modelos, pid, fonte, l)
    elif fonte.tipo == "decisoes":
        qual, amostras = "decisao", _decisoes(modelos, pid, fonte, tok, l)
    else:
        qual, amostras = _textos(modelos, pid, fonte, tok, l)
    ordem = {IMPEDE: 0, RUIM: 1, BOM: 2}
    return {"entrada": qual, "itens": sorted(l.itens, key=lambda i: ordem[i["nivel"]]), "amostras": amostras}


def _tokens(dic: Dicionario, ids: list[int], texto: str | None = None) -> list[list[Any]]:
    """[token, ele conhece?]. O que não conhece aparece como a pessoa escreveu."""
    ps = dic.cortar(texto) if texto is not None else [dic.lista[i] for i in ids]
    return [[p, i != 0] for p, i in zip(ps, ids, strict=False)][:48]


def _espalhados(n: int, quantos: int = 3) -> list[int]:
    return sorted(set(np.linspace(0, n - 1, min(quantos, n)).astype(int).tolist())) if n else []


def _comprimentos(dic: Dicionario, linhas: list[str]) -> np.ndarray:
    return np.array([len(dic.codificar(q)) for q in linhas] or [0])


def _caber(l: _Lista, tam: np.ndarray, contexto: int, linhas: list[str], instrucao: bool) -> None:
    fora = int((tam > contexto).sum())
    if not fora:
        l.por(BOM, f"A maior linha tem {tam.max()} tokens e cabe na janela de contexto, de {contexto}.")
        return
    # Umas poucas linhas enormes não justificam uma janela enorme: o ajuste cobre 98% delas.
    quer = int(np.ceil(np.quantile(tam, 0.98) / 8) * 8)
    fim = "Nelas, ele não vê a instrução junto com o fim do texto." if instrucao else "Nelas, ele não vê o começo junto com o fim."
    texto = f"{_pct(fora, len(tam)) or 'Menos de 1'}% das linhas não cabem na janela de contexto, de {contexto} tokens. {fim}"
    pior = linhas[int(tam.argmax())][:60]
    if contexto < quer <= MAX_CONTEXTO:
        l.por(RUIM, texto, ajuste={"contexto": quer}, nome=f"Usar {quer} tokens")
    else:
        l.por(RUIM, f"{texto} Quebre as linhas mais longas.", busca=pior, nome="Ver a mais longa")


def _textos(modelos: Modelos, pid: str, fonte: No, tok: dict[str, Any], l: _Lista) -> tuple[str, list[dict[str, Any]]]:
    texto, com = it.ler(modelos.dep.dado(pid, fonte.params["arquivo"]))
    todas = [q for q in (q.strip() for q in texto.split("\n")) if q]
    r = np.random.default_rng(0)
    linhas = todas if len(todas) <= MAX_AMOSTRA else [todas[i] for i in np.sort(r.choice(len(todas), MAX_AMOSTRA, replace=False))]
    dic, contexto = modelos.dicionario(pid, fonte, tok), int(tok["contexto"])
    conta = Counter(linhas)
    if len(texto.strip()) < en.MIN_LETRAS:
        l.por(IMPEDE, f"São {num(len(texto.strip()), 0)} letras. O mínimo é {en.MIN_LETRAS}.", abrir=True, nome="Abrir os dados")
    bom, n = (en.BOM_INSTRUCOES if com else en.BOM_LINHAS), len(conta)
    if len(linhas) < len(todas):
        l.por(BOM, f"São {num(len(todas), 0)} linhas. Esta conferência olhou {num(MAX_AMOSTRA, 0)} delas, sorteadas.")
    elif n >= bom:
        l.por(BOM, f"São {num(n, 0)} linhas diferentes, uma boa quantidade.")
    else:
        l.por(RUIM, f"São {_qtd(n, 'linha diferente', 'linhas diferentes')}. Dá para treinar, mas bons resultados costumam pedir {num(bom, 0)} ou mais.")
    rep = len(linhas) - n
    if _pct(rep, len(linhas)) >= 20:
        l.por(RUIM, f"{_pct(rep, len(linhas))}% das linhas são repetidas. Ele tende a decorar essas frases.", busca=conta.most_common(1)[0][0][:60], nome="Ver a mais repetida")
    elif rep:
        l.por(BOM, "Quase não há linhas repetidas.")
    curtas = [q for q in linhas if len(q.split()) < 3]
    if _pct(len(curtas), len(linhas)) >= 10:
        l.por(RUIM, f"{_pct(len(curtas), len(linhas))}% das linhas têm menos de três palavras e ensinam pouco.", busca=curtas[0], nome="Ver uma delas")
    _caber(l, _comprimentos(dic, linhas), contexto, linhas, bool(com))
    if com:
        _instrucoes(com, dic, l)
    sabe = Counter(i == 0 for q in linhas[:2000] for i in dic.codificar(q))
    if (fora := _pct(sabe[True], sabe.total())) >= 8:
        maior = min(MAX_VOCABULARIO, 2 * int(tok["vocabulario"]))
        l.por(RUIM, f"{fora}% das palavras ficam fora do vocabulário, de {num(tok['vocabulario'], 0)} tokens, e viram “desconhecida”.", **({"ajuste": {"vocabulario": maior}, "nome": f"Usar {num(maior, 0)}"} if maior > int(tok["vocabulario"]) else {}))
    amostras = [{"texto": q, "tokens": _tokens(dic, dic.codificar(q), q), "total": len(dic.codificar(q))} for q in (linhas[i] for i in _espalhados(len(linhas)))]
    return ("instrucao" if com else "texto"), amostras


def _instrucoes(com: list[it.Linha], dic: Dicionario, l: _Lista) -> None:
    r = it.resumir(com)
    assert r
    quais = r["lista"]
    if len(quais) < 2:
        l.por(RUIM, "Há só uma instrução. Sem outra para comparar, ele não aprende que ela muda alguma coisa.", abrir=True, nome="Abrir os dados")
        return
    l.por(BOM, f"São {len(quais)} instruções diferentes{', e parte das linhas não tem nenhuma' if r['sem'] else ''}.")
    if not r["sem"]:
        l.por(RUIM, "Todas as linhas têm instrução. Sem prompt, ele vai escolher uma por conta própria. Deixe parte das linhas sem.")
    poucas = [i for i, n in quais if n < 30]
    if poucas:
        l.por(RUIM, f"“{poucas[0]}” aparece em poucas linhas{f', assim como outras {len(poucas) - 1}' if len(poucas) > 1 else ''}. Ele pode não aprender a segui-la.", busca=poucas[0], nome="Ver as linhas")
    if ruim := next((i for i, _ in quais if it._NEGA.search(i)), None):
        l.por(RUIM, f"“{ruim}” é uma negação. Prefira dizer o que a resposta deve ser.", busca=ruim, nome="Ver as linhas")


def _decisoes(modelos: Modelos, pid: str, fonte: No, tok: dict[str, Any], l: _Lista) -> list[dict[str, Any]]:
    linhas = [q for q in dc.linhas(modelos.tabela(pid, fonte)) if q[0].strip() and q[1].strip()]
    por: dict[str, set[str]] = {}
    donos: dict[str, set[str]] = {}
    for p, u, _ in linhas:
        por.setdefault(u, set()).add(dc.limpar(p))
        donos.setdefault(dc.limpar(p), set()).add(u)
    n = len(donos)
    if n < en.MIN_EXEMPLOS:
        l.por(IMPEDE, f"São {_qtd(n, 'pedido diferente', 'pedidos diferentes')}. O mínimo é {en.MIN_EXEMPLOS}.", abrir=True, nome="Abrir os dados")
    else:
        l.por(BOM, f"São {num(n, 0)} pedidos diferentes para {_qtd(len(por), 'opção', 'opções')}.")
    if len(por) < 2:
        l.por(IMPEDE, "Há só uma opção. Para decidir, ele precisa de duas ou mais.", abrir=True, nome="Abrir os dados")
    poucos = sorted((len(v), k) for k, v in por.items())
    fracas = [k for q, k in poucos if q < en.MIN_JEITOS]
    if fracas and not any(len(v) >= en.MIN_JEITOS for v in por.values()):
        l.por(IMPEDE, f"Nenhuma opção tem {en.MIN_JEITOS} jeitos de pedir. Sem isso, não sobra pedido para a prova.", busca=fracas[0], nome="Ver os pedidos")
    elif fracas:
        l.por(RUIM, f"{fracas[0]} tem só {_qtd(poucos[0][0], 'jeito', 'jeitos')} de pedir{f', e outras {len(fracas) - 1} opções também têm poucos' if len(fracas) > 1 else ''}. O bom é ter {en.BOM_JEITOS} ou mais.", busca=fracas[0], nome="Ver os pedidos")
    if len(poucos) > 1 and poucos[-1][0] > 5 * poucos[0][0]:
        l.por(RUIM, f"{poucos[-1][1]} tem {num(poucos[-1][0], 0)} pedidos e {poucos[0][1]} tem {num(poucos[0][0], 0)}. Na dúvida, ele vai preferir a que mais viu.", busca=poucos[0][1], nome=f"Ver {poucos[0][1]}")
    if briga := [k for k, v in donos.items() if len(v) > 1]:
        l.por(RUIM, f"{_qtd(len(briga), 'pedido aparece', 'pedidos aparecem')} com duas opções diferentes, como “{briga[0]}”. Vale o último.", busca=briga[0], nome="Ver os dois")
    iguais: dict[str, list[str]] = {}
    for k in por:
        iguais.setdefault(dc.limpar(k), []).append(k)
    if dobro := next((v for v in iguais.values() if len(v) > 1), None):
        l.por(RUIM, f"“{dobro[0]}” e “{dobro[1]}” parecem a mesma opção, mas ele as trata como duas.", busca=dobro[1], nome="Ver os pedidos")
    dic, contexto = modelos.dicionario(pid, fonte, tok), int(tok["contexto"])
    pedidos = [dc.limpar(p) for p, _, _ in linhas[:MAX_AMOSTRA]]
    tam = _comprimentos(dic, pedidos) + 1
    if fora := int((tam > contexto).sum()):
        quer = int(np.ceil(tam.max() / 8) * 8)
        l.por(RUIM, f"{_qtd(fora, 'pedido é longo', 'pedidos são longos')} demais para a janela de contexto, e o fim é cortado.", **({"ajuste": {"contexto": quer}, "nome": f"Usar {quer} tokens"} if quer <= MAX_CONTEXTO else {"busca": linhas[int(tam.argmax())][0][:60], "nome": "Ver o mais longo"}))
    out = []
    for i in _espalhados(len(linhas)):
        p, u, _ = linhas[i]
        ids = dic.codificar(dc.limpar(p))
        out.append({"texto": p, "tokens": [*_tokens(dic, ids, dc.limpar(p)), [dc.SEPARA, True], [f"[{u}]", True]], "total": len(ids) + 2})
    return out


def _midia(modelos: Modelos, pid: str, fonte: No, l: _Lista) -> tuple[str, list[dict[str, Any]]]:
    d = aq.desempacotar(modelos.dep.dado(pid, fonte.params["arquivo"]).read_bytes())
    desc, seq = json.loads(str(d["desc"])), d["seq"]
    k, tipo = len(desc["livro"]), desc["tipo"]
    nomes = {"imagem": ("imagem", "imagens"), "som": ("som", "sons"), "video": ("vídeo", "vídeos")}[tipo]
    conta = sorted(zip(np.bincount(seq[:, 0] - k, minlength=len(desc["rotulos"])).tolist(), desc["rotulos"], strict=True))
    l.por(BOM, f"São {_qtd(len(seq), *nomes)} de {_qtd(len(conta), 'tipo', 'tipos')}.")
    if desc.get("ruins"):
        l.por(RUIM, f"{_qtd(desc['ruins'], 'arquivo não abriu e ficou', 'arquivos não abriram e ficaram')} de fora.")
    if len(conta) == 1:
        l.por(RUIM, "Há um tipo só, então não dá para pedir uma coisa ou outra. Separe os arquivos em pastas, uma por tipo.")
    if conta[0][0] < en.BOM_POR_TIPO:
        l.por(RUIM, f"{conta[0][1]} tem {_qtd(conta[0][0], 'exemplo', 'exemplos')}. O bom é ter {en.BOM_POR_TIPO} ou mais de cada tipo.", rotulo=conta[0][1], nome=f"Ver {conta[0][1]}")
    if conta[-1][0] > 5 * max(1, conta[0][0]):
        l.por(RUIM, f"{conta[-1][1]} tem {num(conta[-1][0], 0)} exemplos, muito mais que {conta[0][1]}. Ele vai aprender melhor o que mais viu.", rotulo=conta[0][1], nome=f"Ver {conta[0][1]}")
    iguais = len(seq) - len(np.unique(seq, axis=0))
    if _pct(iguais, len(seq)) >= 20:
        l.por(RUIM, f"{_pct(iguais, len(seq))}% dos exemplos são iguais a outro depois de virarem tokens. Ele tende a decorar.")
    nome = md.vocabulario(desc)
    amostras = [{"rotulo": desc["rotulos"][int(seq[i, 0]) - k], "mostra": md.mostrar(desc, seq[i, 1:].tolist()), "tokens": [[nome[int(q)], True] for q in seq[i, :24]], "total": int(seq.shape[1])} for i in _espalhados(len(seq))]
    return tipo, amostras


# ---------------------------------------------------------------- arquivos para preencher
def modelo(qual: str) -> tuple[str, bytes]:
    """O arquivo já vem com linhas de exemplo, no formato certo. A pessoa troca pelas dela."""
    e = en.POR_CHAVE.get(qual)
    if e is None:
        raise ErroArqueia("Não há um modelo de arquivo para este tipo de dado.")
    if e.k == "texto":
        return e.modelo, ("\n".join(e.bom) + "\n").encode()
    if e.colar:
        linhas = [[c.strip() for c in l.split(";")] for l in e.bom]
        return e.modelo, ("\ufeff" + "\n".join(";".join(l) for l in [list(e.colar), *linhas]) + "\n").encode()
    s = io.BytesIO()
    pastas = list(dict.fromkeys(b.split("/")[0] for b in e.bom))
    with zipfile.ZipFile(s, "w") as z:
        z.writestr("LEIA-ME.txt", f"{e.nome} para a Arqueia\n\n{e.dentro}\nTroque o nome das pastas pelos seus tipos e ponha os arquivos dentro delas.\nAceita: {', '.join(x for x in e.aceita if x != '.zip')}\nMínimo: {e.minimo}. Recomendado: {e.recomendado}.\nDepois, compacte tudo de novo em um .zip e traga para a Arqueia.\n")
        for p in pastas:
            z.writestr(f"{p}/", "")
    return e.modelo, s.getvalue()


__all__ = ["conferir", "modelo"]
