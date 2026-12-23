"""Quanto vale uma expressão de Python, até onde dá para saber sem executar.

O que não dá vira ``NaoSei``, que lembra de onde veio: quem chama decide se mostra o trecho à pessoa.
"""

from __future__ import annotations

import ast
import builtins
import posixpath
import textwrap
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

FUNDO = 40  # nomes que apontam para nomes: além disso, é volta ou código feito para confundir
Por = Callable[[str, int, ast.AST, str], None]
PADROES = set(dir(builtins))


@dataclass(eq=False)
class Escopo:
    """Onde um nome é procurado: na função, na de fora e no arquivo."""

    mod: Modulo
    no: ast.AST
    fora: Escopo | None = None
    nomes: dict[str, list[tuple[int, ast.AST, str]]] = field(default_factory=dict)  # nome → (linha, o que é, como foi dado)


@dataclass(eq=False)
class Modulo:
    arquivo: str
    texto: str
    arvore: ast.Module
    raiz: Escopo = field(init=False)
    escopos: dict[ast.AST, Escopo] = field(default_factory=dict)
    dono: dict[ast.AST, Escopo] = field(default_factory=dict)  # cada chamada → o escopo em que ela está
    importa: dict[str, tuple[str, str]] = field(default_factory=dict)  # nome aqui → (módulo, nome lá)

    def __post_init__(self) -> None:
        self.raiz = Escopo(self, self.arvore)
        _nomes(self, self.raiz)

    def trecho(self, no: ast.AST) -> str:
        return ast.get_source_segment(self.texto, no) or ""


@dataclass(eq=False)
class NaoSei:
    no: ast.AST
    escopo: Escopo


@dataclass(eq=False)
class Def:
    """Uma função ou classe do projeto."""

    no: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.Lambda
    escopo: Escopo  # onde ela foi escrita

    @property
    def nome(self) -> str:
        return getattr(self.no, "name", "")


@dataclass(eq=False)
class De:
    """Algo que vem de uma biblioteca, pelo nome completo."""

    nome: str


@dataclass(eq=False)
class Chamada:
    """Uma chamada que não foi feita. ``func``: a quem; ``sobre``: em ``x.metodo()``, o que é ``x``."""

    no: ast.Call
    escopo: Escopo
    func: Any
    sobre: ast.expr | None = None

    @property
    def nome(self) -> str:
        """O nome completo de quem é chamado, ou só o método."""
        return self.func.nome if isinstance(self.func, (De, Def)) else self.no.func.attr if isinstance(self.no.func, ast.Attribute) else ""


@dataclass
class Ambiente:
    """Uma variável do sistema: só se sabe o nome dela."""

    nome: str


def _alvos(t: ast.AST) -> Iterator[ast.AST]:
    if isinstance(t, (ast.Tuple, ast.List)):
        for x in t.elts:
            yield from _alvos(x)
    else:
        yield t


def _entradas(e: Escopo, por: Por) -> list[ast.AST]:
    """Os parâmetros viram nomes, e volta o que há dentro do escopo."""
    if not isinstance(e.no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        return list(e.no.body) if isinstance(e.no, ast.ClassDef) else list(ast.iter_child_nodes(e.no))
    a = e.no.args
    padroes = [None] * (len(a.posonlyargs + a.args) - len(a.defaults)) + list(a.defaults)
    for p, d in [*zip(a.posonlyargs + a.args, padroes, strict=True), *zip(a.kwonlyargs, a.kw_defaults, strict=True)]:
        por(p.arg, 0, d or p, "padrão" if d else "parâmetro")
    return [e.no.body] if isinstance(e.no, ast.Lambda) else list(e.no.body)


def _importados(mod: Modulo, n: ast.Import | ast.ImportFrom) -> None:
    for x in n.names:
        if isinstance(n, ast.Import):
            mod.importa[x.asname or x.name.split(".")[0]] = (x.name if x.asname else x.name.split(".")[0], "")
        else:
            mod.importa[x.asname or x.name] = ("." * n.level + (n.module or ""), x.name)


def _dados(n: ast.AST, por: Por) -> None:
    """Os nomes que uma instrução cria."""
    if isinstance(n, ast.Assign):
        for t in n.targets:
            _atribuir(por, t, n.value, n.lineno)
    elif isinstance(n, (ast.AnnAssign, ast.NamedExpr)) and n.value is not None:
        _atribuir(por, n.target, n.value, n.lineno)
    elif isinstance(n, (ast.With, ast.AsyncWith)):
        for i in n.items:
            if i.optional_vars is not None:
                _atribuir(por, i.optional_vars, i.context_expr, n.lineno)
    elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
        for t in _alvos(n.target):
            if isinstance(t, ast.Name):
                por(t.id, getattr(n, "lineno", t.lineno), t, "parâmetro")


def _nomes(mod: Modulo, e: Escopo) -> None:
    """Anota onde cada nome nasce, em uma passada só."""

    def por(nome: str, linha: int, no: ast.AST, como: str) -> None:
        e.nomes.setdefault(nome, []).append((linha, no, como))

    fila = _entradas(e, por)
    while fila:
        n = fila.pop()
        mod.dono[n] = e
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            if not isinstance(n, ast.Lambda):
                por(n.name, n.lineno, n, "def")
                fila += [*n.decorator_list, *(n.bases if isinstance(n, ast.ClassDef) else [])]
            mod.escopos[n] = Escopo(mod, n, e)
            _nomes(mod, mod.escopos[n])
            continue
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            _importados(mod, n)
        _dados(n, por)
        fila += list(ast.iter_child_nodes(n))


def _atribuir(por: Por, t: ast.AST, v: ast.AST, linha: int) -> None:
    if isinstance(t, ast.Name):
        por(t.id, linha, v, "valor")
    elif isinstance(t, (ast.Tuple, ast.List)) and isinstance(v, (ast.Tuple, ast.List)) and len(t.elts) == len(v.elts):
        for a, b in zip(t.elts, v.elts, strict=True):
            _atribuir(por, a, b, linha)
    elif isinstance(t, (ast.Tuple, ast.List)) and isinstance(v, (ast.Call, ast.Await)):  # ``a, b = criar()``: cada nome é um item do que volta
        for i, a in enumerate(t.elts):
            if isinstance(a, ast.Name):
                por(a.id, linha, ast.copy_location(ast.Subscript(v, ast.copy_location(ast.Constant(i), v), ast.Load()), v), "item")


def _arvore(t: str) -> ast.Module:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # os avisos são sobre o código da pessoa, e não interessam aqui
        return ast.parse(t)


TEXTO = ("strip", "lstrip", "rstrip", "lower", "upper", "title", "replace", "removeprefix", "removesuffix")


class Mesa:
    """O projeto inteiro aberto: cada arquivo e o que cada nome quer dizer nele."""

    def __init__(self, arquivos: dict[str, str], ignora: frozenset[str] = frozenset()) -> None:
        """``ignora``: nomes que valem texto vazio, como as regras que a própria Arqueia acrescenta ao gerar."""
        self.arquivos, self.ignora = arquivos, ignora
        self.mods: dict[str, Modulo] = {}
        self.falhas: list[tuple[str, str]] = []
        self.sabidos: dict[tuple[int, int, int], Any] = {}  # sem isto, x = f(x, x) repetido dobraria a conta a cada linha
        for a, t in arquivos.items():
            if a.endswith(".py"):
                try:
                    self.mods[a] = Modulo(a, t, _arvore(t))
                except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
                    self.falhas.append((a, f"linha {e.lineno}: {e.msg}" if isinstance(e, SyntaxError) else "o código é fundo demais para ler"))

    # -------------------------------------------------------- nomes
    def modulo(self, de: Modulo, nome: str) -> Modulo | None:
        """O arquivo do projeto que um ``import`` aponta. As bibliotecas não estão aqui, e não são procuradas."""
        pontos = len(nome) - len(nome.lstrip("."))
        partes = [p for p in nome.lstrip(".").split(".") if p]
        base = posixpath.dirname(de.arquivo)
        if pontos:
            for _ in range(pontos - 1):
                base = posixpath.dirname(base)
            bases = [base]
        else:
            bases = [base]
            while base:
                base = posixpath.dirname(base)
                bases.append(base)
            bases += ["/".join(q for q in (b, "src") if q) for b in list(bases)]
        for b in bases:
            alvo = "/".join(q for q in (b, *partes) if q)
            for a in (f"{alvo}.py", f"{alvo}/__init__.py" if alvo else "__init__.py"):
                if a in self.mods and self.mods[a] is not de:
                    return self.mods[a]
        return None

    def _importado(self, mod: Modulo, nome: str, fundo: int) -> Any:
        de, la = mod.importa[nome]
        if not la:
            m = self.modulo(mod, de)
            return m or De(de)
        m = self.modulo(mod, de)
        if m is not None and (la in m.raiz.nomes or la in m.importa):
            return self.nome(la, m.raiz, 1 << 30, fundo + 1)
        sub = self.modulo(mod, f"{de}{'' if de.endswith('.') else '.'}{la}")
        return sub or De(f"{de}.{la}".lstrip("."))

    def nome(self, nome: str, e: Escopo, linha: int, fundo: int = 0) -> Any:
        """O valor de um nome visto de ``e``, na linha ``linha``."""
        if nome in self.ignora:
            return ""
        aqui: Escopo | None = e
        while aqui is not None:
            ls = aqui.nomes.get(nome)
            if ls and not (aqui is not e and isinstance(aqui.no, ast.ClassDef)):
                ls = sorted(ls, key=lambda q: q[0])
                antes = [q for q in ls if q[0] < linha] if aqui is e else ls
                l, no, como = (antes or ls)[-1]
                if como == "parâmetro" or fundo > FUNDO:
                    return NaoSei(no, aqui)
                if como == "def":
                    return Def(no, aqui)  # type: ignore[arg-type]
                return self.valor(no, aqui, fundo + 1, l)
            aqui = aqui.fora
        if nome in e.mod.importa:
            return self._importado(e.mod, nome, fundo)
        return De(nome) if nome in PADROES else None

    # -------------------------------------------------------- expressões
    def valor(self, no: ast.AST | None, e: Escopo, fundo: int = 0, linha: int | None = None) -> Any:
        """``linha``: um nome dado de novo, como em ``x = x + 1``, vale o que valia antes dela."""
        if no is None:
            return None
        if fundo > FUNDO:
            return NaoSei(no, e)
        l = linha if linha is not None else getattr(no, "lineno", 0) + 1
        chave = (id(no), id(e), l)
        if chave not in self.sabidos:
            f = getattr(self, f"_{type(no).__name__}", None)
            self.sabidos[chave] = NaoSei(no, e)  # um nome que depende dele mesmo
            self.sabidos[chave] = f(no, e, fundo + 1, l) if f else NaoSei(no, e)
        return self.sabidos[chave]

    def _Constant(self, n: ast.Constant, *_: Any) -> Any:
        return n.value

    def _Await(self, n: ast.Await, e: Escopo, fundo: int, l: int) -> Any:
        return self.valor(n.value, e, fundo, l)

    def _Starred(self, n: ast.Starred, e: Escopo, fundo: int, l: int) -> Any:
        return self.valor(n.value, e, fundo, l)

    def _Name(self, n: ast.Name, e: Escopo, fundo: int, l: int) -> Any:
        v = self.nome(n.id, e, l, fundo)
        return NaoSei(n, e) if v is None and n.id not in ("None",) else v

    def _Lambda(self, n: ast.Lambda, e: Escopo, *_: Any) -> Any:
        return Def(n, e)

    def _List(self, n: Any, e: Escopo, fundo: int, l: int) -> list[Any]:
        out: list[Any] = []
        for x in n.elts:
            v = self.valor(x, e, fundo, l)
            out += v if isinstance(x, ast.Starred) and isinstance(v, list) else [v]
        return out

    _Tuple = _Set = _List

    def _Dict(self, n: ast.Dict, e: Escopo, fundo: int, l: int) -> dict[Any, Any]:
        out: dict[Any, Any] = {}
        for k, x in zip(n.keys, n.values, strict=True):
            v = self.valor(x, e, fundo, l)
            if k is None:
                out |= v if isinstance(v, dict) else {}
                continue
            c = self.valor(k, e, fundo, l)
            out[c if isinstance(c, (str, int, float, bool, type(None))) else e.mod.trecho(k)] = v
        return out

    def _JoinedStr(self, n: ast.JoinedStr, e: Escopo, fundo: int, l: int) -> str:
        """O que não dá para saber fica escrito como ``{nome}``, à vista."""
        out = []
        for p in n.values:
            if isinstance(p, ast.Constant):
                out.append(str(p.value))
            elif isinstance(p, ast.FormattedValue):
                v = self.valor(p.value, e, fundo, l)
                out.append(str(v) if isinstance(v, (str, int, float)) else "{" + e.mod.trecho(p.value) + "}")
        return "".join(out)

    def _BinOp(self, n: ast.BinOp, e: Escopo, fundo: int, l: int) -> Any:
        a, b = self.valor(n.left, e, fundo, l), self.valor(n.right, e, fundo, l)
        if isinstance(n.op, ast.Add):
            if isinstance(a, str) or isinstance(b, str):
                return "".join(q if isinstance(q, str) else "{" + e.mod.trecho(w) + "}" for q, w in ((a, n.left), (b, n.right)))
            if isinstance(a, list) or isinstance(b, list):
                return [*(a if isinstance(a, list) else [a]), *(b if isinstance(b, list) else [b])]
        if isinstance(n.op, ast.BitOr) and isinstance(a, dict) and isinstance(b, dict):
            return a | b
        return NaoSei(n, e)

    def _IfExp(self, n: ast.IfExp, e: Escopo, fundo: int, l: int) -> Any:
        return self.valor(n.body, e, fundo, l)

    def _BoolOp(self, n: ast.BoolOp, e: Escopo, fundo: int, l: int) -> Any:
        vs = [self.valor(x, e, fundo, l) for x in n.values]
        return next((v for v in vs if isinstance(v, (str, int, float, list, dict)) and v), vs[0])

    def _Subscript(self, n: ast.Subscript, e: Escopo, fundo: int, l: int) -> Any:
        a, i = self.valor(n.value, e, fundo, l), self.valor(n.slice, e, fundo, l)
        if isinstance(a, De) and a.nome == "os.environ" and isinstance(i, str):
            return Ambiente(i)
        if isinstance(a, dict) and isinstance(i, (str, int)) and i in a or isinstance(a, list) and isinstance(i, int) and -len(a) <= i < len(a):
            return a[i]
        if isinstance(a, De) and a.nome.split(".")[-1][:1].isupper() or isinstance(a, Def) and isinstance(a.no, ast.ClassDef):
            return a  # ``Agente[Contexto]``: o tipo entre colchetes não muda quem é
        return NaoSei(n, e)

    def _Attribute(self, n: ast.Attribute, e: Escopo, fundo: int, l: int) -> Any:
        a = self.valor(n.value, e, fundo, l)
        if isinstance(a, Modulo):
            return self.nome(n.attr, a.raiz, 1 << 30, fundo) if n.attr in a.raiz.nomes or n.attr in a.importa else self.modulo(a, f".{n.attr}") or NaoSei(n, e)
        if isinstance(a, De):
            return De(f"{a.nome}.{n.attr}")
        if isinstance(a, Chamada) and isinstance(a.func, Def) and isinstance(a.func.no, ast.ClassDef) and n.attr in getattr(a.func.escopo.mod.escopos.get(a.func.no), "nomes", ()):
            a = a.func  # um objeto de uma classe do projeto
        if isinstance(a, Def) and isinstance(a.no, ast.ClassDef) and (c := a.escopo.mod.escopos.get(a.no)) and n.attr in c.nomes:
            return self.nome(n.attr, c, 1 << 30, fundo)
        return NaoSei(n, e)

    def _Call(self, n: ast.Call, e: Escopo, fundo: int, l: int) -> Any:
        if isinstance(n.func, ast.Attribute) and (t := self._de_texto(n, e, fundo, l)) is not None:
            return t
        f = self.valor(n.func, e, fundo, l)
        if isinstance(f, De):
            if f.nome in ("os.getenv", "os.environ.get"):
                a = [self.valor(x, e, fundo, l) for x in n.args]
                return a[1] if len(a) > 1 and isinstance(a[1], str) else Ambiente(str(a[0])) if a and isinstance(a[0], str) else NaoSei(n, e)
            if f.nome in ("textwrap.dedent", "inspect.cleandoc") and n.args and isinstance(t := self.valor(n.args[0], e, fundo, l), str):
                return textwrap.dedent(t).strip()
            if f.nome in ("str", "list", "tuple") and len(n.args) == 1 and not isinstance(t := self.valor(n.args[0], e, fundo, l), (NaoSei, Chamada)):
                return t
        return Chamada(n, e, f, n.func.value if isinstance(n.func, ast.Attribute) else None)

    def _de_texto(self, n: ast.Call, e: Escopo, fundo: int, l: int) -> Any:
        """Contas simples com textos, e a leitura de um arquivo que veio junto no projeto."""
        assert isinstance(n.func, ast.Attribute)
        m = n.func.attr
        if m in ("read", "read_text"):
            return self._arquivo(n, e, fundo, l)
        if m not in (*TEXTO, "join", "format"):
            return None
        a = self.valor(n.func.value, e, fundo, l)
        if not isinstance(a, str):
            return None
        args = [self.valor(x, e, fundo, l) for x in n.args]
        if m == "join" and args and isinstance(args[0], list) and all(isinstance(x, str) for x in args[0]):
            return a.join(args[0])
        if m == "format":
            for k in n.keywords:
                v = self.valor(k.value, e, fundo, l)
                a = a.replace("{" + str(k.arg) + "}", str(v)) if isinstance(v, (str, int, float)) else a
            return a
        return getattr(a, m)(*args) if m in TEXTO and all(isinstance(x, str) for x in args) and len(args) <= 2 and (m != "replace" or len(args) == 2) else None

    def _arquivo(self, n: ast.Call, e: Escopo, fundo: int, l: int) -> str | None:
        """``open("prompt.md").read()``: o texto está no projeto, então dá para trazer."""
        nomes = [x.value for x in ast.walk(n.func) if isinstance(x, ast.Constant) and isinstance(x.value, str) and "." in x.value]
        if len(nomes) != 1:
            return None
        alvo = posixpath.normpath(nomes[0].replace("\\", "/")).lstrip("./")
        perto = posixpath.normpath(posixpath.join(posixpath.dirname(e.mod.arquivo), alvo))
        achou = [a for a in self.arquivos if a == perto] or [a for a in self.arquivos if a.endswith(f"/{alvo}") or a == alvo]
        return self.arquivos[achou[0]] if len(achou) >= 1 else None

    # -------------------------------------------------------- chamadas
    def args(self, c: Chamada, posicoes: tuple[str, ...] = ()) -> dict[str, ast.expr]:
        """Os argumentos por nome. ``posicoes``: como se chamam os que vêm sem nome."""
        out = {nome: x for nome, x in zip(posicoes, c.no.args, strict=False) if not isinstance(x, ast.Starred)}
        for k in c.no.keywords:
            if k.arg:
                out[k.arg] = k.value
            elif isinstance(k.value, (ast.Name, ast.Dict)):  # **opcoes, quando as opções estão escritas no código
                d = k.value if isinstance(k.value, ast.Dict) else next((q[1] for q in reversed(self._achar(k.value.id, c.escopo))), None)
                if isinstance(d, ast.Dict):
                    out |= {q.value: w for q, w in zip(d.keys, d.values, strict=True) if isinstance(q, ast.Constant) and isinstance(q.value, str)}
        return out

    def _achar(self, nome: str, e: Escopo | None) -> list[tuple[int, ast.AST, str]]:
        while e is not None:
            if nome in e.nomes:
                return e.nomes[nome]
            e = e.fora
        return []

    def chamadas(self) -> Iterator[Chamada]:
        """Todas as chamadas do projeto, na ordem em que aparecem."""
        for m in self.mods.values():
            for n in sorted((n for n in m.dono if isinstance(n, ast.Call)), key=lambda n: (n.lineno, n.col_offset)):
                f = self.valor(n.func, m.dono[n])
                yield Chamada(n, m.dono[n], f, n.func.value if isinstance(n.func, ast.Attribute) else None)

    def devolve(self, d: Def) -> list[tuple[ast.expr, Escopo]]:
        """O que uma função do projeto devolve."""
        e = d.escopo.mod.escopos.get(d.no)
        if e is None or isinstance(d.no, ast.ClassDef):
            return []
        if isinstance(d.no, ast.Lambda):
            return [(d.no.body, e)]
        return [(n.value, e) for n, q in d.escopo.mod.dono.items() if q is e and isinstance(n, ast.Return) and n.value is not None]
