"""Os agentes de um projeto e o que cada um usa, pela gramática do framework (``Leitura``)."""

from __future__ import annotations

import ast
import posixpath
import re
from collections.abc import Iterator
from typing import Any

import yaml

from arqueia.frameworks.importar.codigo import ferramenta, solto
from arqueia.frameworks.importar.lido import AgenteLido, Leitura, Lido, Pronto, Trecho
from arqueia.frameworks.importar.valores import Ambiente, Chamada, De, Def, Escopo, Mesa, NaoSei

FUNDO = 12
PASSAR = re.compile(r"(?i)(?:create_)?(?:hand_?off|transfer|passar)(?:_to|_para|_tool)?_?")
NO_AMBIENTE = re.compile(r"\{os\.(?:environ\[|environ\.get\(|getenv\()\W(\w+)")
DE_MCP = ("mcp", "MCP")


def bonito(nome: str) -> str:
    t = nome.strip("\"' \n").replace("_", " ").replace("-", " ").strip()
    return (t[:1].upper() + t[1:])[:80] if t else ""


class Leitor:
    def __init__(self, mesa: Mesa, gram: Leitura, lido: Lido) -> None:
        self.mesa, self.gram, self.lido = mesa, gram, lido
        self.por_no: dict[int, AgenteLido] = {}
        self.variavel: dict[int, str] = {}  # a chamada → o nome da variável que a guarda
        self.proprios: dict[tuple[int, str], tuple[ast.expr, Escopo]] = {}  # (classe, atributo) → self.x = …
        self.yamls: dict[str, dict[str, Any]] = {}
        self.todas = list(mesa.chamadas())
        self._variaveis()

    # -------------------------------------------------------- apoio
    def _variaveis(self) -> None:
        for m in self.mesa.mods.values():
            for e in [m.raiz, *m.escopos.values()]:
                for nome, ls in e.nomes.items():
                    for _, no, como in ls:
                        if como == "valor":
                            self.variavel.setdefault(id(no.value if isinstance(no, ast.Await) else no), nome)
            for n, e in m.dono.items():
                if isinstance(n, ast.Assign) and (c := self._classe(e)) is not None:
                    for t in n.targets:
                        if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                            self.proprios[id(c), t.attr] = (n.value, e)
                            self.variavel.setdefault(id(n.value), t.attr)

    @staticmethod
    def _classe(e: Escopo | None) -> ast.ClassDef | None:
        while e is not None:
            if isinstance(e.no, ast.ClassDef):
                return e.no
            e = e.fora
        return None

    def valor(self, no: ast.AST | None, e: Escopo) -> Any:
        return self.abre(self.mesa.valor(no, e))

    def abre(self, v: Any, fundo: int = 0) -> Any:
        """``self.x`` e ``self.x()``, que dependem da classe em que estão, e ``a, b = criar()``."""
        if fundo > FUNDO:  # ``x, y = f(x)``: o nome depende dele mesmo
            return v
        if isinstance(v, NaoSei) and isinstance(v.no, ast.Attribute) and isinstance(v.no.value, ast.Name) and v.no.value.id == "self" and (c := self._classe(v.escopo)) is not None:
            if q := self.proprios.get((id(c), v.no.attr)):
                return self.mesa.valor(*q)
            ec = v.escopo.mod.escopos.get(c)
            if ec and v.no.attr in ec.nomes:
                return self.mesa.nome(v.no.attr, ec, 1 << 30)
        if isinstance(v, NaoSei) and isinstance(v.no, ast.Subscript) and isinstance(q := v.no.value, ast.Attribute) and isinstance(q.value, ast.Name) and q.value.id == "self" and q.attr in self.gram.yaml:
            chave = self.mesa.valor(v.no.slice, v.escopo)
            return self._do_yaml(v, q.attr).get(chave, v) if isinstance(chave, str) else v
        if isinstance(v, NaoSei) and isinstance(v.no, ast.Subscript) and isinstance(v.no.slice, ast.Constant) and isinstance(i := v.no.slice.value, int):
            q = self.abre(self.mesa.valor(v.no.value, v.escopo), fundo + 1)
            if isinstance(q, Chamada) and isinstance(q.func, Def) and not isinstance(q.func.no, ast.ClassDef):
                return next((x[i] for x in self._devolvidos(q.func) if isinstance(x, list) and -len(x) <= i < len(x)), v)
        if isinstance(v, Chamada) and isinstance(v.func, NaoSei) and v.func.no is not v.no and isinstance(f := self.abre(v.func, fundo + 1), Def):
            return Chamada(v.no, v.escopo, f, v.sobre)
        return v

    def _do_yaml(self, v: NaoSei, atributo: str) -> dict[str, Any]:
        """Prompts guardados em um YAML ao lado do código. ``safe_load`` não cria objetos nem executa nada."""
        c, onde = self._classe(v.escopo), self.gram.yaml[atributo]
        ec = v.escopo.mod.escopos.get(c) if c is not None else None
        if ec and atributo in ec.nomes and isinstance(q := self.mesa.nome(atributo, ec, 1 << 30), str):
            onde = q
        arq = posixpath.normpath(posixpath.join(posixpath.dirname(v.escopo.mod.arquivo), onde))
        if arq not in self.yamls:
            try:
                d = yaml.safe_load(self.mesa.arquivos.get(arq, ""))
            except (yaml.YAMLError, RecursionError):
                d = None
            self.yamls[arq] = d if isinstance(d, dict) else {}
        return self.yamls[arq]

    def ultimo(self, c: Chamada) -> str:
        return c.nome.split(".")[-1]

    def da_biblioteca(self, c: Chamada, nomes: Any) -> bool:
        """É mesmo do framework, e não algo do projeto com o mesmo nome."""
        if isinstance(c.func, De):
            p = c.func.nome.split(".")
            return p[0] in self.gram.importa and (p[-1] in nomes or len(p) > 1 and ".".join(p[-2:]) in nomes)
        return isinstance(c.func, NaoSei) and isinstance(c.no.func, ast.Attribute) and f".{c.no.func.attr}" in nomes

    def args(self, c: Chamada, posicoes: tuple[str, ...] = ()) -> dict[str, ast.expr]:
        return self.mesa.args(c, posicoes)

    def campo(self, c: Chamada, args: dict[str, ast.expr], nomes: tuple[str, ...]) -> Any:
        return next((self.valor(args[n], c.escopo) for n in nomes if n in args), None)

    def itens(self, v: Any, fundo: int = 0) -> list[Any]:
        """Uma lista, achatada. Uma função do projeto que devolve a lista também serve."""
        v = self.abre(v)
        if v is None or fundo > FUNDO:
            return []
        if isinstance(v, (list, dict)):
            return [y for x in (v.values() if isinstance(v, dict) else v) for y in self.itens(x, fundo + 1)]
        if isinstance(v, Chamada) and isinstance(v.func, Def) and self.quem(v) is None and (d := self._devolvidos(v.func)) and any(isinstance(x, list) for x in d):
            return self.itens(next(x for x in d if isinstance(x, list)), fundo + 1)
        return [v]

    def _devolvidos(self, d: Def) -> list[Any]:
        return [self.valor(n, e) for n, e in self.mesa.devolve(d)]

    def filhas(self, c: Chamada) -> Iterator[Any]:
        for x in [*c.no.args, *(k.value for k in c.no.keywords)]:
            yield self.valor(x, c.escopo)

    # -------------------------------------------------------- quem é
    def quem(self, v: Any, fundo: int = 0) -> AgenteLido | None:
        """O agente que está por trás de um valor: ele mesmo, embrulhado, ou o que uma função devolve."""
        v = self.abre(v)
        if fundo > FUNDO:
            return None
        if isinstance(v, Def) and any(self._enfeite(v, n) for n in ("agent",)):
            return next((a for x in self._devolvidos(v) if (a := self.quem(x, fundo + 1))), None)
        if not isinstance(v, Chamada):
            return None
        if a := self.por_no.get(id(v.no)):
            return a
        if isinstance(v.func, Def) and not isinstance(v.func.no, ast.ClassDef):
            return next((a for x in self._devolvidos(v.func) if (a := self.quem(x, fundo + 1))), None)
        if v.sobre is not None and not isinstance(v.func, Def) and (a := self.quem(self.valor(v.sobre, v.escopo), fundo + 1)):
            return a if self.ultimo(v) not in ("run", "invoke", "ainvoke", "run_sync", "kickoff", "print_response") else None
        if self.ultimo(v) in self.gram.vira_ferramenta:
            return next((a for x in self.filhas(v) if (a := self.quem(x, fundo + 1))), None)
        return None

    def _enfeite(self, d: Def, nome: str) -> ast.expr | None:
        for x in getattr(d.no, "decorator_list", []):
            f = x.func if isinstance(x, ast.Call) else x
            if (f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")) == nome:
                return x
        return None

    # -------------------------------------------------------- achar
    def achar(self) -> None:
        achados = []
        for c in self.todas:
            if self.da_biblioteca(c, self.gram.agentes):
                p = next(q for k, q in self.gram.agentes.items() if k.lstrip(".").split(".")[-1] == self.ultimo(c))
                a = AgenteLido(f"a{len(achados)}", "", c.escopo.mod.arquivo, c.no.lineno)
                self.por_no[id(c.no)] = a
                achados.append((a, c, self.args(c, p)))
        for a, c, args in achados:
            self._ficha(a, c, args)
            self.lido.agentes.append(a)
        for a, c, args in achados:  # só depois de todos: um agente usa outro
            self.usos(a, c, args)
        self._depois_de_criar()
        self._por_enfeite()

    def _depois_de_criar(self) -> None:
        """``a.handoffs = [b]``, ``a.handoffs.append(b)`` e ``a.handoffs.set_after_work(Alvo(b))``."""
        g = self.gram
        listas = [(n, "consulta") for n in g.consulta] + [(n, "passa") for n in (*g.passa, "handoffs")]
        for m in self.mesa.mods.values():
            for n, e in m.dono.items():
                if isinstance(n, ast.Assign) and isinstance(t := n.targets[0], ast.Attribute) and not (isinstance(t.value, ast.Name) and t.value.id == "self") and (a := self.quem(self.valor(t.value, e))):
                    v = self.itens(self.valor(n.value, e))
                    if t.attr in g.ferramentas:
                        for x in v:
                            self.ferramenta(a, x)
                    elif (q := dict(listas).get(t.attr)) is not None:
                        self._colegas(a, v, q)
        for c in self.todas:
            f = c.no.func
            while isinstance(f, ast.Attribute):
                if (q := dict(listas).get(f.attr) or ("passa" if "hand_off" in f.attr else None)) and (a := self.quem(self.valor(f.value, c.escopo))):
                    self._colegas(a, [y for x in self.filhas(c) for y in self._dentro(x)], q)
                    break
                f = f.value

    def _dentro(self, v: Any, fundo: int = 0) -> list[Any]:
        """Os agentes que estão em qualquer ponto de um valor."""
        v = self.abre(v)
        if fundo > 5:
            return []
        if b := self.quem(v):
            return [v] if b else []
        filhos = v if isinstance(v, list) else list(self.filhas(v)) if isinstance(v, Chamada) else []
        return [y for x in filhos for y in self._dentro(x, fundo + 1)]

    def _colegas(self, a: AgenteLido, vs: list[Any], qual: str) -> None:
        lista = getattr(a, qual)
        for v in vs:
            if (b := self.quem(v)) and b is not a and b.chave not in lista:
                lista.append(b.chave)

    def _texto(self, a: AgenteLido, v: Any, que: str) -> str:
        """Textos, listas de textos e o que uma função devolve. O que é decidido na hora fica dito."""
        v = self.abre(v)
        if isinstance(v, str):
            return v.strip()
        if isinstance(v, list):
            return "\n".join(q for x in v if (q := self._texto(a, x, que)))
        if isinstance(v, Def):
            return next((q for x in self._devolvidos(v) if (q := self._texto(a, x, que))), "") or self._falta(a, que)
        if isinstance(v, Chamada):
            if isinstance(v.func, Def) and not isinstance(v.func.no, ast.ClassDef):
                return self._texto(a, v.func, que)
            if q := next((x for x in self.filhas(v) if isinstance(x, str)), ""):
                return q.strip()
        return "" if v is None else self._falta(a, que)

    @staticmethod
    def _falta(a: AgenteLido, que: str) -> str:
        frase = f"{que} é montado enquanto o programa roda. Escreva-o de novo aqui."
        if frase not in a.faltou:
            a.faltou.append(frase)
        return ""

    def _ficha(self, a: AgenteLido, c: Chamada, args: dict[str, ast.expr]) -> None:
        g = self.gram
        conf = self.valor(args["config"], c.escopo) if g.yaml and "config" in args else {}
        conf = conf if isinstance(conf, dict) else {}
        nome = self.campo(c, args, g.nome) or next((conf[k] for k in g.nome if k in conf), None)
        var = self.variavel.get(id(c.no)) or (getattr(c.escopo.no, "name", "") if not isinstance(c.escopo.no, ast.Module) else "")
        a.nome = bonito(" ".join(nome.split())) if isinstance(nome, str) and nome.strip() else bonito(var.removeprefix("create_").removeprefix("make_").removeprefix("get_")) or "Agente"
        a.prompt = "\n\n".join(q for n in g.prompt if n in args and (q := self._texto(a, self.valor(args[n], c.escopo), "O prompt de sistema")))
        a.funcao = " ".join(self._texto(a, self.campo(c, args, g.funcao), "A função").split())
        a.modelo = self.modelo(self.campo(c, args, g.modelo))
        a.prompt = a.prompt or "\n\n".join(str(conf[k]).strip() for k in g.prompt if k in conf)
        a.funcao = a.funcao or next((" ".join(str(conf[k]).split()) for k in g.funcao if k in conf), "")
        passos = self.campo(c, args, g.passos)
        a.passos = passos if isinstance(passos, int) and not isinstance(passos, bool) and passos > 0 else 0

    def modelo(self, v: Any, fundo: int = 0) -> str:
        """O nome do LLM, como o projeto o escreve."""
        v = self.abre(v)
        if isinstance(v, str):
            m = NO_AMBIENTE.search(v)
            return f"o que estiver em {m[1]}" if m else v
        if isinstance(v, Ambiente):
            return f"o que estiver em {v.nome}"
        if isinstance(v, Chamada) and fundo < 4:
            if isinstance(v.func, Def):
                return next((q for x in self._devolvidos(v.func) if (q := self.modelo(x, fundo + 1))), "")
            args = self.args(v, ("model",))
            for n in ("model", "model_id", "id", "model_name", "deployment_name", "azure_deployment"):
                if n in args and (q := self.modelo(self.valor(args[n], v.escopo), fundo + 1)):
                    return q
        if isinstance(v, dict):
            return next((q for k in ("model", "config_list") if k in v and (q := self.modelo(v[k][0] if isinstance(v[k], list) and v[k] else v[k], fundo + 1))), "")
        return ""

    # -------------------------------------------------------- o que ele usa
    def usos(self, a: AgenteLido, c: Chamada, args: dict[str, ast.expr]) -> None:
        g = self.gram
        for nomes, lista in ((g.consulta, a.consulta), (g.passa, a.passa)):
            for n in nomes:
                for v in self.itens(self.valor(args[n], c.escopo)) if n in args else []:
                    if (b := self.quem(v)) and b is not a:
                        if b.chave not in lista:
                            lista.append(b.chave)
                    elif b is None:
                        self._sem_colega(a, v)
        for n in g.ferramentas:
            if n in args:
                for v in self.itens(self.valor(args[n], c.escopo)):
                    self.ferramenta(a, v)
        for n in g.mcp:
            for v in self.itens(self.valor(args[n], c.escopo)) if n in args else []:
                self._mcp(a, v)

    def _sem_colega(self, a: AgenteLido, v: Any) -> None:
        if isinstance(v, str) and (b := self.pelo_nome(v)):
            a.passa.append(b.chave)
        elif not isinstance(v, (int, float, bool, type(None))):
            a.faltou.append("Um dos colegas dele é escolhido enquanto o programa roda.")

    def pelo_nome(self, nome: str) -> AgenteLido | None:
        return next((q for q in self.lido.agentes if q.nome == bonito(nome)), None) or next((self.por_no[i] for i, v in self.variavel.items() if v == nome and i in self.por_no), None)

    def ferramenta(self, a: AgenteLido, v: Any) -> None:
        v = self.abre(v)
        if v is None or isinstance(v, (int, float, bool)):
            return
        if b := self.quem(v):
            if b is not a and b.chave not in a.consulta:
                a.consulta.append(b.chave)
            return
        d = self.funcao(v)
        if b := self.passagem(v) or (self.passagem(d) if d is not None else None):
            if b is not a and b.chave not in a.passa:
                a.passa.append(b.chave)
            return
        if d is not None:
            if colegas := [b for b in self.chama(d) if b is not a]:  # uma função que só chama outro agente é uma consulta
                a.consulta += [b.chave for b in colegas if b.chave not in a.consulta]
                return
            t = ferramenta(self.mesa, d, self.gram.importa, self._nome_dado(v))
        elif isinstance(v, Chamada) and self.eh_mcp(v):
            self._mcp(a, v)
            return
        elif isinstance(v, (Chamada, NaoSei)):
            pronta = isinstance(v, Chamada) and isinstance(v.func, De)
            nome = v.nome.split(".")[-1] if pronta else "Ferramenta"  # type: ignore[union-attr]
            t = solto(v.escopo, v.no, nome, f"{nome} é uma ferramenta pronta de uma biblioteca, e só funciona dentro do framework." if pronta else "A ferramenta é escolhida enquanto o programa roda.")
        else:
            nome = v.nome.split(".")[-1] if isinstance(v, De) else str(v)
            t = Trecho(nome, a.arquivo, a.linha, nome, f"{nome} é uma ferramenta pronta do framework ou de uma biblioteca.")
        if not any((q.nome, q.linha) == (t.nome, t.linha) for q in a.trechos):
            a.trechos.append(t)

    def passagem(self, v: Any) -> AgenteLido | None:
        """Uma ferramenta que entrega a conversa: ``create_handoff_tool(agent_name="x")`` ou uma função que devolve ``Command(goto="x")``."""
        if isinstance(v, Chamada) and v.sobre is None and isinstance(v.no.func, ast.Call):  # tool("passar_para_x")(f)
            fora = self.mesa.valor(v.no.func, v.escopo)
            for x in self.filhas(fora) if isinstance(fora, Chamada) else []:
                if isinstance(x, str) and PASSAR.match(x):
                    return self.pelo_nome(PASSAR.sub("", x))
        if isinstance(v, Chamada) and isinstance(n := self._nome_dado(v), str) and PASSAR.match(n):
            return self.pelo_nome(PASSAR.sub("", n))
        if isinstance(v, Chamada) and PASSAR.search(v.nome):
            return next((b for x in self.filhas(v) if isinstance(x, str) and (b := self.pelo_nome(x))), None)
        if isinstance(v, Def) and not isinstance(v.no, ast.ClassDef):
            for n in ast.walk(v.no):
                if isinstance(n, ast.keyword) and n.arg == "goto" and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                    return self.pelo_nome(n.value.value)
            if PASSAR.search(v.nome):
                return next((b for x in self._devolvidos(v) if (b := self.quem(x))), None) or self.pelo_nome(PASSAR.sub("", v.nome))
        return None

    def _nome_dado(self, v: Any) -> str:
        if isinstance(v, Chamada) and not isinstance(v.func, Def):
            n = self.args(v).get("name")
            return q if n is not None and isinstance(q := self.valor(n, v.escopo), str) else ""
        return ""

    def funcao(self, v: Any, fundo: int = 0) -> Def | None:
        """A função do projeto que está por trás de ``tool(f)``, ``FunctionTool(func=f)`` e parecidos."""
        v = self.abre(v)
        if isinstance(v, Def):
            return v
        if not isinstance(v, Chamada) or fundo > 3:
            return None
        if isinstance(v.func, Def):
            return v.func if isinstance(v.func.no, ast.ClassDef) else None
        return next((d for x in self.filhas(v) if isinstance(d := self.abre(x), Def) or (d := self.funcao(x, fundo + 1))), None)

    def chama(self, d: Def) -> list[AgenteLido]:
        """Os agentes que uma função do projeto usa por dentro."""
        e = d.escopo.mod.escopos.get(d.no)
        out: list[AgenteLido] = []
        if e is None or isinstance(d.no, ast.ClassDef):
            return out
        for n in ast.walk(d.no):
            if isinstance(n, (ast.Name, ast.Call, ast.Attribute)) and isinstance(getattr(n, "ctx", ast.Load()), ast.Load) and n in d.escopo.mod.dono:
                b = self.quem(self.valor(n, d.escopo.mod.dono[n]))
                if b and b not in out:
                    out.append(b)
        return out

    # -------------------------------------------------------- MCP
    def eh_mcp(self, c: Chamada) -> bool:
        return any(m in c.nome for m in DE_MCP) or any(isinstance(x, Chamada) and any(m in x.nome for m in DE_MCP) for x in self.filhas(c))

    def _mcp(self, a: AgenteLido, v: Any) -> None:
        """Um servidor MCP escrito no código vira o bloco. Conectar continua pedindo permissão."""
        if not isinstance(v, (Chamada, dict)):
            a.faltou.append("Um servidor MCP é escolhido enquanto o programa roda.")
            return
        achou: dict[str, Any] = {}
        self._campos(v, achou)
        nome = achou.get("name") if isinstance(achou.get("name"), str) else "Servidor MCP"
        if isinstance(achou.get("command"), str):
            resto = [x for x in achou.get("args") or [] if isinstance(x, str)] if isinstance(achou.get("args"), list) else []
            p = {"nome": nome, "transporte": "programa", "comando": " ".join(f'"{q}"' if " " in q else q for q in [achou["command"], *resto])}
        elif isinstance(u := achou.get("url") or achou.get("server_url"), str):
            p = {"nome": nome, "transporte": "endereco", "endereco": u}
        else:
            if isinstance(v, Chamada):
                a.trechos.append(solto(v.escopo, v.no, "Servidor MCP", "O endereço do servidor é decidido enquanto o programa roda. Ligue-o de novo com o bloco Servidor MCP."))
            return
        a.prontos.append(Pronto(nome, "mcp", p))

    def _campos(self, v: Any, achou: dict[str, Any], fundo: int = 0) -> None:
        v = self.abre(v)
        if fundo > 5:
            return
        if isinstance(v, dict):
            for k, x in v.items():
                if isinstance(k, str) and isinstance(x, (str, list)):
                    achou.setdefault(k, x)
                self._campos(x, achou, fundo + 1)
        elif isinstance(v, Chamada):
            for k, x in self.args(v).items():
                y = self.valor(x, v.escopo)
                if isinstance(y, (str, list)):
                    achou.setdefault(k, y)
                self._campos(y, achou, fundo + 1)
            for x in v.no.args:
                y = self.valor(x, v.escopo)
                if isinstance(y, str) and y.startswith("http"):
                    achou.setdefault("url", y)
                self._campos(y, achou, fundo + 1)

    # -------------------------------------------------------- @agente.tool
    def _por_enfeite(self) -> None:
        """Ferramentas e prompts acrescentados com um decorador sobre o próprio agente."""
        for m in self.mesa.mods.values():
            for n, e in m.dono.items():
                if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for x in n.decorator_list:
                    f = x.func if isinstance(x, ast.Call) else x
                    if isinstance(f, ast.Attribute) and (a := self.quem(self.valor(f.value, e))):
                        if "prompt" in f.attr or "instruction" in f.attr:
                            a.prompt = "\n\n".join(q for q in (a.prompt, self._texto(a, Def(n, e), "Uma parte do prompt")) if q)
                        elif "tool" in f.attr or "llm" in f.attr or "execution" in f.attr:
                            self.ferramenta(a, Def(n, e))
