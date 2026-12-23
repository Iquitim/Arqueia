"""O que o serviço oferece: cada modelo, agente, equipe ou LLM escolhido, com nome, entrada e saída."""

from __future__ import annotations

import json
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from arqueia.agente import llm
from arqueia.agente.voz import Visita
from arqueia.dominio.grafo import Grafo, No
from arqueia.erros import ErroArqueia
from arqueia.exportar.ficha import para_que
from arqueia.exportar.pacote import nome_ollama
from arqueia.familias.midia import pedacos as md
from arqueia.familias.serie.metodos import futuro
from arqueia.familias.tabela import prever as pv
from arqueia.familias.tabela.explicar import tipico
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import instrucoes as it
from arqueia.familias.texto.amostragem import Amostragem
from arqueia.servico.laboratorio import Laboratorio
from arqueia.servico.modelos import Pronto

MAX_CASOS, MAX_LETRAS = 10_000, 20_000
CONVERSAM = ("agente", "equipe")
ESCREVEM = ("slm", "llm", *CONVERSAM)
NOMES = {"tabela": "Modelo de tabela", "serie": "Previsão", "slm": "SLM que escreve", "decide": "SLM que decide", "midia": "SLM que cria", "llm": "LLM aberto", "agente": "Agente", "equipe": "Equipe"}
TIPOS_DE_NO = {"cap_tabela": "tabela", "cap_serie": "serie", "cap_agente": "agente", "cap_equipe": "equipe", "llm": "llm"}


@dataclass
class Oferta:
    pid: str
    no: str
    nome: str  # como os programas a chamam
    titulo: str
    tipo: str
    como: str
    esquema: dict[str, Any] = field(default_factory=dict)
    impede: str = ""
    exemplo: dict[str, Any] = field(default_factory=dict)  # um pedido que funciona, para a tela montar os trechos

    def ver(self) -> dict[str, Any]:
        return {"pid": self.pid, "no": self.no, "nome": self.nome, "titulo": self.titulo, "tipo": self.tipo, "tipo_nome": NOMES[self.tipo], "como": self.como, "impede": self.impede, "exemplo": self.exemplo or _exemplo(self.esquema)}


def _exemplo(esquema: dict[str, Any]) -> dict[str, Any]:
    pronto = {"texto": "Era uma vez", "pedido": "O que você pode fazer?", "quantos": 5}
    campos = esquema.get("properties", {})
    pede = esquema.get("required") or list(campos)
    return {k: campos[k]["enum"][0] if "enum" in campos[k] else pronto.get(k, "") for k in pede}


def _objeto(campos: dict[str, Any], pede: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": campos, "required": pede, "additionalProperties": False}


def _texto(diz: str) -> dict[str, Any]:
    return {"type": "string", "description": diz, "maxLength": MAX_LETRAS}


def _coluna(p: dict[str, Any]) -> dict[str, Any]:
    if p["tipo"] == "numero":
        return {"type": ["number", "null"], "description": f"No estudo, foi de {p['min']:g} a {p['max']:g}. Vazio usa {p['meio']:g}."}
    return {"type": ["string", "null"], "description": f"Um destes: {', '.join(map(str, p['valores'][:30]))}. Outro valor conta como desconhecido."}


def _do_modelo(m: Pronto) -> tuple[str, str, dict[str, Any]]:
    mo, como = m.modelo, para_que(m.ficha)
    if m.fam == "tabela":
        return "tabela", como, _objeto({p["coluna"]: _coluna(p) for p in mo["preparo"]}, [])
    if m.fam == "serie":
        return "serie", como, _objeto({"quantos": {"type": "integer", "minimum": 1, "maximum": 60, "description": f"Quantos períodos à frente. Sem dizer, {mo['horizonte']}."}}, [])
    if mo.get("decisoes"):
        return "decide", como, _objeto({"pedido": _texto("O pedido, como a pessoa escreveu.")}, ["pedido"])
    if mo.get("midia"):
        return "midia", como, _objeto({"tipo": {"type": "string", "enum": list(mo["midia"]["rotulos"])}, "semente": {"type": "integer", "description": "O mesmo número cria o mesmo item."}}, ["tipo"])
    return "slm", como, _objeto({"texto": _texto("O começo que ele vai continuar."), "instrucao": _texto("Prompt de sistema. Só vale se ele foi treinado com instruções."), "quantos": {"type": "integer", "minimum": 1, "maximum": 400}, "temperatura": {"type": "number", "minimum": 0, "maximum": 3}}, ["texto"])


class Ofertas:
    def __init__(self, lab: Laboratorio) -> None:
        self.lab = lab

    # ------------------------------------------------------------ montar
    def de(self, pid: str, g: Grafo, n: No) -> Oferta | None:
        """``None`` quando este bloco não tem como atender."""
        titulo = n.rotulo
        if n.tipo not in TIPOS_DE_NO and n.tipo != "cap_texto":
            return None
        try:
            if n.tipo in ("cap_agente", "cap_equipe"):
                self.lab.agente.conferir(pid, g, n.id)
                f = " ".join(str(n.params.get(k) or "").strip() for k in ("funcao", "quando")).strip()
                return Oferta(pid, n.id, "", titulo, TIPOS_DE_NO[n.tipo], f or f"{'Uma equipe de agentes' if n.tipo == 'cap_equipe' else 'Um agente'} que responde com o que tem ligado a si.", _objeto({"pedido": _texto("O que você quer saber ou pedir.")}, ["pedido"]))
            if n.tipo == "llm":
                ref = str(n.params["modelo"]).strip()
                if not ref:
                    raise ErroArqueia("Escolha um modelo neste bloco.")
                nome = self.lab.abertos.nome(ref) if self.lab.abertos.e_aberto(ref) else ref
                return Oferta(pid, n.id, "", titulo, "llm", f"Conversa usando {nome}.", _objeto({"texto": _texto("O que dizer a ele.")}, ["texto"]))
            m = self.lab.modelos.no_fluxo(pid, n.id)
            tipo, como, esq = _do_modelo(m)
            ex = tipico(m.modelo["preparo"]) if tipo == "tabela" else {}
            return Oferta(pid, n.id, "", titulo, tipo, como, esq, exemplo=ex)
        except ErroArqueia as e:
            return Oferta(pid, n.id, "", titulo, TIPOS_DE_NO.get(n.tipo, "slm"), "", impede=e.mensagem)

    def do_projeto(self, pid: str) -> list[Oferta]:
        g = self.lab.grafo(pid)
        return self._nomear([o for n in g.nos if not n.pai and (o := self.de(pid, g, n))])

    def escolhidas(self, escolhas: list[dict[str, str]]) -> list[Oferta]:
        out, grafos = [], {}
        for e in escolhas:
            try:
                g = grafos.setdefault(e["pid"], None) or self.lab.grafo(e["pid"])
                grafos[e["pid"]] = g
                o = self.de(e["pid"], g, g.no(e["no"]))
            except (ErroArqueia, StopIteration, KeyError):  # o projeto ou o bloco não existe mais
                continue
            if o:
                out.append(o)
        return self._nomear(out)

    @staticmethod
    def _nomear(l: list[Oferta]) -> list[Oferta]:
        vistos: dict[str, int] = {}
        for o in l:
            base = nome_ollama(o.titulo)
            vistos[base] = vistos.get(base, 0) + 1
            o.nome = base if vistos[base] == 1 else f"{base}-{vistos[base]}"
        return l

    # ------------------------------------------------------------ usar
    def usar(self, o: Oferta, args: dict[str, Any], quem: str, visitas: Visitas) -> dict[str, Any]:
        if o.impede:
            raise ErroArqueia(o.impede)
        sobra = set(args) - set(o.esquema["properties"])
        if sobra:
            raise ErroArqueia(f"Não conheço {', '.join(sorted(map(str, sobra)))}. Os campos são: {', '.join(o.esquema['properties'])}.")
        if falta := [k for k in o.esquema["required"] if not str(args.get(k) or "").strip()]:
            raise ErroArqueia(f"Falta {', '.join(falta)}.")
        if o.tipo in CONVERSAM:
            return {"resposta": self.perguntar(o, str(args["pedido"]), visitas.nova(o, quem))}
        if o.tipo == "llm":
            r = self.falar_llm(o, [{"role": "user", "content": str(args["texto"])[:MAX_LETRAS]}], None)
            return {"texto": r.texto}
        m = self.lab.modelos.no_fluxo(o.pid, o.no)
        por: dict[str, Callable[[Pronto, dict[str, Any]], dict[str, Any]]] = {"tabela": lambda m, a: self.casos(m, [a])[0], "serie": _serie, "decide": _decide, "midia": _midia, "slm": self._escreve(o)}
        return por[o.tipo](m, args)

    @staticmethod
    def casos(m: Pronto, casos: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not casos or len(casos) > MAX_CASOS:
            raise ErroArqueia(f"Mande de 1 a {MAX_CASOS} casos por vez.")
        numeros = [p["coluna"] for p in m.modelo["preparo"] if p["tipo"] == "numero"]
        limpos = []
        for c in casos:
            c = dict(c)
            for k in numeros:
                if c.get(k) in (None, ""):
                    c[k] = None
                    continue
                try:
                    c[k] = float(c[k])
                except (TypeError, ValueError) as e:
                    raise ErroArqueia(f"{k} precisa ser um número, com ponto nas casas decimais.") from e
            limpos.append(c)
        rs, ch = pv.prever(m.modelo, m.estados, limpos)
        if ch is None:
            return [{"resposta": float(r)} for r in rs]
        return [{"resposta": str(r), "chances": {str(k): round(float(v), 6) for k, v in zip(m.modelo["classes"], q, strict=True)}} for r, q in zip(rs, ch, strict=True)]

    def prompt(self, o: Oferta) -> str:
        return str(self.lab.grafo(o.pid).no(o.no).params.get("prompt", ""))

    def _escreve(self, o: Oferta) -> Callable[[Pronto, dict[str, Any]], dict[str, Any]]:
        def f(m: Pronto, a: dict[str, Any]) -> dict[str, Any]:
            t, _ = self.escrever(m, str(a["texto"]), self.prompt(o) if a.get("instrucao") is None else str(a["instrucao"]), _entre(a.get("quantos"), 60, 1, 400), _entre(a.get("temperatura"), 0.7, 0, 3))
            return {"texto": t}

        return f

    @staticmethod
    def escrever(m: Pronto, texto: str, instrucao: str, quantos: float, temperatura: float, semente: int | None = None) -> tuple[str, tuple[int, int]]:
        """O que vem depois de ``texto``, e os tokens lidos e escritos."""
        assert m.dic
        dele, ids = m.dic.codificar(texto), m.dic.codificar(it.compor(instrucao, texto))
        if not dele:
            raise ErroArqueia("Escreva ao menos uma palavra.")
        with m.trava:
            saiu = m.rede.escrever(ids, int(quantos), Amostragem(temperatura, 0, 1.0), secrets.randbelow(2**31) if semente is None else semente, parar=m.dic.indice.get("\n"))
        antes = m.dic.juntar(dele)
        return m.dic.juntar(dele + saiu)[len(antes) :], (len(ids), len(saiu))

    # ------------------------------------------------------------ quem conversa
    def perguntar(self, o: Oferta, texto: str, c: Visita) -> str:
        r = self.lab.agente.atender(c, self.lab.grafo(o.pid), texto)
        if r.get("erro"):
            raise ErroArqueia(str(r["texto"]))
        opcoes = r.get("sugere") or []
        return str(r["texto"]) + (f"\nOpções: {', '.join(opcoes)}." if opcoes else "")

    def falar_llm(self, o: Oferta, falas: list[dict[str, Any]], tools: list[dict[str, Any]] | None) -> llm.Resposta:
        n = self.lab.grafo(o.pid).no(o.no)
        ref, ab = str(n.params["modelo"]).strip(), self.lab.abertos
        if not ab.e_aberto(ref):
            return llm.pedir_ollama(ref, falas, tools or [], bool(n.params.get("pensar")))
        with self.lab.agente.fila:  # o mesmo motor das conversas da tela: um por vez
            r = llm.pedir_aberto(ab, ref, falas, tools or [], ab.adaptador(str(n.params.get("ajuste") or ""), ref), bool(n.params.get("pensar")), lambda: False)
        if r is None:
            raise ErroArqueia("A resposta foi interrompida.")
        return r


class Visitas:
    """As conversas de fora que estão vivas. Uma por contexto do A2A; os outros protocolos trazem a conversa inteira a cada pedido."""

    MAXIMO = 60

    def __init__(self) -> None:
        self.todas: dict[str, Visita] = {}

    def nova(self, o: Oferta, quem: str, contexto: str = "") -> Visita:
        contexto = contexto or secrets.token_hex(8)
        k = f"{o.pid}/{o.no}/{contexto}"
        if k not in self.todas:
            for velha in [q for q, c in self.todas.items() if c.estado == "livre"][: max(0, len(self.todas) - self.MAXIMO + 1)]:
                del self.todas[velha]
            self.todas[k] = Visita(o.pid, o.no, quem)
        return self.todas[k]

    def pedidos(self) -> list[dict[str, Any]]:
        """As permissões que esperam a pessoa (RF-1026)."""
        return [{**c.pedido, "conversa": k, "quem": c.quem} for k, c in list(self.todas.items()) if c.pedido]

    def decidir(self, conversa: str, pedido: str, sim: bool) -> None:
        c = self.todas.get(conversa)
        if c is None or not c.pedido or c.pedido["id"] != pedido:
            raise ErroArqueia("Este pedido de permissão já passou.")
        c.volta = (sim, False)
        c.resposta.set()

    def parar(self) -> None:
        for c in list(self.todas.values()):
            c.cancelada = True
            c.resposta.set()
        self.todas.clear()


def _entre(v: Any, padrao: float, a: float, z: float) -> float:
    try:
        x = padrao if v is None else float(v)
    except (TypeError, ValueError) as e:
        raise ErroArqueia("Um dos ajustes não é um número.") from e
    if not a <= x <= z:
        raise ErroArqueia(f"Um dos ajustes está fora da faixa de {a:g} a {z:g}.")
    return x


def _serie(m: Pronto, a: dict[str, Any]) -> dict[str, Any]:
    h = int(_entre(a.get("quantos"), m.modelo["horizonte"], 1, 60))
    v = futuro(m.modelo["pecas"], np.array(m.modelo["y"]), m.estados, h, m.modelo.get("x"))
    nomes = m.modelo.get("nomes_frente") or []
    return {"previsoes": [{"periodo": nomes[i] if i < len(nomes) else f"+{i + 1}", "valor": float(x)} for i, x in enumerate(v)]}


def _decide(m: Pronto, a: dict[str, Any]) -> dict[str, Any]:
    assert m.dic
    with m.trava:
        r = dc.chances(m.redes, m.dic, m.decisoes, str(a["pedido"]))
    return {"resposta": r["opcoes"][0][0], "chances": {o: round(float(c), 6) for o, c in r["opcoes"]}}


def _midia(m: Pronto, a: dict[str, Any]) -> dict[str, Any]:
    d = m.midia
    if a["tipo"] not in d["rotulos"]:
        raise ErroArqueia(f"Os tipos são: {', '.join(d['rotulos'])}.")
    k = len(d["livro"])
    semente = int(_entre(a.get("semente"), secrets.randbelow(2**31), 0, 2**31 - 1))
    with m.trava:
        ids = m.rede.escrever([k + d["rotulos"].index(a["tipo"])], d["tamanho"], Amostragem(0.7, 0, 1.0), semente, proibidos=tuple(range(k, m.modelo["vocab"])))
    return {"semente": semente, **json.loads(json.dumps(md.mostrar(d, ids)))}
