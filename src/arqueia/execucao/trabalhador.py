"""O processo que treina. Se ele cair, a interface continua, e o treino recomeça do último ponto guardado."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.pedacos import QUEBRA

GUARDAR_CADA_S = 15.0
_CONJUNTOS = ("m1", "m2", "melhor")


def preparar_corpus(cfg: dict[str, Any]) -> tuple[tr.Corpus, dict[str, Any] | None]:
    if cfg["fonte"] == "midia":
        d = aq.desempacotar(Path(cfg["arquivo"]).read_bytes())
        desc = json.loads(str(d["desc"]))
        a, b, c = md.dividir(d["seq"])
        return tr.Corpus(a, b, c, vocab=len(desc["livro"]) + len(desc["rotulos"]), fileiras=True), desc
    texto = Path(cfg["arquivo"]).read_text(encoding="utf-8")
    p = cfg["pedacos"]
    return tr.corpus_de_texto(texto, p["modo"], int(p["vocabulario"]), int(p["contexto"])), None


def guardar_ponto(destino: Path, m: ModeloTexto, e: tr.Estado, assinatura: str) -> None:
    arrays = {f"w|{k}": v for k, v in m.w.items()}
    for c in _CONJUNTOS:
        arrays |= {f"{c}|{k}": v for k, v in getattr(e, c).items()}
    meta = {"assinatura": assinatura, "passo": e.passo, "melhor_erro": e.melhor_erro, "melhor_passo": e.melhor_passo, "segundos": e.segundos, "curva_estudo": e.curva_estudo, "curva_prova": e.curva_prova, "escritos": e.escritos}
    arrays["meta"] = np.array(json.dumps(meta))
    aq.gravar(destino, aq.empacotar(arrays))


def ler_ponto(origem: Path) -> tuple[dict[str, np.ndarray], tr.Estado, str]:
    d = aq.desempacotar(origem.read_bytes())
    meta = json.loads(str(d.pop("meta")))
    partes: dict[str, dict[str, np.ndarray]] = {"w": {}, **{c: {} for c in _CONJUNTOS}}
    for k, v in d.items():
        c, nome = k.split("|", 1)
        partes[c][nome] = v
    ass = meta.pop("assinatura")
    return partes["w"], tr.Estado(**meta, **{c: partes[c] for c in _CONJUNTOS}), ass


def _amostra(c: tr.Corpus, desc: dict[str, Any] | None, m: ModeloTexto, separador: str) -> tuple[list[int], Any]:
    """Um começo fixo, tirado da prova de ajuste, para ver a escrita melhorar."""
    if desc:
        ini = [int(c.ajuste[0, 0])]
        return ini, lambda q: ini[1:] + q.escrever(ini, desc["tamanho"], 0.7, 5, proibidos=tuple(range(len(desc["livro"]), c.vocab)))
    assert c.dic
    linha = next((l for l in c.dic.juntar(c.ajuste[:4000].tolist()).split(QUEBRA) if len(l) > 20), "")
    comeco = linha.split(separador)[0] + separador if separador and separador in linha else linha[: max(12, len(linha) // 4)].rsplit(" ", 1)[0]
    ini = c.dic.codificar(comeco)[: m.contexto - 1] or [1]
    return ini, lambda q: c.dic.juntar(q.escrever(ini, 40, 0.6, 5, parar=c.dic.indice[QUEBRA]))  # type: ignore[union-attr]


def prova_pratica(m: ModeloTexto, c: tr.Corpus, separador: str) -> dict[str, Any] | None:
    """Dá só o começo de linhas que o modelo não estudou e confere se os dados do começo aparecem na resposta."""
    if not separador or not c.dic:
        return None
    import re

    certos, casos = 0, []
    linhas = dict.fromkeys(l for l in c.dic.juntar(c.ajuste.tolist()).split(QUEBRA) if separador in l)
    for l in list(linhas)[:24]:
        antes, certa = l.split(separador, 1)
        dados = [v for v in re.findall(r": ([^.:;]+)[.;]", antes) if v in certa]
        saiu = c.dic.juntar(m.escrever(c.dic.codificar(antes + separador), 60, 0, parar=c.dic.indice[QUEBRA]))
        ok = bool(dados) and all(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", saiu) for v in dados)
        certos += ok
        casos.append({"comeco": antes + separador, "escreveu": saiu, "certo": ok})
    return {"certos": certos, "total": len(casos), "casos": casos[:6]} if casos else None


def rodar(cfg: dict[str, Any], canal: Any, parar: Any) -> None:
    """``cfg``: arquivo, fonte, pedacos, pecas, params, assinatura, ponto e saida (caminhos)."""
    try:
        _rodar(cfg, canal, parar)
    except ErroArqueia as e:
        canal.send(("erro", {"mensagem": e.mensagem, "detalhe": e.detalhe}))
    except MemoryError:
        canal.send(("erro", {"mensagem": "Faltou memória para este modelo. Diminua os números por pedaço, o contexto ou os trechos por passo.", "detalhe": "MemoryError"}))
    except Exception as e:
        canal.send(("erro", {"mensagem": "O treino parou por um erro inesperado.", "detalhe": repr(e)}))
    finally:
        canal.close()


def _rodar(cfg: dict[str, Any], canal: Any, parar: Any) -> None:
    corpus, desc = preparar_corpus(cfg)
    par, contexto = cfg["params"], desc["tamanho"] if desc else int(cfg["pedacos"]["contexto"])
    ponto, estado, pesos = Path(cfg["ponto"]), tr.Estado(), None
    if ponto.is_file():
        w, e, ass = ler_ponto(ponto)
        if ass == cfg["assinatura"]:
            pesos, estado = w, e
    m = ModeloTexto(cfg["pecas"], corpus.vocab, contexto, int(par["semente"]), pesos)
    basico = tr.referencia(corpus, contexto)
    ini, escreve = _amostra(corpus, desc, m, cfg.get("separador", ""))
    canal.send(("inicio", {"parametros": m.parametros, "basico": basico, "passo": estado.passo, "curva_estudo": estado.curva_estudo, "curva_prova": estado.curva_prova, "escritos": estado.escritos, "comeco": None if desc else corpus.dic.juntar(ini), "midia": desc}))  # type: ignore[union-attr]
    guardou = enviou = time.monotonic()
    fila: list[Any] = []
    for tipo, dado in tr.treinar(m, corpus, int(par["passos"]), int(par["lote"]), par["taxa"] / 1000, int(par["semente"]), estado, parar.is_set, escreve):
        agora = time.monotonic()
        if tipo == "passo":
            fila.append([dado["passo"], dado["erro"]])
        else:
            canal.send((tipo, dado))
        if fila and (agora - enviou > 0.15 or tipo != "passo"):
            canal.send(("passos", {"pontos": fila, "segundos": estado.segundos}))
            fila, enviou = [], agora
        if agora - guardou > GUARDAR_CADA_S:
            guardar_ponto(ponto, m, estado, cfg["assinatura"])
            guardou = agora
        if tipo == "parou":
            guardar_ponto(ponto, m, estado, cfg["assinatura"])
            canal.send(("pausado", {"passo": estado.passo}))
            return
    _concluir(cfg, canal, m, corpus, desc, estado, basico)


def _concluir(cfg: dict[str, Any], canal: Any, m: ModeloTexto, c: tr.Corpus, desc: dict[str, Any] | None, e: tr.Estado, basico: tuple[float, float]) -> None:
    """Fica com o melhor ponto da prova de ajuste e só então faz a prova final."""
    for k, v in e.melhor.items():
        m.w[k][...] = v
    aj, fi = tr.medir(m, c.ajuste, c.fileiras), tr.medir(m, c.final, c.fileiras)
    medidas = {
        "acerto": 100 * aj.acerto, "erro": aj.erro, "final": 100 * fi.acerto, "basico": 100 * basico[1], "erro_basico": basico[0], "parametros": m.parametros, "segundos": round(e.segundos, 2),
        "melhor_passo": e.melhor_passo, "passos": e.passo, "pratica": prova_pratica(m, c, cfg.get("separador", "")), "pedacos": [int(c.estudo.size), int(c.ajuste.size), int(c.final.size)], "avisos": [c.aviso] if c.aviso else [],
    }
    modelo = {"pecas": cfg["pecas"], "vocab": c.vocab, "contexto": m.contexto, "dicionario": c.dic.guardar() if c.dic else None, "midia": desc, "curva_estudo": _ralear(e.curva_estudo), "curva_prova": e.curva_prova, "escritos": e.escritos}
    aq.gravar(Path(cfg["saida"]), aq.empacotar({**{f"w/{k}": v for k, v in m.w.items()}, "erros": aj.por_trecho, "ficha": np.array(json.dumps({"modelo": modelo, "medidas": medidas}))}))
    canal.send(("pronto", {}))


def _ralear(c: list[list[float]], maximo: int = 800) -> list[list[float]]:
    passo = max(1, len(c) // maximo)
    return [[p, round(v, 5)] for p, v in c[::passo]]
