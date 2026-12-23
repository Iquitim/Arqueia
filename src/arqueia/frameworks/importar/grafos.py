"""Um grafo montado nó a nó, com ``add_node``, ``add_edge`` e parecidos, lido como caminhos entre agentes."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING, Any

from arqueia.frameworks.importar.agentes import bonito
from arqueia.frameworks.importar.codigo import solto
from arqueia.frameworks.importar.lido import FIM, INICIO, AgenteLido, Caminho, Parte, Trecho
from arqueia.frameworks.importar.valores import Chamada, De, Def, NaoSei

if TYPE_CHECKING:
    from arqueia.frameworks.importar.equipes import Equipes

FINS = ("__end__", "END")
COMECOS = ("__start__", "START")
VOLTAS = 3


class Montagem:
    def __init__(self, eq: Equipes, c: Chamada, fundo: int) -> None:
        self.eq, self.l, self.c, self.fundo = eq, eq.l, c, fundo
        self.partes: dict[str, Parte | None] = {}  # nó → o que ele é; ``None``: código comum
        self.fios: list[tuple[str, str, dict[str, str] | None, int | None]] = []
        self.trechos: dict[str, Trecho] = {}
        self.faltou: list[str] = []
        self.caixas: dict[str, list[Any]] = {}  # nós que só executam ferramentas
        self.fim_dito: list[str] = []
        self._ler()

    def _ler(self) -> None:
        args = self.l.args(self.c)
        for n in ("start_executor",):
            if n in args:
                self._fio(INICIO, self.nome(self.l.valor(args[n], self.c.escopo)))
        ms = self.eq._metodos(self.c)
        for m, q in ms:  # os nós primeiro: um fio pode citar um nó escrito depois dele
            if m in ("add_node", "add_component", "add_sequence"):
                self._no(m, q)
        for m, q in ms:
            if f := getattr(self, f"_m_{m}", None):
                f(q, [self.l.valor(x, q.escopo) for x in q.no.args], {k.arg: self.l.valor(k.value, q.escopo) for k in q.no.keywords if k.arg})

    # -------------------------------------------------------- nós
    def _no(self, m: str, q: Chamada) -> None:
        vs = [self.l.valor(x, q.escopo) for x in q.no.args]
        ks = {k.arg: self.l.valor(k.value, q.escopo) for k in q.no.keywords if k.arg}
        if m == "add_sequence":
            nomes = [self.por(None, v) for v in (vs[0] if vs and isinstance(vs[0], list) else [])]
            for a, b in zip(nomes, nomes[1:], strict=False):
                self._fio(a, b)
            return
        vs += [ks[k] for k in ("node", "executor", "action", "instance") if k in ks]
        nome = next((v for v in [*vs, ks.get("name"), ks.get("node_id")] if isinstance(v, str)), None)
        coisa = next((v for v in vs if not isinstance(v, str)), None)
        n = self.por(nome, coisa)
        if isinstance(d := ks.get("destinations"), (list, dict)):
            self._saidas(n, [str(x) for x in d], q, None)

    def por(self, nome: str | None, v: Any) -> str:
        """Acrescenta um nó e devolve o nome dele."""
        v = self.l.abre(v)
        n = nome or self._chama(v)
        if n in self.partes or n in (INICIO, FIM):
            return n
        if self._de_ferramentas(v):
            assert isinstance(v, Chamada)
            self.caixas[n] = self.l.itens(self.l.valor(v.no.args[0], v.escopo)) if v.no.args else []
        p = self.eq.parte(v, self.fundo + 1)
        if p is None and isinstance(v, Def) and n not in self.caixas:
            p = self._agente_no_codigo(n, v)
        self.partes[n] = p
        if p is None and n not in self.caixas and (t := self.eq.codigo(v)):
            self.trechos[n] = t
        if isinstance(v, Def):
            self._comandos(n, v)
        return n

    def _chama(self, v: Any) -> str:
        if a := self.l.quem(v):
            return f"agente {a.chave}"
        if isinstance(v, Def):
            return v.nome or f"passo {id(v.no)}"
        return f"passo {id(getattr(v, 'no', v))}"

    def _de_ferramentas(self, v: Any) -> bool:
        return isinstance(v, Chamada) and isinstance(v.func, De) and v.func.nome.split(".")[-1] in ("ToolNode", "ToolInvoker", "BasicToolNode")

    def _agente_no_codigo(self, nome: str, d: Def) -> Parte | None:
        """Uma função que fala direto com o LLM é, na prática, um agente sem nome."""
        e = d.escopo.mod.escopos.get(d.no)
        if e is None or isinstance(d.no, ast.ClassDef):
            return None
        fala = [n for n in ast.walk(d.no) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("invoke", "ainvoke", "stream", "astream", "generate", "create", "predict", "complete", "chat") and n in d.escopo.mod.dono]
        for n in fala:
            alvo = self.l.valor(n.func.value, d.escopo.mod.dono[n])  # type: ignore[attr-defined]
            llm, ferr = self._llm(alvo)
            if llm is None:
                continue
            a = AgenteLido(f"n{len(self.eq.lido.agentes)}", bonito(nome), d.escopo.mod.arquivo, d.no.lineno, modelo=llm)
            textos = [v.strip() for x in ast.walk(d.no) if isinstance(x, (ast.Constant, ast.JoinedStr)) and x in d.escopo.mod.dono and x is not (d.no.body[0].value if isinstance(d.no.body, list) and isinstance(d.no.body[0], ast.Expr) else None) and isinstance(v := self.l.valor(x, d.escopo.mod.dono[x]), str) and len(v) > 40]
            a.prompt = max(textos, key=len, default="")
            a.faltou.append("Era uma função que fala direto com o LLM. Confira o prompt: o código em volta dele não veio.")
            a.trechos.append(solto(d.escopo, d.no, d.nome, "É a função original deste agente, só para consulta."))
            self.eq.lido.agentes.append(a)
            for t in ferr:
                self.l.ferramenta(a, t)
            return Parte([a.chave], [a.chave], [a.chave])
        return None

    def _llm(self, v: Any, fundo: int = 0) -> tuple[str | None, list[Any]]:
        """(o modelo, as ferramentas ligadas a ele) se o valor for um LLM, mesmo com ``bind_tools`` por cima."""
        v = self.l.abre(v)
        if not isinstance(v, Chamada) or fundo > 6:
            return None, []
        nome = self.l.ultimo(v)
        if isinstance(v.func, De) and (nome.startswith("Chat") and not nome.startswith("ChatPrompt") or nome in ("init_chat_model", "OpenAI", "Anthropic", "LLM") or nome.endswith("LLM")):
            return self.l.modelo(v), []
        if v.sobre is not None:
            m, fs = self._llm(self.l.valor(v.sobre, v.escopo), fundo + 1)
            if m is not None:
                return m, fs + (self.l.itens(self.l.valor(v.no.args[0], v.escopo)) if nome == "bind_tools" and v.no.args else [])
        if isinstance(v.func, Def) and not isinstance(v.func.no, ast.ClassDef):
            return next((q for x in self.l._devolvidos(v.func) if (q := self._llm(x, fundo + 1))[0] is not None), (None, []))
        return None, []

    # -------------------------------------------------------- fios
    def nome(self, v: Any) -> str:
        v = self.l.abre(v)
        if isinstance(v, De) and v.nome.split(".")[-1] in FINS or v in FINS:
            return FIM
        if isinstance(v, De) and v.nome.split(".")[-1] in COMECOS or v in COMECOS:
            return INICIO
        if isinstance(v, str):
            return v.split(".")[0] if v not in self.partes and v.split(".")[0] in self.partes else v
        a = self.l.quem(v)
        for n, p in self.partes.items():
            if a and p and p.agentes == [a.chave]:
                return n
        return self.por(None, v)

    def _fio(self, de: str, para: str, se: dict[str, str] | None = None, voltas: int | None = None) -> None:
        if de != para or voltas:
            self.fios.append((de, para, se, voltas))

    def _m_add_edge(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        a = a + [k[n] for n in ("start_key", "source", "end_key", "target", "to_node") if n in k]
        if len(a) < 2:
            return
        cond = k.get("condition") or (a[2] if len(a) > 2 else None)
        se = None
        if cond is not None:
            if lista := self._nossa(cond):
                self._da_arqueia(self.nome(a[0]), lista, so=self.nome(a[1]))
                return
            se = self._condicao(cond, q)
        for de in a[0] if isinstance(a[0], list) else [a[0]]:
            for para in a[1] if isinstance(a[1], list) else [a[1]]:
                self._fio(self.nome(de), self.nome(para), se)

    _m_connect = _m_add_edge

    def _m_add_chain(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        ns = [self.nome(v) for v in (a[0] if a and isinstance(a[0], list) else [])]
        for x, y in zip(ns, ns[1:], strict=False):
            self._fio(x, y)

    _m_add_fan_out_edges = _m_add_edge
    _m_add_fan_in_edges = _m_add_edge

    def _m_set_entry_point(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        for v in [*a, *k.values()][:1]:
            self._fio(INICIO, self.nome(v))

    _m_set_start_executor = _m_set_entry_point

    def _m_set_finish_point(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        for v in [*a, *k.values()][:1]:
            self._fio(self.nome(v), FIM)

    def _m_set_conditional_entry_point(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        self._m_add_conditional_edges(q, [INICIO, *a], k)

    def _m_add_conditional_edges(self, q: Chamada, a: list[Any], k: dict[str, Any]) -> None:
        a = a + [k[n] for n in ("source", "path", "path_map") if n in k]
        if len(a) < 2:
            return
        de = a[0] if a[0] == INICIO else self.nome(a[0])
        if lista := self._nossa(a[1]):
            self._da_arqueia(de, lista)
            return
        mapa = a[2] if len(a) > 2 else None
        if isinstance(mapa, dict):
            self._saidas(de, {str(x): self.nome(y) for x, y in mapa.items()}, q, a[1])
        elif isinstance(mapa, list):
            self._saidas(de, [self.nome(x) for x in mapa], q, a[1])
        elif isinstance(a[1], De) and a[1].nome.endswith("tools_condition"):
            self._saidas(de, ["tools", FIM], q, None)
        elif isinstance(a[1], Def):
            self._saidas(de, self._rotas(a[1]), q, a[1])
        else:
            self.faltou.append("Um desvio do grafo é decidido enquanto o programa roda. Ligue de novo os caminhos dele.")

    def _rotas(self, d: Def) -> list[str]:
        """Os nomes que uma função de desvio pode devolver."""
        e = d.escopo.mod.escopos.get(d.no)
        out: list[str] = []
        for r, esc in self.l.mesa.devolve(d) if e else []:
            for x in [r.body, r.orelse] if isinstance(r, ast.IfExp) else [r]:
                v = self.l.valor(x, esc)
                out += [self.nome(q) for q in (v if isinstance(v, list) else [v]) if isinstance(q, (str, De))]
        return list(dict.fromkeys(out))

    def _comandos(self, n: str, d: Def) -> None:
        """``return Command(goto="outro")``: o próprio nó diz para onde vai."""
        alvos: list[str] = []
        for r in ast.walk(d.no):
            if isinstance(r, ast.Call) and r in d.escopo.mod.dono:
                for k in r.keywords:
                    if k.arg == "goto":
                        for x in [k.value.body, k.value.orelse] if isinstance(k.value, ast.IfExp) else [k.value]:
                            v = self.l.valor(x, d.escopo.mod.dono[r])
                            alvos += [str(q) if isinstance(q, str) else FIM for q in (v if isinstance(v, list) else [v]) if isinstance(q, (str, De))]
        if alvos:
            self._saidas(n, [FIM if q in FINS else q for q in dict.fromkeys(alvos)], None, d)

    def _saidas(self, de: str, para: dict[str, str] | list[str], q: Chamada | None, f: Any) -> None:
        """Saídas decididas por código. A condição fica por escrever, com o nome da opção como ponto de partida."""
        pares = list(para.items()) if isinstance(para, dict) else [(x, x) for x in para]
        pares = list({y: (x, y) for x, y in pares}.values())
        uteis = [p for p in pares if p[1] not in self.caixas]
        for i, (x, y) in enumerate(uteis):
            ultimo = i == len(uteis) - 1
            self._fio(de, y, None if len(uteis) == 1 else {"op": "senao", "valor": ""} if ultimo else {"op": "contem", "valor": x})
        for _, y in pares:
            if y in self.caixas:
                self._fio(de, y)
        if len(uteis) > 1:
            self.faltou.append(f"O caminho depois de {self._diz(de)} era escolhido por código. Pus condições provisórias, pelo nome de cada opção. Confira cada uma.")
            if isinstance(f, Def):
                self.trechos[f"rota {f.nome or id(f.no)}"] = solto(f.escopo, f.no, f.nome or "rota", "Decidia o caminho entre os agentes. Escreva a condição nos fios.")

    def _diz(self, n: str) -> str:
        p = self.partes.get(n)
        return self.eq.lido.agente(p.agentes[0]).nome if p and p.agentes else "chegar o pedido" if n == INICIO else bonito(n)

    def _condicao(self, v: Any, q: Chamada) -> dict[str, str]:
        self.faltou.append("Um caminho tinha uma condição em código. Pus uma provisória, que nunca abre sozinha. Escreva a sua no fio.")
        if isinstance(v := self.l.abre(v), (Def, NaoSei)):
            self.trechos[f"condição {id(v.no)}"] = solto(v.escopo, v.no, getattr(v, "nome", "") or "condição", "Decidia se um caminho entre dois agentes abre. Escreva a condição no fio.")
        return {"op": "contem", "valor": "escreva aqui o que procurar"}

    # -------------------------------------------------------- o que a própria Arqueia gerou
    def _nossa(self, v: Any) -> list[Any]:
        """``escolher("Análise", [(de, para, condição, voltas)])``: a condição está escrita como dado, e não como código."""
        if not (isinstance(v, Chamada) and isinstance(v.func, Def) and v.func.nome in ("escolher", "quando") and v.no.args):
            return []
        l = self.l.valor(v.no.args[-1], v.escopo)
        return l if isinstance(l, list) and all(isinstance(x, list) and len(x) == 4 for x in l) else []

    def _da_arqueia(self, de: str, lista: list[Any], so: str = "") -> None:
        for _, para, se, voltas in lista:
            alvo = self.nome(para)
            if not so or alvo == so:
                self._fio(de, alvo, {"op": str(se[0]), "valor": str(se[1])} if isinstance(se, list) and len(se) == 2 else None, voltas if isinstance(voltas, int) else None)

    # -------------------------------------------------------- fechar
    def fechar(self) -> Parte | None:
        """Tira os nós que não são agentes, ligando quem vinha antes a quem vem depois."""
        for n, itens in self.caixas.items():
            for de in [q[0] for q in self.fios if q[1] == n]:
                if p := self.partes.get(de):
                    for t in itens:
                        self.l.ferramenta(self.eq.lido.agente(p.agentes[0]), t)
        fios = [f for f in self.fios if f[0] not in self.caixas and f[1] not in self.caixas]
        for n in [n for n, p in self.partes.items() if p is None and n not in self.caixas] + [q for f in fios for q in f[:2] if q not in self.partes and q not in (INICIO, FIM)]:
            entra, sai = [f for f in fios if f[1] == n], [f for f in fios if f[0] == n]
            fios = [f for f in fios if n not in f[:2]]
            fios += [(a[0], b[1], a[2] or b[2], a[3] or b[3]) for a in entra for b in sai if a[0] != b[1]]
        com = [n for n, p in self.partes.items() if p]
        if not com:
            return None
        if not any(f[0] == INICIO for f in fios):
            chegam = {f[1] for f in fios}
            fios += [(INICIO, n, None, None) for n in com if n not in chegam] or [(INICIO, com[0], None, None)]
        out = Parte(faltou=self.faltou, trechos=list(self.trechos.values()))
        for n in com:
            if p := self.partes[n]:
                out.junta(p)
        out.forma = "grafo"
        self._ligar(out, fios, com)
        return out

    def _ligar(self, out: Parte, fios: list[Any], com: list[str]) -> None:
        voltam = _voltas([(f[0], f[1]) for f in fios])
        for f in fios:
            de, para, se, voltas = f
            a, b = self.partes.get(de), self.partes.get(para)
            if de == INICIO and b:
                out.entram += [x for x in b.entram if x not in out.entram]
                if se:
                    out.caminhos += [Caminho(INICIO, x, se=se) for x in b.entram]
            elif a and para == FIM:
                if se:
                    out.caminhos += [Caminho(x, FIM, se=se, voltas=voltas) for x in a.saem]
                out.saem += [x for x in a.saem if x not in out.saem]
            elif a and b:
                out.caminhos += [Caminho(x, y, se=se, voltas=voltas or (VOLTAS if (de, para) in voltam else None)) for x in a.saem for y in b.entram if x != y]
        ha = {(c.de, c.para) for c in out.caminhos}
        passa = [Caminho(i, j, "passa") for i in out.agentes for j in self.eq.lido.agente(i).passa if j in out.agentes and (i, j) not in ha]
        chamam = [Caminho(i, j, "consulta") for i in out.agentes for j in self.eq.lido.agente(i).consulta if (i, j) not in ha]
        if passa and not out.caminhos:
            chegam = {c.para for c in passa}
            out.caminhos, out.forma, out.saem = passa, "passagem", list(out.agentes)
            out.entram = [a for a in out.agentes if a not in chegam][:1] or out.entram[:1]
            return
        out.caminhos += passa + chamam
        out.agentes += [c.para for c in chamam if c.para not in out.agentes]
        saem = {c.de for c in out.caminhos if c.tipo == "depois"} | {c.para for c in chamam}
        out.saem += [x for n in com for x in (self.partes[n].saem if self.partes[n] else []) if x not in saem and x not in out.saem]  # type: ignore[union-attr]
        reto = [c for c in out.caminhos if c.se or c.voltas]
        if not reto and len(out.entram) == len(out.saem) == 1 and len(out.caminhos) == len(out.agentes) - 1 and len({c.de for c in out.caminhos}) == len(out.caminhos) == len({c.para for c in out.caminhos}):
            out.forma = "sequencia"


def _voltas(fios: list[tuple[str, str]]) -> set[tuple[str, str]]:
    """Os fios que voltam para um nó por onde já se passou."""
    por: dict[str, list[str]] = {}
    for a, b in fios:
        por.setdefault(a, []).append(b)
    marca: dict[str, int] = {}
    out: set[tuple[str, str]] = set()
    for raiz in [INICIO, *por]:
        pilha = [(raiz, iter(por.get(raiz, [])))] if raiz not in marca else []
        if pilha:
            marca[raiz] = 1
        while pilha:
            n, it = pilha[-1]
            b = next(it, None)
            if b is None:
                marca[n] = 2
                pilha.pop()
            elif marca.get(b) == 1:
                out.add((n, b))
            elif b not in marca:
                marca[b] = 1
                pilha.append((b, iter(por.get(b, []))))
    return out
