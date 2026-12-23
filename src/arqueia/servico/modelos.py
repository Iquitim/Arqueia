"""Ensina, guarda e usa os modelos do canvas. É o único lugar que junta famílias, versões e treinos."""

from __future__ import annotations

import copy
import hashlib
import json
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

import numpy as np

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio.blocos import BLOCOS, METODOS_SERIE, METODOS_TABELA, TROCAM_CICLO
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia, NaoAchado
from arqueia.execucao.trabalhos import Fila, Trabalho
from arqueia.familias.serie import modelo as serie
from arqueia.familias.tabela import modelo as tabela
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto import modelo as mt
from arqueia.familias.texto.pedacos import Dicionario
from arqueia.familias.texto.treino import dividir_texto
from arqueia.servico import equipes, leitura

RAPIDAS = ("tabela", "serie")
RITMO = 8e9  # pesos × contexto × lote por segundo, até haver uma medição deste computador


class Cache:
    """Guarda os últimos usados. Descarta os mais antigos para não encher a memória."""

    def __init__(self, maximo: int) -> None:
        self.maximo, self.d, self.trava = maximo, OrderedDict(), threading.Lock()

    def pegar(self, k: Any, fazer: Any) -> Any:
        with self.trava:
            if k in self.d:
                self.d.move_to_end(k)
                return self.d[k]
        v = fazer()
        with self.trava:
            self.d[k] = v
            while len(self.d) > self.maximo:
                self.d.popitem(last=False)
        return v

    def esquecer(self, pid: str) -> None:
        with self.trava:
            for k in [k for k in self.d if k[0] == pid]:
                del self.d[k]


def achatar(estados: dict[str, dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    return {f"{i}/{k}": np.asarray(v) for i, e in estados.items() for k, v in e.items()}


def desachatar(pesos: dict[str, np.ndarray]) -> dict[str, dict[str, np.ndarray]]:
    out: dict[str, dict[str, np.ndarray]] = {}
    for k, v in pesos.items():
        if "/" in k:
            i, nome = k.split("/", 1)
            out.setdefault(i, {})[nome] = v
    return out


class Pronto:
    """Um modelo carregado, venha de uma versão ou de um rascunho."""

    def __init__(self, ficha: dict[str, Any], pesos: dict[str, np.ndarray]) -> None:
        self.ficha, self.fam, self.modelo = ficha, ficha["familia"], ficha["modelo"]
        self.prompt = ""
        self.erros, self.antes = pesos.pop("erros"), pesos.pop("antes", None)
        if self.fam == "texto":
            m = self.modelo
            self.redes = [mt.ModeloTexto(m["pecas"], m["vocab"], m["contexto"], pesos=w) for w in mt.separar(pesos)]
            self.rede = self.redes[0]  # a que o Explorar mostra; quem decide é o comitê inteiro
            self.dic = Dicionario.ler(m["dicionario"]) if m["dicionario"] else None
            self.midia, self.decisoes = m["midia"], m.get("decisoes")
            self.trava = threading.Lock()  # a ida guarda contas dentro da rede: um pedido por vez
        else:
            self.estados = desachatar(pesos)

    @property
    def nome(self) -> str:
        return self.ficha["nome"]

    def com_prompt(self, prompt: Any) -> Pronto:
        """O mesmo modelo, com o prompt de sistema do bloco. Os pesos e a trava são os mesmos."""
        q = copy.copy(self)
        q.prompt = "" if self.fam != "texto" or self.midia or self.decisoes else str(prompt or "")
        return q

    def entrada(self, texto: str) -> str:
        """O que o modelo lê de fato: a instrução e depois o texto."""
        return it.compor(self.prompt, texto)

    @property
    def semente(self) -> int:
        return int(self.ficha["params"].get("semente", 1))


class Modelos:
    def __init__(self, dep: Deposito, pontos: Path) -> None:
        self.dep, self.pontos, self.fila = dep, pontos, Fila()
        self.tabelas, self.prontos, self.contagens, self.fichas = Cache(12), Cache(10), Cache(60), Cache(200)
        self.rascunhos: dict[tuple[str, str], tuple[dict[str, Any], dict[str, np.ndarray]]] = {}
        self.ritmo = RITMO

    # ------------------------------------------------------------ dados
    def tabela(self, pid: str, no: No) -> Tabela:
        nome = no.params.get("arquivo")
        if not nome:
            raise ErroArqueia(f"{no.rotulo} ainda está sem dados. Clique no bloco e escolha um arquivo.")
        return self.tabelas.pegar((pid, nome), lambda: Tabela.ler(self.dep.dado(pid, nome)))

    def texto(self, pid: str, no: No) -> str:
        if not no.params.get("arquivo"):
            raise ErroArqueia(f"{no.rotulo} ainda está sem textos. Clique no bloco e escolha um arquivo.")
        return it.ler(self.dep.dado(pid, no.params["arquivo"]))[0]

    # ------------------------------------------------------------ ensinar
    def _receita(self, g: Grafo, cap: str) -> tuple[No, No, list[dict[str, Any]]]:
        pr = g.problemas(cap)
        if pr:
            raise ErroArqueia(pr[0]["texto"])
        fonte = g.fonte(cap)
        assert fonte is not None
        return g.no(cap), fonte, [{"id": p.id, "tipo": p.tipo, "params": p.params, "de": de} for p, de in g.pecas(cap)]

    def _ficha(self, g: Grafo, cap: str, fonte: No, **x: Any) -> dict[str, Any]:
        """O retrato do desenho no momento do treino, para poder voltar a ele."""
        c = g.no(cap)
        dentro = {n.id for n in g.filhos(cap)}
        chave = [fonte.ajustes, c.params.get("alvo"), c.params.get("tarefa")]
        if g.familia(cap) == "texto":  # tokens diferentes mudam a prova
            chave.append(next((p.params for p in g.filhos(cap) if p.tipo == "tokenizador"), None))
        return {
            "familia": g.familia(cap), "nome": c.rotulo, "assinatura": g.assinatura(cap), "params": c.params, "fonte": {"tipo": fonte.tipo, "params": fonte.params},
            "desenho": {"nos": [n.model_dump(exclude_none=True) for n in g.filhos(cap)], "fios": [f.model_dump() for f in g.fios if f.de in dentro]},
            "impressao": hashlib.sha256(json.dumps(chave, sort_keys=True).encode()).hexdigest()[:16], **x,
        }

    def _treinar_rapido(self, pid: str, fonte: No, pecas: list[dict[str, Any]], params: dict[str, Any]) -> Any:
        t = self.tabela(pid, fonte)
        return tabela.treinar(t, pecas, params) if fonte.tipo == "tabela" else serie.treinar(t, fonte.params, pecas, params)

    def calcular(self, pid: str, g: Grafo, cap: str) -> dict[str, Any]:
        """Modelos rápidos: aprende e deixa como rascunho. Só vira versão quando a pessoa salva."""
        fam, ass = g.familia(cap), g.assinatura(cap)
        if fam not in RAPIDAS:
            raise ErroArqueia("Este modelo precisa de um treino.")
        if (r := self.rascunhos.get((pid, cap))) and r[0]["assinatura"] == ass:
            return r[0]
        c, fonte, pecas = self._receita(g, cap)
        t0 = time.perf_counter()
        r = self._treinar_rapido(pid, fonte, pecas, c.params)
        ficha = self._ficha(g, cap, fonte, modelo=r.modelo, medidas=r.medidas, ms=round(1000 * (time.perf_counter() - t0)))
        ficha["leitura"] = leitura.ler(fam, r.medidas)
        self.rascunhos[pid, cap] = (ficha, {**achatar(r.estados), "erros": r.erros})
        return ficha

    def salvar(self, pid: str, g: Grafo, cap: str) -> int:
        if n := self.salva(pid, cap, g.assinatura(cap)):
            return n
        self.calcular(pid, g, cap)
        return self.dep.guardar_versao(pid, cap, *self.rascunhos[pid, cap])

    def testar_metodos(self, pid: str, g: Grafo, cap: str) -> list[dict[str, Any]]:
        """Troca só a peça que aprende e faz todos passarem pela mesma prova."""
        c, fonte, pecas = self._receita(g, cap)
        a, fam = g.aprendiz(cap), g.familia(cap)
        if a is None or fam not in RAPIDAS:
            raise ErroArqueia("O teste vale para modelos com uma só peça que aprende.")
        out, meus = [], None
        for t in METODOS_TABELA if fam == "tabela" else METODOS_SERIE:
            meu = t == a.tipo
            ps = [{**p, "tipo": t, "params": p["params"] if meu else BLOCOS[t].params} if p["id"] == a.id else p for p in pecas]
            if t in ("vizinhos", "rede", "linear") and not any(p["tipo"] == "escala" for p in ps):
                ps = _com_escala(ps, a.id)
            if fam == "serie" and not meu:
                ps = _acertar_ciclo(ps, a)
            try:
                r = self._treinar_rapido(pid, fonte, ps, c.params)
            except ErroArqueia as e:
                out.append({"tipo": t, "meu": meu, "falta": e.mensagem})
                continue
            meus = r.erros if meu else meus
            out.append({"tipo": t, "meu": meu, "erro": float(r.erros.mean()), "acerto": r.medidas.get("acerto"), "placar": leitura.placar(fam, r.medidas), "nivel": leitura.ler(fam, r.medidas)["nivel"], "_e": r.erros})
        for q in out:
            e = q.pop("_e", None)
            if e is not None and meus is not None and not q["meu"]:
                q["contra"] = leitura.comparar({"impressao": 0}, e, {"impressao": 0}, meus)
        return sorted(out, key=lambda q: q.get("erro", float("inf")))

    # ------------------------------------------------------------ treino de texto
    def custo(self, pid: str, g: Grafo, cap: str) -> dict[str, Any]:
        """Pesos de cada peça e tempo previsto, antes de treinar."""
        c, fonte, pecas = self._receita(g, cap)
        tok, base = pecas[0]["params"], self._base(pid, c)
        if base:
            self._tipo_de_base(base, fonte)
            m = base.modelo
            mt.herdar(m, base.rede.w, pecas, m["vocab"], m["contexto"] if fonte.tipo == "midia" else int(tok["contexto"]))
            vocab, contexto = m["vocab"], m["contexto"]
        elif fonte.tipo == "decisoes":
            contexto = int(tok["contexto"])
            dc.corpus(dc.linhas(self.tabela(pid, fonte)), tok["modo"], int(tok["vocabulario"]), contexto)  # recusa o que não dá para treinar
            vocab = len(self.dicionario(pid, fonte, tok).lista)
        elif fonte.tipo == "midia":
            d = json.loads(str(aq.desempacotar(self.dep.dado(pid, fonte.params["arquivo"]).read_bytes())["desc"]))
            vocab, contexto = len(d["livro"]) + len(d["rotulos"]), d["tamanho"]
        else:
            contexto = int(tok["contexto"])
            vocab = len(self.dicionario(pid, fonte, tok).lista)
        por = mt.contar(pecas, vocab, contexto)
        total = sum(por.values())
        passo = max(0.002, total * contexto * c.params["lote"] / self.ritmo)
        redes = dc.COMITE if fonte.tipo == "decisoes" else 1
        vezes = 2 * redes if redes > 1 else 1  # cada rede do comitê aprende duas vezes: para a prova e com tudo
        return {"pecas": por, "parametros": total, "redes": redes, "vocabulario": vocab, "contexto": contexto, "segundos": round(1.15 * passo * c.params["passos"] * vezes + 2, 1), "memoria_mb": round(total * 4 * 5 / 1e6 + 120)}

    def dicionario(self, pid: str, fonte: No, tok: dict[str, Any]) -> Dicionario:
        """O vocabulário que o treino montaria com estes dados."""
        modo, maximo = tok["modo"], int(tok["vocabulario"])

        def fazer() -> Dicionario:
            if fonte.tipo == "decisoes":
                partes = dc.dividir(dc.linhas(self.tabela(pid, fonte)))
                return dc.dicionario(partes[0], sorted({l[1] for p in partes for l in p}), modo, maximo)
            return Dicionario.aprender(dividir_texto(self.texto(pid, fonte))[0], modo, maximo)

        return self.contagens.pegar((pid, fonte.params["arquivo"], modo, maximo), fazer)

    def _base(self, pid: str, c: No) -> Pronto | None:
        """O modelo de onde o fine-tuning continua."""
        if c.params.get("partida") != "ajuste":
            return None
        b = c.params.get("base") or {}
        try:
            m = self.versao(pid, str(b.get("cap")), int(b.get("n") or 0))
        except NaoAchado as e:
            raise ErroArqueia("O modelo de partida deste fine-tuning não existe mais. Escolha outro em Continuar de.") from e
        if m.fam != "texto":
            raise ErroArqueia("Fine-tuning só vale entre SLMs.")
        return m

    def _tipo_de_base(self, base: Pronto, fonte: No) -> None:
        tem = "midia" if base.midia else "decisoes" if base.decisoes else "textos"
        if tem != fonte.tipo:
            raise ErroArqueia("O modelo de partida aprendeu com outro tipo de dado. Fine-tuning continua no mesmo tipo: textos com textos, imagens com imagens, decisões com decisões.")

    def _ponto(self, pid: str, cap: str, ass: str) -> Path:
        return self.pontos / f"{pid}-{cap}-{ass}.npz"

    def _apagar_pontos(self, pid: str, cap: str, menos: Path | None = None) -> None:
        for f in self.pontos.glob(f"{pid}-{cap}-*.npz"):
            if f != menos:
                f.unlink(missing_ok=True)

    def treinar(self, pid: str, g: Grafo, cap: str) -> None:
        if g.familia(cap) != "texto":
            raise ErroArqueia("Este modelo aprende na hora e não precisa de treino longo.")
        c, fonte, pecas = self._receita(g, cap)
        self.pontos.mkdir(parents=True, exist_ok=True)
        if self.fila.ativo((pid, cap)):
            raise ErroArqueia("Este modelo já está treinando.")
        ficha = self._ficha(g, cap, fonte)
        ponto = self._ponto(pid, cap, ficha["assinatura"])
        self.custo(pid, g, cap)  # confere o vocabulário e o fine-tuning antes de abrir outro processo
        self._apagar_pontos(pid, cap, ponto)
        partida = None
        if base := self._base(pid, c):
            partida = self.pontos / f"{pid}-{cap}-base.npz"
            aq.gravar(partida, aq.empacotar({**mt.juntar(base.redes), "modelo": np.array(json.dumps({k: base.modelo.get(k) for k in ("pecas", "vocab", "contexto", "dicionario", "midia", "decisoes")}))}))
        cfg = {"base": str(partida) if partida else None,
            "arquivo": str(self.dep.dado(pid, fonte.params["arquivo"])), "fonte": fonte.tipo, "pedacos": pecas[0]["params"], "pecas": pecas, "params": c.params, "separador": fonte.params.get("separador", ""),
            "assinatura": ficha["assinatura"], "ponto": str(ponto), "saida": str(self.pontos / f"{pid}-{cap}-pronto.npz"),
        }
        self.fila.por((pid, cap), Trabalho(cfg, lambda saida: self._guardar_texto(pid, cap, ficha, saida)))

    def _guardar_texto(self, pid: str, cap: str, ficha: dict[str, Any], saida: Path) -> int:
        d = aq.desempacotar(saida.read_bytes())
        r = json.loads(str(d.pop("ficha")))
        med = r["medidas"]
        self.medir_ritmo(med["parametros"] * r["modelo"]["contexto"] * ficha["params"]["lote"] * med["passos"], med["segundos"])
        ficha = {**ficha, **r, "ms": round(1000 * med["segundos"]), "leitura": leitura.ler("texto", med, r["modelo"]["curva_prova"])}
        return self.dep.guardar_versao(pid, cap, ficha, d)

    def medir_ritmo(self, trabalho: float, segundos: float) -> None:
        if segundos > 1:
            self.ritmo = max(1e8, trabalho / segundos)

    def andamento(self, pid: str, cap: str, ass: str, desde: int = 0) -> dict[str, Any] | None:
        t = self.fila.todos.get((pid, cap))
        if t and (self.fila.ativo((pid, cap)) or t.cfg["assinatura"] == ass):
            return t.ver(desde)
        if self._ponto(pid, cap, ass).is_file():
            return {"estado": "interrompido", "mensagem": "Há um treino guardado pela metade. Dá para continuar de onde parou.", "passo": 0, "total": 0, "curva_estudo": [], "curva_prova": [], "escritos": [], "assinatura": ass}
        return None

    def parar(self, pid: str, cap: str, descartar: bool) -> None:
        if (pid, cap) in self.fila.todos:
            self.fila.pausar((pid, cap), descartar)
        if descartar and not self.fila.ativo((pid, cap)):
            self._apagar_pontos(pid, cap)
            self.fila.todos.pop((pid, cap), None)

    # ------------------------------------------------------------ usar
    def ficha(self, pid: str, cap: str, n: int) -> dict[str, Any]:
        return self.fichas.pegar((pid, cap, int(n)), lambda: self.dep.versao(pid, cap, n))

    def salva(self, pid: str, cap: str, ass: str) -> int | None:
        """A versão que guarda exatamente este desenho, se houver."""
        return next((n for n in reversed(self.dep.numeros(pid, cap)) if self.ficha(pid, cap, n)["assinatura"] == ass), None)

    def apagar(self, pid: str, cap: str, n: int) -> None:
        self.dep.apagar_versao(pid, cap, n)
        for c in (self.fichas, self.prontos):
            c.d.pop((pid, cap, n), None)

    def situacao(self, pid: str, g: Grafo) -> dict[str, Any]:
        """O estado de cada modelo, para os selos do canvas."""
        usos, out = self.dep.ler(pid)["usos"], {}
        for c in g.nos:
            fam = c.bloco.familia
            if not fam:
                continue
            q: dict[str, Any] = {"familia": fam, "problemas": g.problemas(c.id)}
            out[c.id] = q
            if fam in ("agente", "equipe"):
                q["equipe"] = equipes.situacao(g, c.id, usos)
            if fam == "equipe":
                q["problemas"] = [{"no": a["no"], "texto": a["texto"]} for a in q["equipe"]["avisos"] if a["grave"]]
                continue
            if fam == "agente":
                q["nucleo"] = self._nucleo(pid, g, c.id, usos)
                continue
            ass, ns = g.assinatura(c.id) if not q["problemas"] else "", self.dep.numeros(pid, c.id)
            r = self.rascunhos.get((pid, c.id))
            q |= {"assinatura": ass, "versoes": len(ns), "uso": usos.get(c.id), "salva": self.salva(pid, c.id, ass)}
            q["rascunho"] = {k: r[0][k] for k in ("leitura", "medidas", "ms")} if r and r[0]["assinatura"] == ass else None
            if q["uso"] in ns:
                q["em_uso"] = {k: self.ficha(pid, c.id, q["uso"])[k] for k in ("leitura", "medidas", "n")}
            if q["salva"] and q["salva"] != q["uso"]:
                q["da_salva"] = {k: self.ficha(pid, c.id, q["salva"])[k] for k in ("leitura", "medidas", "n")}
            if fam == "texto" and (t := self.andamento(pid, c.id, ass, 10**9)):
                q["treino"] = {k: t.get(k) for k in ("estado", "passo", "total", "mensagem")}
        return out

    def _nucleo(self, pid: str, g: Grafo, cap: str, usos: dict[str, int]) -> dict[str, Any] | None:
        """Quem decide pelo agente, e o que está ligado mas ele ainda não aprendeu a usar."""
        n = g.nucleo(cap)
        if n is None:
            return None
        q: dict[str, Any] = {"no": n.id, "tipo": "llm" if n.tipo == "llm" else "slm", "pronto": n.tipo == "llm" or n.id in usos, "faltam": []}
        if q["tipo"] == "slm" and q["pronto"]:
            sabe = (self.ficha(pid, n.id, usos[n.id])["modelo"].get("decisoes") or {}).get("rotulos", [])
            q["faltam"] = [r for r in g.opcoes(cap) if r not in sabe]
        return q

    def versao(self, pid: str, cap: str, n: int) -> Pronto:
        return self.prontos.pegar((pid, cap, n), lambda: Pronto(self.ficha(pid, cap, n), self.dep.pesos(pid, cap, n)))

    def no_fluxo(self, pid: str, cap: str) -> Pronto:
        n = self.dep.ler(pid)["usos"].get(cap)
        if n is None:
            raise ErroArqueia("Este modelo ainda não aprendeu. Treine antes de usar.")
        return self.versao(pid, cap, n)

    def pegar(self, pid: str, cap: str, qual: str) -> Pronto:
        """``qual``: o número de uma versão, ``rascunho`` ou ``uso``."""
        if qual == "rascunho":
            r = self.rascunhos.get((pid, cap))
            if r is None:
                raise NaoAchado("O rascunho deste modelo não está mais na memória. Mude algo ou salve uma versão.")
            return Pronto(r[0], dict(r[1]))
        return self.no_fluxo(pid, cap) if qual == "uso" else self.versao(pid, cap, int(qual))

    def versoes(self, pid: str, cap: str) -> list[dict[str, Any]]:
        """Da mais nova para a mais antiga, cada uma comparada com a que está em uso."""
        ns, uso, out = self.dep.numeros(pid, cap), self.dep.ler(pid)["usos"].get(cap), []
        base = self.versao(pid, cap, uso) if uso in ns else None
        for i, n in enumerate(ns):
            f = self.ficha(pid, cap, n)
            antes = self.ficha(pid, cap, ns[i - 1]) if i else None
            q = {k: f[k] for k in ("n", "criado", "assinatura", "medidas", "leitura", "ms", "nome")} | {"uso": n == uso, "mudou": _diferenca(antes, f)}
            if base and n != uso:
                p = self.versao(pid, cap, n)
                q["contra"] = leitura.comparar(p.ficha, p.erros, base.ficha, base.erros)
            out.append(q)
        return out[::-1]

    def comparar(self, pid: str, cap: str, a: int, b: int) -> dict[str, Any]:
        """Duas versões lado a lado: receita, desenho, curvas e notas. ``contra``: a segunda diante da primeira, caso a caso."""
        x, y = self.versao(pid, cap, a), self.versao(pid, cap, b)
        if x.fam != "texto":
            raise ErroArqueia("A comparação de receitas vale para SLMs.")
        receita = []
        ps = [{**BLOCOS["cap_texto"].params, **m.ficha["params"]} for m in (x, y)]
        for c in BLOCOS["cap_texto"].campos:
            if c.k in ("partida", "base"):
                continue
            va, vb = ps[0].get(c.k), ps[1].get(c.k)
            receita.append({"k": c.k, "nome": c.nome, "a": va, "b": vb, "mudou": va != vb})
        lado = [{**{k: m.ficha[k] for k in ("n", "medidas", "leitura", "criado")}, "curva_estudo": m.modelo["curva_estudo"], "curva_prova": m.modelo["curva_prova"], "pecas": [[p["tipo"], p["params"]] for p in m.modelo["pecas"]]} for m in (x, y)]
        return {"a": lado[0], "b": lado[1], "receita": receita, "desenho": _pecas_diferentes(x.ficha, y.ficha), "mesma_prova": x.ficha["impressao"] == y.ficha["impressao"], "contra": leitura.comparar(y.ficha, y.erros, x.ficha, x.erros)}

    def rascunhar(self, pid: str, g: Grafo, cap: str, nos: list[No], fios: list[Fio]) -> dict[str, Any]:
        """Confere um desenho que ainda não está no canvas: problemas, parâmetros, tempo e o que muda. Não grava nada."""
        if g.familia(cap) != "texto":
            raise ErroArqueia("Só dá para personalizar o desenho de um SLM.")
        velhos, dentro = g.filhos(cap), {n.id for n in g.filhos(cap)}
        ids = {n.id for n in nos}
        if ids & ({n.id for n in g.nos} - dentro):
            raise ErroArqueia("O rascunho usa o nome de um bloco que está fora do modelo.")
        novo = Grafo(nos=[*(n for n in g.nos if n.id not in dentro), *(n.model_copy(update={"pai": cap}) for n in nos)], fios=[*(f for f in g.fios if f.de not in dentro and f.para not in dentro), *(f for f in fios if f.de in ids and f.para in ids)]).conferir_forma()
        for n in novo.filhos(cap):
            if n.bloco.em != "texto":
                raise ErroArqueia(f"{n.bloco.nome} não é uma peça de SLM.")
            for c in n.bloco.campos:
                v = n.params.get(c.k)
                if c.tipo == "faixa" and not (isinstance(v, int | float) and c.min <= v <= c.max) or c.tipo == "escolha" and v not in dict(c.opcoes):
                    raise ErroArqueia(f"{n.bloco.nome}: {c.nome.lower()} aceita {f'de {c.min:g} a {c.max:g}' if c.tipo == 'faixa' else ', '.join(r for _, r in c.opcoes)}.")
        antes = {"desenho": {"nos": [n.model_dump() for n in velhos]}}
        out: dict[str, Any] = {"problemas": novo.problemas(cap), "diferencas": _pecas_diferentes(antes, {"desenho": {"nos": [n.model_dump() for n in novo.filhos(cap)]}}), "igual": False, "salva": None, "custo": None, "antes": None}
        if not g.problemas(cap):
            out["antes"] = self.custo(pid, g, cap)
        if not out["problemas"]:
            ass = novo.assinatura(cap)
            out |= {"custo": self.custo(pid, novo, cap), "igual": ass == g.assinatura(cap), "salva": self.salva(pid, cap, ass)}
        return out

    def esquecer(self, pid: str) -> None:
        for k in [k for k in self.fila.algum() if k[0] == pid]:
            self.fila.pausar(k, descartar=True)
        for c in (self.tabelas, self.prontos, self.contagens, self.fichas):
            c.esquecer(pid)
        for k in [k for k in self.rascunhos if k[0] == pid]:
            del self.rascunhos[k]
        for f in self.pontos.glob(f"{pid}-*.npz"):
            if not any(k[0] == pid for k in self.fila.algum()):
                f.unlink(missing_ok=True)


def _com_escala(ps: list[dict[str, Any]], alvo: str) -> list[dict[str, Any]]:
    out = []
    for p in ps:
        if p["id"] == alvo:
            out.append({"id": "_escala", "tipo": "escala", "params": {}, "de": p["de"]})
            p = {**p, "de": ["_escala"]}
        out.append(p)
    return out


def _acertar_ciclo(ps: list[dict[str, Any]], a: No) -> list[dict[str, Any]]:
    """Quem já cuida do ciclo dispensa a peça Ciclo, e quem não cuida a recebe. Assim todos sabem o mesmo sobre a série."""
    ps = [dict(p) for p in ps]
    eu = next(p for p in ps if p["id"] == a.id)
    c = next((p for p in ps if p["tipo"] == "ciclo"), None)
    dias = c["params"]["dias"] if c else a.params.get("dias") if a.tipo in TROCAM_CICLO else None
    if eu["tipo"] in TROCAM_CICLO:
        if c:
            ps.remove(c)
            for p in ps:
                p["de"] = [c["de"][0] if d == c["id"] else d for d in p["de"]]
        if dias:
            eu["params"] = {**eu["params"], "dias": dias}
    elif dias and dias > 1 and not c:
        ps.insert(ps.index(eu), {"id": "_ciclo", "tipo": "ciclo", "params": {"dias": dias}, "de": eu["de"]})
        eu["de"] = ["_ciclo"]
    return ps


def _valor(v: Any) -> str:
    return "ligado" if v is True else "desligado" if v is False else "vazio" if v in (None, "", []) else ", ".join(map(str, v)) if isinstance(v, list) else str(v)


def _pecas_diferentes(a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    x, y = ({n["id"]: n for n in q["desenho"]["nos"]} for q in (a, b))
    l = []
    for i, n in y.items():
        nome = BLOCOS[n["tipo"]].nome
        if i not in x:
            l.append(f"+ {nome}")
        elif x[i]["tipo"] != n["tipo"]:
            l.append(f"{BLOCOS[x[i]['tipo']].nome} → {nome}")
        else:
            l += _campos(n["tipo"], x[i]["params"], n["params"])
    return l + [f"− {BLOCOS[n['tipo']].nome}" for i, n in x.items() if i not in y]


def _diferenca(a: dict[str, Any] | None, b: dict[str, Any]) -> str:
    """O que mudou desde a versão anterior, em palavras."""
    if a is None:
        return "primeira versão"
    if a["assinatura"] == b["assinatura"]:
        return "mesmo desenho"
    l = _pecas_diferentes(a, b)
    l += _campos(f"cap_{b['familia']}", a["params"], b["params"])
    if a["fonte"] != b["fonte"]:
        l.append("outros dados")
    if not l:
        return "ligações diferentes"
    return ", ".join(l[:3]) + (f" e mais {len(l) - 3}" if len(l) > 3 else "")


def _campos(tipo: str, a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    bl = BLOCOS[tipo]
    a, b, out = {**bl.params, **a}, {**bl.params, **b}, []  # versões antigas não tinham todos os ajustes
    for c in bl.campos:
        if a.get(c.k) != b.get(c.k):
            op = dict(c.opcoes)
            va, vb = (op.get(q.get(c.k), _valor(q.get(c.k))) for q in (a, b))
            out.append(f"{bl.nome}: {c.nome.lower()} {va} → {vb}")
    return out
