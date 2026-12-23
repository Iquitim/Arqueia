"""O processo que treina. Se ele cair, a interface continua, e o treino recomeça do último ponto guardado."""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.midia import pedacos as md
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.amostragem import Amostragem
from arqueia.familias.texto.modelo import ModeloTexto, herdar, juntar, separar
from arqueia.familias.texto.pedacos import QUEBRA, Dicionario
from arqueia.familias.texto.receita import Receita

GUARDAR_CADA_S = 15.0
_CONJUNTOS = ("m1", "m2", "melhor")


class Preparo:
    """O que o treino precisa saber dos dados: os tokens e a descrição que acompanha cada tipo."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        self.midia: dict[str, Any] | None = None
        self.decisoes: dict[str, Any] | None = None
        self.partes: tuple[list[Any], ...] = ()
        self.instrucoes: list[it.Linha] = []
        self.novas: list[it.Linha] = []  # as que ele não estudou
        self.separador = cfg.get("separador", "")
        self.base, self.pesos, self.outros = _ler_base(cfg.get("base"))
        self._ler_dados(cfg)
        self.receita = Receita.de(cfg["params"])
        if (q := cfg["params"].get("omite")) is not None and not self.midia:
            self.corpus = replace(self.corpus, omite=q / 100)

    def _ler_dados(self, cfg: dict[str, Any]) -> None:
        p, arq = cfg["pedacos"], Path(cfg["arquivo"])
        if cfg["fonte"] == "midia":
            d = aq.desempacotar(arq.read_bytes())
            self.midia = json.loads(str(d["desc"]))
            if self.base and (self.base["midia"]["livro"], self.base["midia"]["rotulos"]) != (self.midia["livro"], self.midia["rotulos"]):
                raise ErroArqueia("Estes dados usam outras cores, sons ou tipos que os do modelo de partida, então os tokens não são os mesmos. Treine do zero.")
            a, b, c = md.dividir(d["seq"])
            self.corpus = tr.Corpus(a, b, c, vocab=len(self.midia["livro"]) + len(self.midia["rotulos"]), fileiras=True)
            self.contexto = int(self.midia["tamanho"])
            return
        self.contexto = int(p["contexto"])
        if cfg["fonte"] == "decisoes":
            self.corpus, self.decisoes, self.partes = dc.corpus(dc.linhas(Tabela.ler(arq)), p["modo"], int(p["vocabulario"]), self.contexto, self.base)
            return
        dic = Dicionario.ler(self.base["dicionario"]) if self.base else None
        texto, self.instrucoes = it.ler(arq)
        if self.instrucoes:
            fora = set(tr.dividir_texto(texto)[2].split("\n"))
            self.novas = [l for l in self.instrucoes if it.em_texto(l) in fora]
        self.corpus = tr.corpus_de_texto(texto, p["modo"], int(p["vocabulario"]), self.contexto, dic)


    def partida(self, pecas: list[dict[str, Any]], qual: int = 0) -> dict[str, np.ndarray] | None:
        """No fine-tuning, uma cópia dos pesos do modelo pronto. Do zero, nada: serão sorteados. ``qual``: a rede do comitê."""
        pesos = self.outros[qual - 1] if 0 < qual <= len(self.outros) else self.pesos
        return {k: v.copy() for k, v in herdar(self.base, pesos, pecas, self.corpus.vocab, self.contexto).items()} if self.base else None


def _ler_base(arq: str | None) -> tuple[dict[str, Any] | None, dict[str, np.ndarray], list[dict[str, np.ndarray]]]:
    if not arq:
        return None, {}, []
    d = aq.desempacotar(Path(arq).read_bytes())
    modelo = json.loads(str(d.pop("modelo")))
    pesos, *outros = separar(d)
    return modelo, pesos, outros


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


def _amostra(p: Preparo, m: ModeloTexto) -> tuple[list[int], Any]:
    """Um começo fixo, tirado da prova de ajuste, para ver o modelo melhorar."""
    c = p.corpus
    if desc := p.midia:
        ini = [int(c.ajuste[0, 0])]
        return ini, lambda q: ini[1:] + q.escrever(ini, desc["tamanho"], Amostragem(0.7), 5, proibidos=tuple(range(len(desc["livro"]), c.vocab)))
    dic = c.dic
    assert dic
    if d := p.decisoes:
        pedido = p.partes[1][0][0]

        def decide(q: ModeloTexto) -> str:
            r, x = dc.chances(q, dic, d, pedido)["opcoes"][0]
            return f"{r} ({100 * x:.0f}%)"

        return dc.codificar(dic, pedido, m.contexto, d["sep"]), decide
    sep = p.separador
    linha = next((l for l in dic.juntar(c.ajuste[:4000].tolist()).split(QUEBRA) if len(l) > 20), "")
    comeco = linha.split(sep)[0] + sep if sep and sep in linha else linha[: max(12, len(linha) // 4)].rsplit(" ", 1)[0]
    ini = dic.codificar(comeco)[: m.contexto - 1] or [1]
    return ini, lambda q: dic.juntar(q.escrever(ini, 40, Amostragem(0.6), 5, parar=dic.indice[QUEBRA]))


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
        saiu = c.dic.juntar(m.escrever(c.dic.codificar(antes + separador), 60, Amostragem(0), parar=c.dic.indice[QUEBRA]))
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
        canal.send(("erro", {"mensagem": "Faltou memória para este modelo. Diminua as dimensões do embedding, o contexto ou o tamanho do lote.", "detalhe": "MemoryError"}))
    except Exception as e:
        canal.send(("erro", {"mensagem": "O treino parou por um erro inesperado.", "detalhe": repr(e)}))
    finally:
        canal.close()


def _rodar(cfg: dict[str, Any], canal: Any, parar: Any) -> None:
    pr = Preparo(cfg)
    corpus, desc, contexto, par = pr.corpus, pr.midia, pr.contexto, cfg["params"]
    ponto, estado, pesos = Path(cfg["ponto"]), tr.Estado(), None
    if ponto.is_file():
        w, e, ass = ler_ponto(ponto)
        if ass == cfg["assinatura"]:
            pesos, estado = w, e
    if pesos is None:
        pesos = pr.partida(cfg["pecas"])
    m = ModeloTexto(cfg["pecas"], corpus.vocab, contexto, int(par["semente"]), pesos)
    basico = tr.referencia(corpus, contexto)
    ini, escreve = _amostra(pr, m)
    canal.send(("inicio", {"parametros": m.parametros, "basico": basico, "passo": estado.passo, "curva_estudo": estado.curva_estudo, "curva_prova": estado.curva_prova, "escritos": estado.escritos, "comeco": None if desc else corpus.dic.juntar(ini), "midia": desc}))  # type: ignore[union-attr]
    guardou = enviou = time.monotonic()
    fila: list[Any] = []
    for tipo, dado in tr.treinar(m, corpus, int(par["passos"]), int(par["lote"]), par["taxa"] / 1000, int(par["semente"]), estado, parar.is_set, escreve, pr.receita):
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
    try:
        _concluir(cfg, canal, m, pr, estado, basico, parar.is_set)
    except _Pausa:  # a primeira rede já está pronta no ponto guardado: ao voltar, só as outras recomeçam
        guardar_ponto(ponto, m, estado, cfg["assinatura"])
        canal.send(("pausado", {"passo": estado.passo}))


class _Pausa(Exception):
    """A pessoa pediu para parar enquanto o resto do comitê aprendia."""


def _concluir(cfg: dict[str, Any], canal: Any, m: ModeloTexto, pr: Preparo, e: tr.Estado, basico: tuple[float, float], parar: Any) -> None:
    """Fica com o melhor ponto da prova de ajuste e só então faz a prova final."""
    for k, v in e.melhor.items():
        m.w[k][...] = v
    c = pr.corpus
    aj, fi = tr.medir(m, c.ajuste, c), tr.medir(m, c.final, c)
    redes, passos = [m], [e.melhor_passo]
    if pr.decisoes:
        for i in range(1, dc.COMITE):
            q, x = _outra(cfg, pr, i, None, parar)
            redes.append(q)
            passos.append(x.melhor_passo)
        pr.decisoes["comite"] = dc.COMITE
    pratica = dc.prova(redes, c.dic, pr.decisoes, pr.partes[2]) if pr.decisoes and c.dic else prova_pratica(m, c, pr.separador)
    medidas = {
        "acerto": 100 * aj.acerto, "erro": aj.erro, "final": 100 * fi.acerto, "basico": 100 * basico[1], "erro_basico": basico[0], "parametros": m.parametros, "segundos": round(e.segundos, 2),
        "melhor_passo": e.melhor_passo, "passos": e.passo, "parou_cedo": e.passo < int(cfg["params"]["passos"]), "pratica": pratica, "decide": bool(pr.decisoes), "redes": len(redes), "instrucao": it.prova(m, c.dic, pr.novas) if c.dic and pr.novas else None, "pedacos": [int((q >= 0).sum()) for q in (c.estudo, c.ajuste, c.final)], "avisos": [c.aviso] if c.aviso else [],
    }
    if pr.decisoes:
        # Com a nota já dada, todas aprendem de novo, agora também com os pedidos da prova, até o mesmo passo. Nenhum exemplo fica sem uso.
        redes = [_outra(cfg, pr, i, p, parar)[0] if p else q for i, (q, p) in enumerate(zip(redes, passos, strict=True))]
    modelo = {"pecas": cfg["pecas"], "vocab": c.vocab, "contexto": m.contexto, "dicionario": c.dic.guardar() if c.dic else None, "midia": pr.midia, "decisoes": pr.decisoes, "instrucoes": it.resumir(pr.instrucoes), "curva_estudo": _ralear(e.curva_estudo), "curva_prova": e.curva_prova, "escritos": e.escritos}
    aq.gravar(Path(cfg["saida"]), aq.empacotar({**juntar(redes), "erros": aj.por_trecho, **_antes(pr, m), "ficha": np.array(json.dumps({"modelo": modelo, "medidas": medidas}))}))
    canal.send(("pronto", {}))


def _outra(cfg: dict[str, Any], pr: Preparo, qual: int, ate: int | None, parar: Any) -> tuple[ModeloTexto, tr.Estado]:
    """Uma rede do comitê, com a própria semente. Com ``ate``, estuda tudo e para nesse passo. Sem ele, fica com o melhor ponto da prova."""
    par, c, semente = cfg["params"], pr.corpus, int(cfg["params"]["semente"]) + 1000 * qual
    m, e, rec = ModeloTexto(cfg["pecas"], c.vocab, pr.contexto, semente, pr.partida(cfg["pecas"], qual)), tr.Estado(), pr.receita
    if ate:
        c, rec = replace(c, estudo=np.concatenate([c.estudo, c.ajuste, c.final])), replace(rec, paciencia=0)
    for _ in tr.treinar(m, c, int(par["passos"]), int(par["lote"]), par["taxa"] / 1000, semente, e, lambda: parar() or bool(ate) and e.passo >= ate, receita=rec):
        pass
    if parar():
        raise _Pausa
    if not ate:
        for k, v in e.melhor.items():
            m.w[k][...] = v
    return m, e


def _antes(pr: Preparo, m: ModeloTexto) -> dict[str, np.ndarray]:
    """No fine-tuning, os vetores de partida não vêm da semente. Ficam guardados para o Explorar mostrar o antes."""
    if not pr.base:
        return {}
    emb = next(p["id"] for p in pr.base["pecas"] if p["tipo"] == "embedding")
    return {"antes": pr.pesos[f"{emb}.tabela"].astype(np.float32)}


def _ralear(c: list[list[float]], maximo: int = 800) -> list[list[float]]:
    passo = max(1, len(c) // maximo)
    return [[p, round(v, 5)] for p, v in c[::passo]]
