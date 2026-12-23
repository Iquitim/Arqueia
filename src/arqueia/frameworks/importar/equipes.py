"""Como os agentes de um projeto trabalham juntos: equipes prontas do framework, grafos montados nó a nó e agentes que chamam agentes."""

from __future__ import annotations

import ast
from typing import Any

from arqueia.frameworks.importar.agentes import FUNDO, Leitor, bonito
from arqueia.frameworks.importar.codigo import solto
from arqueia.frameworks.importar.grafos import Montagem
from arqueia.frameworks.importar.lido import FIM, INICIO, AgenteLido, Caminho, EquipeLida, Parte, Regra, Trecho
from arqueia.frameworks.importar.valores import Chamada, De, Def, NaoSei

VOLTAS = 3
CHAMAR = ("run", "run_sync", "run_streamed", "run_stream", "arun", "ask", "invoke", "ainvoke", "stream", "astream", "kickoff", "print_response", "aprint_response", "invoke_async", "stream_async", "initiate_chat", "perguntar", "generate_reply")


class Equipes:
    def __init__(self, leitor: Leitor) -> None:
        self.l, self.gram, self.lido = leitor, leitor.gram, leitor.lido
        self.usadas: set[int] = set()  # equipes que estão dentro de outra
        self.feitas: dict[int, Parte | None] = {}

    def regra(self, c: Chamada) -> Regra | None:
        if not self.l.da_biblioteca(c, self.gram.equipes):
            return None
        return next((r for k, r in self.gram.equipes.items() if k.lstrip(".").split(".")[-1] == self.l.ultimo(c)), None)

    def raiz(self, v: Any, fundo: int = 0) -> Chamada | None:
        """A equipe ou o grafo por trás de um valor, mesmo depois de ``.build()`` ou de uma cadeia de métodos."""
        v = self.l.abre(v)
        if not isinstance(v, Chamada) or fundo > 60:
            return None
        if self.regra(v) or self.l.da_biblioteca(v, self.gram.grafos):
            return v
        if isinstance(v.func, Def) and not isinstance(v.func.no, ast.ClassDef):
            return next((r for x in self.l._devolvidos(v.func) if (r := self.raiz(x, fundo + 1))), None)
        if v.sobre is not None and (r := self.raiz(self.l.valor(v.sobre, v.escopo), fundo + 1)):
            return r
        # Um embrulho, como o passo de um fluxo ou um executor.
        return next((r for x in self.l.filhas(v) if isinstance(x, Chamada) and (r := self.raiz(x, fundo + 1))), None) if isinstance(v.func, De) and v.func.nome.split(".")[0] in self.gram.importa else None

    # -------------------------------------------------------- partes
    def parte(self, v: Any, fundo: int = 0) -> Parte | None:
        """Um agente, uma equipe dentro de outra, ou código comum (``None``)."""
        v = self.l.abre(v)
        if fundo > FUNDO:
            return None
        if a := self.l.quem(v):
            return Parte([a.chave], [a.chave], [a.chave])
        if isinstance(v, list):
            return self.fila([q for x in v if (q := self.parte(x, fundo + 1))])
        if r := self.raiz(v):
            self.usadas.add(id(r.no))
            return self.montar(r, fundo + 1)
        if isinstance(v, Def) and not isinstance(v.no, ast.ClassDef) and (q := self.l.chama(v)):
            return self.fila([Parte([a.chave], [a.chave], [a.chave]) for a in q])
        if isinstance(v, Chamada):  # ``no(agente)``, ``partial(no, agent=agente)``, ``Step(agent=agente)``
            for x in self.l.filhas(v):
                if q := self.parte(x, fundo + 1) if isinstance(x, (Chamada, Def, list)) else None:
                    return q
        return None

    def codigo(self, v: Any) -> Trecho | None:
        v = self.l.abre(v)
        d = v if isinstance(v, Def) else self.l.funcao(v)
        if d is not None:
            return solto(d.escopo, d.no, d.nome or "passo", "É um passo em código no meio da equipe. O caminho segue sem ele.")
        return solto(v.escopo, v.no, "passo", "Este passo é decidido enquanto o programa roda.") if isinstance(v, (Chamada, NaoSei)) else None

    def _partes(self, v: Any, fundo: int, dona: Parte) -> list[Parte]:
        out = []
        for x in self.l.itens(v):
            if p := self.parte(x, fundo + 1):
                out.append(p)
            elif t := self.codigo(x):
                dona.trechos.append(t)
        return out

    @staticmethod
    def fila(ps: list[Parte]) -> Parte | None:
        if not ps:
            return None
        out = Parte(entram=ps[0].entram, saem=ps[-1].saem)
        for i, p in enumerate(ps):
            out.junta(p)
            if i:
                out.caminhos += [Caminho(a, b) for a in ps[i - 1].saem for b in p.entram if a != b]
        out.forma = "sequencia" if all(len(p.agentes) == 1 for p in ps) and len({p.agentes[0] for p in ps}) == len(ps) else "grafo"
        return out

    # -------------------------------------------------------- equipes prontas
    def montar(self, c: Chamada, fundo: int = 0) -> Parte | None:
        if id(c.no) in self.feitas:
            return self.feitas[id(c.no)]
        self.feitas[id(c.no)] = None  # uma equipe que contém a si mesma
        r = self.regra(c)
        self.feitas[id(c.no)] = p = self._grafo(c, fundo) if r is None else self._pronta(c, r, fundo)
        return p

    def _pronta(self, c: Chamada, r: Regra, fundo: int) -> Parte | None:
        args, dona = self.l.args(c, r.posicoes), Parte()
        if r.jeito == "tarefas":
            return self._tarefas(c, args)
        soltos = [self.l.valor(x, c.escopo) for x in c.no.args] if "*" in r.onde else []
        dentro = soltos + [self.l.valor(args[n], c.escopo) for n in r.onde if n in args]
        for m, a in self._metodos(c):  # a lista também pode vir por um método, em cadeia
            if m in r.onde:
                dentro += [self.l.valor(x, a.escopo) for x in a.no.args]
        ps = self._partes(dentro, fundo, dona)
        if not ps:
            return None
        p = getattr(self, f"_{r.jeito}")(c, r, args, ps)
        p.trechos += dona.trechos
        p.faltou += dona.faltou
        return p

    def _sequencia(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        p = self.fila(ps)
        assert p
        return p

    def _junto(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        out = Parte(forma="grafo" if len(ps) > 1 else ps[0].forma)
        for p in ps:
            out.junta(p)
            out.entram += [e for e in p.entram if e not in out.entram]
            out.saem += [s for s in p.saem if s not in out.saem]
        return out

    def _talvez(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        p = self._sequencia(c, r, args, ps)
        return Parte(p.entram, p.saem, p.agentes, p.caminhos, p.tarefas, [*p.faltou, f"{self._nomes(p)} só {'trabalhava' if len(p.agentes) == 1 else 'trabalhavam'} em certos casos, decididos por código. Aqui {'trabalha' if len(p.agentes) == 1 else 'trabalham'} sempre. Se quiser, escreva a condição no fio."], p.trechos, "grafo")

    def _um_de(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        p = self._junto(c, r, args, ps)
        return Parte(p.entram, p.saem, p.agentes, p.caminhos, p.tarefas, [*p.faltou, f"O código escolhia quem trabalhava entre {self._nomes(p)}. Aqui todos trabalham. Escreva uma condição em cada fio."], p.trechos, "grafo")

    def _nomes(self, p: Parte) -> str:
        l = [self.lido.agente(a).nome for a in p.agentes]
        return l[0] if len(l) == 1 else f"{', '.join(l[:-1])} e {l[-1]}"

    def _ciclo(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        p = self.fila(ps)
        assert p
        n = next((v for k in ("max_iterations", "max_loops", "max_turns") if k in args and isinstance(v := self.l.valor(args[k], c.escopo), int)), VOLTAS)
        volta = [Caminho(a, b, voltas=max(1, min(50, n - 1))) for a in p.saem for b in p.entram]
        return Parte(p.entram, p.saem, p.agentes, p.caminhos + volta, p.tarefas, [*p.faltou, "O que encerra a repetição estava em código. Aqui ela para pelo limite de voltas. Se quiser, escreva uma condição no fio que volta."], p.trechos, "grafo")

    def _chefe(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        chefe = self.l.quem(self.l.valor(args[r.chefe], c.escopo)) if r.chefe in args else None
        for m, a in self._metodos(c):
            if m == r.chefe and a.no.args:
                chefe = self.l.quem(self.l.valor(a.no.args[0], a.escopo)) or chefe
        if chefe is None:  # a própria equipe tem quem comande, com nome, modelo e prompt
            chefe = AgenteLido(f"c{len(self.lido.agentes)}", "", c.escopo.mod.arquivo, c.no.lineno)
            self.l._ficha(chefe, c, args)
            if chefe.nome == "Agente" or not any(n in args for n in self.gram.nome):
                chefe.nome = "Coordenador"
            self.lido.agentes.append(chefe)
            for n in self.gram.ferramentas:
                for v in self.l.itens(self.l.valor(args[n], c.escopo)) if n in args else []:
                    self.l.ferramenta(chefe, v)
        out = Parte([chefe.chave], [chefe.chave], [chefe.chave], forma="supervisor")
        for p in ps:
            if p.agentes == [chefe.chave]:
                continue
            out.junta(p)
            if p.forma not in ("", "supervisor"):
                out.faltou.append("Uma equipe dentro da outra virou um grupo de agentes que o chefe chama. A ordem entre eles ficou por conta do chefe.")
                out.caminhos = [q for q in out.caminhos if q.tipo == "consulta"]
                out.caminhos += [Caminho(chefe.chave, a, "consulta") for a in p.agentes]
            else:
                out.caminhos += [Caminho(chefe.chave, e, "consulta") for e in p.entram]
        return out

    def _passagem(self, c: Chamada, r: Regra, args: dict[str, ast.expr], ps: list[Parte]) -> Parte:
        out = self._junto(c, r, args, ps)
        chaves, quem = out.agentes, None
        if r.primeiro in args:
            v = self.l.valor(args[r.primeiro], c.escopo)
            quem = self.l.quem(v) or (self.l.pelo_nome(v) if isinstance(v, str) else None)
        ditos: list[Caminho] = []
        for m, a in self._metodos(c):
            if m == r.primeiro and a.no.args:
                quem = self.l.quem(self.l.valor(a.no.args[0], a.escopo)) or quem
            elif m == "add_handoff" and len(a.no.args) > 1 and (de := self.l.quem(self.l.valor(a.no.args[0], a.escopo))):
                ditos += [Caminho(de.chave, b.chave, "passa") for v in self.l.itens(self.l.valor(a.no.args[1], a.escopo)) if (b := self.l.quem(v))]
        do_agente = [Caminho(i, j, "passa") for i in chaves for j in self.lido.agente(i).passa if j in chaves]
        passa = ditos or do_agente or [Caminho(i, j, "passa") for i in chaves for j in chaves if i != j]
        primeiro = quem.chave if quem and quem.chave in chaves else out.entram[0]
        return Parte([primeiro], list(chaves), chaves, passa, {}, out.faltou, out.trechos, "passagem")

    # -------------------------------------------------------- tarefas entregues a agentes
    def _tarefas(self, c: Chamada, args: dict[str, ast.expr]) -> Parte | None:
        g, out = self.gram.tarefa, Parte(forma="sequencia")
        assert g
        antes = ""
        lista = self.l.itens(self.l.valor(args["tasks"], c.escopo)) if "tasks" in args else []
        if not lista or any(self._tarefa(v) is None for v in lista):  # listas preenchidas por decoradores: valem todas, na ordem do arquivo
            lista = [q for q in self.l.todas if self.l.da_biblioteca(q, g) and q.escopo.mod is c.escopo.mod] or lista
        agentes = [a for v in self.l.itens(self.l.valor(args["agents"], c.escopo)) if (a := self.l.quem(v))] if "agents" in args else []
        for v in lista:
            t = self._tarefa(v)
            if t is None:
                continue
            quem, diz, junto = t
            if quem is None:
                quem = agentes[0] if len(agentes) == 1 else None
            if quem is None:
                out.faltou.append(f"A tarefa “{diz[:60]}” não diz de quem é.")
                continue
            k = quem.chave
            out.tarefas[k] = "\n\n".join(q for q in (out.tarefas.get(k, ""), diz) if q)
            if k not in out.agentes:
                out.agentes.append(k)
                if antes:
                    out.caminhos.append(Caminho(antes, k))
                antes = k
            elif antes != k:
                out.faltou.append(f"{quem.nome} tem mais de uma tarefa, em momentos diferentes. Juntei as tarefas dele na primeira vez.")
            if junto:
                out.faltou.append(f"A tarefa de {quem.nome} rodava ao mesmo tempo que a seguinte. Aqui elas vão em ordem.")
        if not out.agentes:
            out.agentes = [a.chave for a in agentes]
            out.caminhos = [Caminho(a, b) for a, b in zip(out.agentes, out.agentes[1:], strict=False)]
        if not out.agentes:
            return None
        processo = self.l.valor(args["process"], c.escopo) if "process" in args else None
        if isinstance(processo, De) and processo.nome.endswith("hierarchical") or processo == "hierarchical":
            p = self._chefe(c, Regra("chefe", (), chefe="manager_agent"), {k: v for k, v in args.items() if k == "manager_agent"}, [Parte([a.chave], [a.chave], [a.chave]) for a in agentes or [self.lido.agente(k) for k in out.agentes]])
            return Parte(p.entram, p.saem, p.agentes, p.caminhos, out.tarefas, out.faltou, [], "supervisor")
        out.entram, out.saem = out.agentes[:1], [antes or out.agentes[-1]]
        return out

    def _tarefa(self, v: Any) -> tuple[AgenteLido | None, str, bool] | None:
        v, g = self.l.abre(v), self.gram.tarefa
        dado = [a for x in self.l.filhas(v) if (a := self.l.quem(x))] if isinstance(v, Chamada) and isinstance(v.func, Def) else []
        if isinstance(v, Chamada) and isinstance(v.func, Def) or isinstance(v, Def):
            v = next((x for x in self.l._devolvidos(v if isinstance(v, Def) else v.func) if isinstance(x, Chamada)), None)
        if not isinstance(v, Chamada) or not self.l.da_biblioteca(v, g):
            return None
        a = self.l.args(v)
        conf = self.l.valor(a["config"], v.escopo) if "config" in a else {}
        conf = conf if isinstance(conf, dict) else {}
        q = {k: self.l.valor(a[k], v.escopo) if k in a else conf.get(k) for k in ("description", "expected_output", "agent", "async_execution")}
        quem = self.l.quem(q["agent"]) or (self.l.pelo_nome(q["agent"]) if isinstance(q["agent"], str) else None) or (dado[0] if dado else None)
        textos = [x.strip() for x in (q["description"], q["expected_output"]) if isinstance(x, str) and x.strip()]
        return quem, "\n\nEntregue: ".join(textos), q["async_execution"] is True

    # -------------------------------------------------------- grafos nó a nó
    def _metodos(self, c: Chamada) -> list[tuple[str, Chamada]]:
        """O que foi chamado sobre um grafo ou construtor de equipe, na ordem."""
        return [(self.l.ultimo(q), q) for q in self.l.todas if q.sobre is not None and q.no is not c.no and self._sobre(q) is c.no]

    def _sobre(self, q: Chamada) -> ast.Call | None:
        for _ in range(200):
            assert q.sobre is not None
            v = self.l.valor(q.sobre, q.escopo)
            if not isinstance(v, Chamada):
                return None
            if self.regra(v) or self.l.da_biblioteca(v, self.gram.grafos):
                return v.no
            if v.sobre is None or isinstance(v.func, Def):
                return None
            q = v
        return None

    def _grafo(self, c: Chamada, fundo: int) -> Parte | None:
        return Montagem(self, c, fundo).fechar()

    # -------------------------------------------------------- todas
    def achar(self) -> None:
        prontas = []
        for c in self.l.todas:
            if self.regra(c) or self.l.da_biblioteca(c, self.gram.grafos):
                p = self.montar(c)
                if p and len(p.agentes) > 0:
                    prontas.append((c, p))
        for c, p in prontas:
            if id(c.no) not in self.usadas and len(p.agentes) > 1:
                e = self._fechar(p, self._nome(c))
                if not any((q.agentes, q.tarefas) == (e.agentes, e.tarefas) for q in self.lido.equipes):
                    self.lido.equipes.append(e)
        self._da_arqueia()
        self._pela_ordem()
        self._pelos_agentes({a for q in self.lido.equipes for a in q.agentes})

    def _da_arqueia(self) -> None:
        """A tabela ``CAMINHOS`` dos projetos que a Arqueia gera, quando a pessoa já mudou o código."""
        for m in self.l.mesa.mods.values():
            if not {"CAMINHOS", "AGENTES"} <= set(m.raiz.nomes):
                continue
            cam, ags, tar = (self.l.mesa.nome(n, m.raiz, 1 << 30) for n in ("CAMINHOS", "AGENTES", "TAREFAS"))
            if not (isinstance(cam, list) and isinstance(ags, dict)):
                continue
            por = {n: a.chave for n, v in ags.items() if (a := self.l.quem(v))} | {INICIO: INICIO, FIM: FIM}
            cs = [Caminho(por[q[0]], por[q[1]], se={"op": str(q[2][0]), "valor": str(q[2][1])} if isinstance(q[2], list) else None, voltas=q[3] if isinstance(q[3], int) else None) for q in cam if isinstance(q, list) and len(q) == 4 and q[0] in por and q[1] in por]
            chaves = [k for k in dict.fromkeys(por.values()) if k not in (INICIO, FIM)]
            if cs and chaves:
                for n, k in por.items():  # o nome da tabela é o que a pessoa vê
                    if k not in (INICIO, FIM):
                        self.lido.agente(k).nome = str(n)
                cs += [Caminho(i, j, t) for i in chaves for t in ("consulta", "passa") for j in getattr(self.lido.agente(i), t)]
                juntos = chaves + [q.para for q in cs if q.tipo != "depois" and q.para not in chaves]
                self.lido.equipes.append(EquipeLida("Equipe", "grafo", list(dict.fromkeys(juntos)), cs, {por[n]: str(t) for n, t in tar.items() if n in por} if isinstance(tar, dict) else {}))

    def _pela_ordem(self) -> None:
        """Agentes chamados um depois do outro, na mesma função, sem equipe escrita."""
        tem = {a for q in self.lido.equipes for a in q.agentes}
        por: dict[int, list[str]] = {}
        for c in self.l.todas:
            if self.l.ultimo(c) not in CHAMAR:
                continue
            quem = [a for v in [*([self.l.valor(c.sobre, c.escopo)] if c.sobre is not None else []), *self.l.filhas(c)] if (a := self.l.quem(v))]
            if quem and quem[0].chave not in tem and not quem[0].consulta and not quem[0].passa:
                fila = por.setdefault(id(self.l._classe(c.escopo) or c.escopo.no), [])
                if quem[0].chave not in fila:
                    fila.append(quem[0].chave)
        for fila in sorted(por.values(), key=len, reverse=True):
            fila = [a for a in fila if a not in tem]
            if len(fila) > 1:
                tem |= set(fila)
                p = Parte(fila[:1], fila[-1:], fila, [Caminho(a, b) for a, b in zip(fila, fila[1:], strict=False)], forma="sequencia", faltou=["A ordem veio das chamadas no código, uma depois da outra. O que o código fazia entre elas não veio."])
                self.lido.equipes.append(self._fechar(p, "Equipe"))

    def _nome(self, c: Chamada) -> str:
        args = self.l.args(c, ("name",) if self.regra(c) is None else ())
        n = self.l.valor(args["name"], c.escopo) if "name" in args else None
        var = self.l.variavel.get(id(c.no), "")
        return bonito(n) if isinstance(n, str) and n else bonito(var) if len(var) > 3 and var not in ("graph", "builder", "workflow", "grafo") else "Equipe"

    def _fechar(self, p: Parte, nome: str) -> EquipeLida:
        ha, fila = {(q.de, q.para) for q in p.caminhos}, list(p.agentes)
        while fila:  # quem é chamado por alguém da equipe entra nela
            i = fila.pop(0)
            for j in self.lido.agente(i).consulta:
                if (i, j) not in ha:
                    ha.add((i, j))
                    p.caminhos.append(Caminho(i, j, "consulta"))
                    p.forma = p.forma if p.forma == "supervisor" else "grafo"
                    if j not in p.agentes:
                        p.agentes.append(j)
                        fila.append(j)
        cs = [Caminho(INICIO, e) for e in dict.fromkeys(p.entram)] + p.caminhos + [Caminho(s, FIM) for s in dict.fromkeys(p.saem)]
        vistos: dict[tuple[str, str, str], Caminho] = {}
        for q in cs:
            vistos.setdefault((q.de, q.para, q.tipo), q)
        return EquipeLida(nome, p.forma or "grafo", p.agentes, list(vistos.values()), p.tarefas, list(dict.fromkeys(p.faltou)), p.trechos)

    def _pelos_agentes(self, tem: set[str]) -> None:
        """Agentes que chamam ou passam a outros, sem uma equipe escrita, formam uma equipe também."""
        por = {a.chave: a for a in self.lido.agentes}
        viz: dict[str, set[str]] = {k: set() for k in por}
        for a in por.values():
            for b in [*a.consulta, *a.passa]:
                viz[a.chave].add(b)
                viz[b].add(a.chave)
        vistos = set(tem)
        for a in por.values():
            if a.chave in vistos or not viz[a.chave]:
                continue
            grupo, pilha = [], [a.chave]
            while pilha:
                if (k := pilha.pop(0)) not in vistos:
                    vistos.add(k)
                    grupo.append(k)
                    pilha += sorted(viz[k] - vistos)
            if len(grupo) > 1:
                self._grupo([por[k] for k in sorted(grupo, key=list(por).index)])

    def _grupo(self, l: list[AgenteLido]) -> None:
        chamados = {b for a in l for b in [*a.consulta, *a.passa]}
        chefes = [a for a in l if a.chave not in chamados] or [max(l, key=lambda a: len(a.passa) + len(a.consulta))]
        cs = [Caminho(a.chave, b, "consulta") for a in l for b in a.consulta] + [Caminho(a.chave, b, "passa") for a in l for b in a.passa]
        tipos = {q.tipo for q in cs}
        forma = "supervisor" if tipos == {"consulta"} else "passagem" if tipos == {"passa"} else "grafo"
        p = Parte([chefes[0].chave], [chefes[0].chave] if forma == "supervisor" else [a.chave for a in l if any(q.para == a.chave and q.tipo == "passa" for q in cs)] + [chefes[0].chave], [a.chave for a in l], cs, forma=forma)
        if len(chefes) > 1:
            p.entram = [a.chave for a in chefes]
            p.saem = list(dict.fromkeys([*p.saem, *p.entram]))
            p.faltou.append(f"{len(chefes)} agentes poderiam receber o pedido. Deixe ligado só o que deve começar.")
        self.lido.equipes.append(self._fechar(p, chefes[0].nome if len(chefes) == 1 else "Equipe"))
