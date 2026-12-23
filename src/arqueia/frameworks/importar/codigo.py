"""Uma função do projeto lido, com só o que ela precisa para rodar sozinha. Nada aqui a executa."""

from __future__ import annotations

import ast
import builtins
import re
from typing import Any

from arqueia.frameworks.importar.lido import Trecho
from arqueia.frameworks.importar.valores import Def, Escopo, Mesa, Modulo

GRANDE = 20_000  # caracteres: além disto, não é uma ferramenta, é um programa
SIMPLES = {"str": "string", "int": "integer", "float": "number", "bool": "boolean", "list": "array", "dict": "object", "List": "array", "Dict": "object"}
PADRAO = set(dir(builtins)) | {"__file__", "__name__"}


class _NaoDa(Exception):
    """O motivo de a função não rodar sozinha, em uma frase."""


def _partes(raiz: ast.AST) -> list[ast.AST]:
    """O código sem os decoradores e sem o tipo do que volta: os dois são do framework, e a função roda sem eles."""
    out, pilha = [], [raiz]
    while pilha:
        n = pilha.pop()
        out.append(n)
        fora = [*n.decorator_list, n.returns] if n is raiz and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) else []
        pilha += [x for x in ast.iter_child_nodes(n) if x not in fora]
    return out


def _usa(raiz: ast.AST) -> list[str]:
    """Os nomes de que o código precisa, na ordem, sem os que ele mesmo cria."""
    tudo = _partes(raiz)
    cria = {n.id for n in tudo if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load)}
    cria |= {n.arg for n in tudo if isinstance(n, ast.arg)} | {n.name for n in tudo if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    cria |= {(a.asname or a.name).split(".")[0] for n in tudo if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names} | {n.name for n in tudo if isinstance(n, ast.ExceptHandler) and n.name}
    return list(dict.fromkeys(n.id for n in tudo if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in cria | PADRAO))


def _instrucao(mod: Modulo, nome: str) -> ast.stmt | None:
    """A linha do arquivo, fora de funções, que dá valor ao nome."""
    for s in mod.arvore.body:
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and s.name == nome:
            return s
        alvos = s.targets if isinstance(s, ast.Assign) else [s.target] if isinstance(s, ast.AnnAssign) else []
        if any(isinstance(q, ast.Name) and q.id == nome for t in alvos for q in ast.walk(t)):
            return s
    return None


def _sem_enfeite(mod: Modulo, no: ast.stmt) -> str:
    """O texto como a pessoa escreveu, sem os decoradores."""
    linhas = mod.texto.splitlines()[no.lineno - 1 : no.end_lineno]
    recuo = len(linhas[0]) - len(linhas[0].lstrip())
    return "\n".join(l[recuo:] if not l[:recuo].strip() else l for l in linhas)


class _Junta:
    def __init__(self, mesa: Mesa, bibliotecas: tuple[str, ...]) -> None:
        self.mesa, self.bibliotecas = mesa, bibliotecas
        self.imports: list[str] = []
        self.corpo: list[str] = []
        self.vistos: set[str] = set()

    def nome(self, mod: Modulo, nome: str) -> None:
        if nome in self.vistos:
            return
        self.vistos.add(nome)
        s = _instrucao(mod, nome)
        if s is not None:
            for q in _usa(s):
                self.nome(mod, q)
            self.corpo.append(_sem_enfeite(mod, s))
        elif nome in mod.importa:
            de, la = mod.importa[nome]
            if de.split(".")[0] in self.bibliotecas:
                raise _NaoDa(f"usa {la or de}, que só existe dentro do framework")
            if self.mesa.modulo(mod, de) is not None or de.startswith("."):
                raise _NaoDa(f"usa {la or de}, de outro arquivo do projeto")
            self.imports.append(f"from {de} import {la}{f' as {nome}' if nome != la else ''}" if la else f"import {de}{f' as {nome}' if nome != de.split('.')[0] else ''}")
        else:
            raise _NaoDa(f"usa {nome}, e não achei de onde vem")


def _explicacoes(doc: str) -> dict[str, str]:
    """O que a descrição diz de cada parâmetro, nos jeitos mais usados."""
    return {m[1] or m[2]: m[3].strip() for m in re.finditer(r"(?m)^\s*(?::param (?:\w+ )?(\w+)|(\w+)(?: ?\([^)\n]*\))?)[ \t]*:[ \t]*(\S.*)$", doc)}


def _tipo(a: ast.expr | None, mod: Modulo) -> tuple[str, str, bool]:
    """(tipo, explicação, pode faltar) de uma anotação."""
    if a is None:
        return "string", "", False
    if isinstance(a, ast.Constant) and isinstance(a.value, str):
        try:
            a = ast.parse(a.value, mode="eval").body
        except SyntaxError:
            return "string", "", False
    if isinstance(a, ast.Subscript):
        nome = ast.unparse(a.value).split(".")[-1]
        partes = a.slice.elts if isinstance(a.slice, ast.Tuple) else [a.slice]
        if nome == "Annotated":
            t, _, falta = _tipo(partes[0], mod)
            textos = [q.value for p in partes[1:] for q in ([p] if isinstance(p, ast.Constant) else [k.value for k in p.keywords if k.arg == "description"] if isinstance(p, ast.Call) else []) if isinstance(q, ast.Constant) and isinstance(q.value, str)]
            return t, " ".join(textos), falta
        if nome == "Optional":
            return _tipo(partes[0], mod)[0], "", True
        return SIMPLES.get(nome, "string"), "", False
    if isinstance(a, ast.BinOp):
        lados = [a.left, a.right]
        com = [q for q in lados if not (isinstance(q, ast.Constant) and q.value is None)]
        return _tipo(com[0], mod)[0], "", len(com) < 2
    return SIMPLES.get(ast.unparse(a).split(".")[-1], "string"), "", False


def parametros(d: Def) -> list[list[Any]]:
    mod, a = d.escopo.mod, d.no.args  # type: ignore[union-attr]
    diz = _explicacoes(ast.get_docstring(d.no) or "") if not isinstance(d.no, ast.Lambda) else {}
    padroes = [None] * (len(a.posonlyargs + a.args) - len(a.defaults)) + list(a.defaults)
    out = []
    for p, q in [*zip(a.posonlyargs + a.args, padroes, strict=True), *zip(a.kwonlyargs, a.kw_defaults, strict=True)]:
        if p.arg in ("self", "cls"):
            continue
        t, como, _ = _tipo(p.annotation, mod)
        out.append([p.arg, t, q is None, como or diz.get(p.arg, "")])
    return out


def _motivo(d: Def) -> None:
    if isinstance(d.no, (ast.ClassDef, ast.Lambda)):
        raise _NaoDa("não é uma função simples")
    if isinstance(d.escopo.no, ast.ClassDef):
        raise _NaoDa("é parte de uma classe")
    if d.escopo.fora is not None:
        raise _NaoDa("foi escrita dentro de outra função")
    if d.no.args.vararg or d.no.args.kwarg:
        raise _NaoDa("aceita qualquer parâmetro, e o LLM não saberia o que mandar")


def ferramenta(mesa: Mesa, d: Def, bibliotecas: tuple[str, ...], nome: str = "") -> Trecho:
    """Uma ferramenta lida. Vem sempre desligada; ``funcao`` diz se dá para ligar (RF-1135)."""
    mod, no = d.escopo.mod, d.no
    texto = _sem_enfeite(mod, no) if isinstance(no, ast.stmt) else mod.trecho(no)
    como = " ".join((ast.get_docstring(no) or "").split("\n\n")[0].split()) if not isinstance(no, ast.Lambda) else ""
    t = Trecho(nome or d.nome or "função", mod.arquivo, no.lineno, texto[:GRANDE], "É código em Python. Vem desligado: leia e autorize para usar.", como[:400])
    try:
        _motivo(d)
        j = _Junta(mesa, bibliotecas)
        j.vistos.add(d.nome)
        for n in _usa(no):
            j.nome(mod, n)
        tudo = "\n".join(["from __future__ import annotations", "", *dict.fromkeys(j.imports)]) + "\n\n" + "\n\n\n".join([*j.corpo, texto]) + "\n"
        if len(tudo) > GRANDE:
            raise _NaoDa("é grande demais")
        ast.parse(tudo)
        t.codigo, t.funcao, t.parametros = tudo, d.nome, parametros(d)
    except _NaoDa as e:
        t.motivo = f"Não dá para usar aqui: {e}."
    except (SyntaxError, RecursionError):
        t.motivo = "Não dá para usar aqui: o trecho não se sustenta sozinho."
    return t


def solto(e: Escopo, no: ast.AST, nome: str, motivo: str) -> Trecho:
    return Trecho(nome, e.mod.arquivo, getattr(no, "lineno", 1), (e.mod.trecho(no) or nome)[:GRANDE], motivo)
