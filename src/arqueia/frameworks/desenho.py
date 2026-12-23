"""Do canvas para o desenho que os tradutores leem: agentes, relações, ferramentas em Python e o que não pode sair daqui."""

from __future__ import annotations

import ast
import csv
import io
import json
import keyword
import re
import sys
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from arqueia.abertos import fichas
from arqueia.abertos.modelos import ABERTO, e_aberto
from arqueia.agente.ferramentas import OPS, Ferramenta, montar, mostrar, nome_tecnico
from arqueia.dominio.grafo import Grafo, No
from arqueia.dominio.tabela import Tabela, valor
from arqueia.equipe import contrato as ct
from arqueia.erros import ErroArqueia
from arqueia.exportar import ficha as fc
from arqueia.familias.tabela.explicar import tipico
from arqueia.frameworks.contrato import Agente, Desenho, Funcao, Llm, Nota, Param

if TYPE_CHECKING:
    from arqueia.servico.fluxo import Fluxo

MUITOS = 24  # acima disto, a lista de valores não cabe na assinatura da função
USADAS = {"ferramentas", "conversa", "caminhos", "conversar", "mensagem", "perguntar", "passar", "vale", "abertos", "percorrer", "llm", "os", "sys", "main", "equipe", "grafo", "tool", "agente", "pedido", "texto", "resposta", "time", "json", "asyncio", "inicio", "fim", "trabalhar", "run", "agents"}


def nome_livre(nome: str, usados: set[str], antes: str = "agente") -> str:
    n = nome_tecnico(nome)
    if n in USADAS or keyword.iskeyword(n) or n[0].isdigit():
        n = f"{antes}_{n}"
    base, k = n, 2
    while n in usados:
        n, k = f"{base}_{k}", k + 1
    usados.add(n)
    return n


EM_PYTHON = {"string": "str", "integer": "int", "number": "float", "boolean": "bool", "array": "list", "object": "dict"}


def bibliotecas(codigo: str) -> list[str]:
    """O que o código importa e que não vem com o Python."""
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError):
        return []
    nomes = [a.name for n in ast.walk(arvore) if isinstance(n, ast.Import) for a in n.names] + [n.module or "" for n in ast.walk(arvore) if isinstance(n, ast.ImportFrom)]
    return sorted({q for n in nomes if (q := n.split(".")[0]) and q not in sys.stdlib_module_names})


def _texto(t: Any) -> str:
    return json.dumps(str(t), ensure_ascii=False)


# ------------------------------------------------------------ ferramentas
def _params_do_modelo(preparo: list[dict[str, Any]]) -> tuple[list[Param], str]:
    ps, caso, usados = [], [], set()
    for p in preparo:
        n = nome_livre(p["coluna"], usados, "coluna")
        if p["tipo"] == "numero":
            t, como = "float | None", p["coluna"]
        elif len(p["valores"]) <= MUITOS:
            t, como = f"Literal[{', '.join(_texto(v) for v in p['valores'])}] | None", p["coluna"]
        else:
            t, como = "str | None", f"{p['coluna']}, como {', '.join(map(str, p['valores'][:3]))}"
        ps.append(Param(n, t, "None", f"{como}. Pode faltar"))
        caso.append(f"{_texto(p['coluna'])}: {n}")
    return ps, "{" + ", ".join(caso) + "}"


def _csv(t: Tabela) -> str:
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(t.nomes)
    for i in range(t.n):
        w.writerow(["" if v is None else v for v in t.linha(i).values()])
    return s.getvalue()


class _Oficina:
    """Transforma as ferramentas da Arqueia em funções, uma por bloco, mesmo quando vários agentes usam a mesma."""

    def __init__(self, d: Desenho, na_arqueia: dict[str, str] | None) -> None:
        self.d, self.na_arqueia = d, na_arqueia
        self.feitas: dict[tuple[str, str], str] = {}
        self.nomes: set[str] = set()
        self.pastas: set[str] = set()
        self.memorias: dict[str, str] = {}

    def funcao(self, f: Ferramenta) -> str | None:
        k = (f.no, f.tipo)
        if k not in self.feitas:
            nova = self._fazer(f)
            if nova is None:
                return None
            nova.nome = nome_livre(nova.nome, self.nomes, "usar")
            self.d.funcoes.append(nova)
            self.feitas[k] = nova.nome
        return self.feitas[k]

    def _fazer(self, f: Ferramenta) -> Funcao | None:
        feitas: dict[str, Callable[[Ferramenta], Funcao]] = {"tabela": self._tabela, "caso": self._caso, "serie": self._serie, "texto": self._escrever, "guardar": self._memoria, "lembrar": self._memoria, "grafo": self._fatos, "comparar": self._comparar}
        if f.tipo == "texto" and f.dado.modelo.get("midia"):
            self.d.notas.append(Nota("nao", f.rotulo, "Um SLM que cria imagens, sons ou vídeos não entra como ferramenta. Leve-o em Usar fora.", [f.no]))
            return None
        return feitas[f.tipo](f)

    def trazida(self, n: No) -> str:
        """Código de fora que a pessoa ligou: vai como um arquivo próprio, sem mudar uma letra."""
        k = (n.id, "codigo")
        if k not in self.feitas:
            p, mod = n.params, nome_livre(f"trazida {n.rotulo}", self.pastas, "trazida")
            self.d.trazidos[mod] = str(p["codigo"])
            ps = [Param(str(q), EM_PYTHON.get(str(t), "str") + ("" if falta else " | None"), None if falta else "None", str(como)) for q, t, falta, como in sorted(p["parametros"], key=lambda q: not q[2])]
            x = Funcao(nome_livre(n.rotulo, self.nomes, "usar"), n.id, n.rotulo, str(p["como"]) or n.rotulo, ps, [f"return trazidas.usar({', '.join([f'{mod}.{p['funcao']}', *(f'{q.nome}={q.nome}' for q in ps)])})"], ("trazidas", mod))
            self.d.funcoes.append(x)
            self.feitas[k] = x.nome
            if fora := bibliotecas(str(p["codigo"])):
                self.d.notas.append(Nota("parecido", n.rotulo, f"Usa {_lista(fora)}. Confira se está em requirements.txt e acrescente o que faltar.", [n.id]))
        return self.feitas[k]

    def _tabela(self, f: Ferramenta) -> Funcao:
        t: Tabela = f.dado
        arq = f"{nome_livre(f.rotulo, self.pastas, 'tabela')}.csv"
        self.d.dados[arq] = _csv(t)
        self.d.origem[f.no] = arq
        self.d.notas.append(Nota("parecido", f.rotulo, f"Vai uma cópia da tabela como ela está agora, com {t.n} {'linha' if t.n == 1 else 'linhas'}. Mudanças feitas aqui depois não chegam lá.", [f.no]))
        ps = [
            Param("filtros", "list[str] | None", "None", f'condições como "{t.nomes[0]} = {mostrar(valor(t.col[t.nomes[0]][0])) if t.n else "valor"}". Sinais: = > < >= <='),
            Param("conta", f"Literal[{', '.join(_texto(o) for o in OPS)}]", '"listar"', "listar mostra os valores; contar diz só quantas linhas há"),
            Param("coluna", "str", '""', "a coluna da conta"), Param("ordenar_por", "str", '""', "a coluna que dá a ordem"), Param("do_maior", "bool", "False", "True: do maior para o menor"),
        ]
        return Funcao(nome_tecnico("consultar", f.rotulo), f.no, f.rotulo, f.como, ps, [f"return tabelas.consultar({_texto(arq)}, filtros, conta, coluna, ordenar_por, do_maior)"], ("tabelas",))

    def _modelo(self, f: Ferramenta) -> str:
        """A pasta do modelo dentro do projeto gerado."""
        m, nome = f.dado, nome_livre(f.rotulo, self.pastas, "modelo")
        if self.na_arqueia is None:
            self.d.modelos[nome] = (f.no, m.ficha, m.prompt)
            leva = fc.leva_dados(m.ficha)
            self.d.notas.append(Nota("igual", f.rotulo, "O modelo treinado vai junto e faz as mesmas contas." + (f" {leva}" if leva else ""), [f.no]))
        return nome

    def _servido(self, f: Ferramenta) -> str | None:
        if self.na_arqueia is None:
            return None
        nome = self.na_arqueia.get(f.no)
        if not nome:
            raise ErroArqueia(f"{f.rotulo} não está no serviço local. Marque este modelo em Serviço local ou leve os modelos junto.")
        if not any(n.assunto == f.rotulo for n in self.d.notas):
            self.d.notas.append(Nota("parecido", f.rotulo, "O projeto chama este modelo na Arqueia. Ela precisa estar aberta, com o serviço local ligado.", [f.no]))
        return nome

    def _caso(self, f: Ferramenta) -> Funcao:
        ps, caso = _params_do_modelo(f.dado.modelo["preparo"])
        if nome := self._servido(f):
            corpo, usa = [f"caso = {caso}", f"return arqueia.prever_caso({_texto(nome)}, {_texto(f.dado.modelo['alvo'])}, caso, {json.dumps(tipico(f.dado.modelo['preparo']), ensure_ascii=False)})"], ("arqueia",)
        else:
            corpo, usa = [f"return treinados.prever_caso({_texto(self._modelo(f))}, {caso})"], ("treinados",)
        return Funcao(nome_tecnico("prever", f.rotulo), f.no, f.rotulo, f.como, ps, corpo, usa)

    def _serie(self, f: Ferramenta) -> Funcao:
        ps = [Param("periodos", "int", str(len(f.dado.modelo["frente"])), "quantas linhas trazer. Sem isso, vêm todas")]
        if nome := self._servido(f):
            dias = json.dumps([str(q) for q in f.dado.modelo["nomes_frente"]], ensure_ascii=False)
            corpo, usa = f"return arqueia.prever_periodos({_texto(nome)}, {dias}, periodos)", ("arqueia",)
        else:
            corpo, usa = f"return treinados.prever_periodos({_texto(self._modelo(f))}, periodos)", ("treinados",)
        return Funcao(nome_tecnico("prever", f.rotulo), f.no, f.rotulo, f.como, ps, [corpo], usa)

    def _escrever(self, f: Ferramenta) -> Funcao:
        if nome := self._servido(f):
            corpo, usa = f"return arqueia.continuar_texto({_texto(nome)}, comeco)", ("arqueia",)
        else:
            corpo, usa = f"return treinados.continuar_texto({_texto(self._modelo(f))}, comeco)", ("treinados",)
        return Funcao(nome_tecnico("escrever", f.rotulo), f.no, f.rotulo, f.como, [Param("comeco", "str", None, "o começo do texto")], [corpo], usa)

    def _memoria(self, f: Ferramenta) -> Funcao:
        """Guardar e ler são duas ferramentas do mesmo bloco, sobre o mesmo arquivo."""
        if f.no not in self.memorias:
            self.memorias[f.no] = arq = f"{nome_livre(f.rotulo, self.pastas, 'memoria')}.json"
            self.d.dados[arq] = json.dumps(f.dado, ensure_ascii=False, indent=1)
            self.d.notas.append(Nota("parecido", f.rotulo, "A memória vira um arquivo no projeto, com o que ela tem agora. O que o agente guardar lá não volta para cá.", [f.no]))
        arq = _texto(self.memorias[f.no])
        if f.tipo == "guardar":
            return Funcao(nome_tecnico("guardar", f.rotulo), f.no, f.rotulo, f.como, [Param("texto", "str", None, "o que guardar")], [f"return memoria.guardar({arq}, texto)"], ("memoria",))
        return Funcao(nome_tecnico("ler", f.rotulo), f.no, f.rotulo, f.como, [], [f"return memoria.ler({arq})"], ("memoria",))

    def _fatos(self, f: Ferramenta) -> Funcao:
        arq = f"{nome_livre(f.rotulo, self.pastas, 'fatos')}.json"
        self.d.dados[arq] = json.dumps(f.dado, ensure_ascii=False, indent=1)
        return Funcao(nome_tecnico("perguntar", f.rotulo), f.no, f.rotulo, f.como, [Param("sobre", "str", None, "de quem ou de que se quer saber")], [f"return memoria.fatos_sobre({_texto(arq)}, sobre)"], ("memoria",))

    def _comparar(self, f: Ferramenta) -> Funcao:
        texto = f.usar({})
        self.d.notas.append(Nota("parecido", f.rotulo, "Vai o resultado da comparação de agora, como texto.", [f.no]))
        return Funcao(nome_tecnico("comparacao", f.rotulo), f.no, f.rotulo, f.como, [], [f"return {_texto(texto)}"])


# ------------------------------------------------------------ montar
def _no_ollama(ref: str) -> str:
    """O nome pelo qual o Ollama baixa o mesmo arquivo. Vazio quando o modelo só existe aqui."""
    if not e_aberto(ref):
        return ref
    k, _, arq = ref.removeprefix(ABERTO).partition("/")
    q, bits = fichas.arquivos().get(k), re.search(r"(I?Q\d\w*|BF16|F16|F32)\.gguf$", arq, re.I)
    return f"hf.co/{q['repo']}:{bits[1]}" if q and bits else ""


def _llms(d: Desenho, g: Grafo, agentes: list[tuple[Agente, No | None]]) -> None:
    por: dict[str, Llm] = {}
    sem: list[Agente] = []
    for a, nucleo in agentes:
        k = str(nucleo.params["modelo"]) if nucleo is not None and nucleo.tipo == "llm" else ""
        if nucleo is None or nucleo.tipo != "llm":
            sem.append(a)
        if k not in por:
            n = len(por) + 1
            por[k] = Llm(nucleo.id if nucleo else a.no, "llm" if n == 1 else f"llm_{n}", "LLM_MODELO" if n == 1 else f"LLM_MODELO_{n}", _no_ollama(k), nucleo.rotulo if nucleo and k else "")
        a.llm = por[k].var
    d.llms = list(por.values())
    if sem:
        d.notas.append(Nota("parecido", "Quem decide", f"{_lista([a.nome for a in sem])} {'decide' if len(sem) == 1 else 'decidem'} aqui com um SLM ou com regras. Nos frameworks, quem decide é um LLM. Diga qual no arquivo .env.", [a.no for a in sem]))


def _lista(l: list[str]) -> str:
    return l[0] if len(l) == 1 else f"{', '.join(l[:-1])} e {l[-1]}"


def _trazidos(d: Desenho, g: Grafo, no: str, ligado: Callable[[No], bool]) -> list[No]:
    """O código que veio de outro projeto. Só vai adiante o que a pessoa leu e ligou."""
    out = []
    for n in g.filhos(no):
        if n.tipo == "codigo" and n.id in g.usados(no):
            if ligado(n):
                out.append(n)
            else:
                d.notas.append(Nota("nao", n.rotulo, "É código trazido de outro projeto e está desligado. Leia e ligue em Detalhes, se quiser que ele vá." if n.params["funcao"] else "É código que não funciona fora do projeto de onde veio.", [n.id]))
    return out


def _fora(d: Desenho, g: Grafo, no: str) -> None:
    for n in g.filhos(no):
        if n.id in g.usados(no) and n.tipo in ("mcp", "a2a"):
            d.notas.append(Nota("nao", n.rotulo, "O endereço e as permissões ficam aqui. Ligue este servidor ou agente de novo no framework, com a conta de quem for usar.", [n.id]))


def ler(pid: str, g: Grafo, cap: str, fluxo: Fluxo, na_arqueia: dict[str, str] | None = None, ligado: Callable[[No], bool] = lambda _: False) -> Desenho:
    """``na_arqueia``: bloco → nome no serviço local, quando os modelos não vão junto. ``ligado``: se a pessoa já leu e ligou um código trazido."""
    raiz = g.no(cap)
    if raiz.tipo not in ("cap_agente", "cap_equipe"):
        raise ErroArqueia("Só agentes e equipes viram projetos de framework.")
    k = ct.ler(g, cap)
    if k is None:
        m = ct.ficha(g, cap)
        membros, relacoes, forma = [m], [ct.Relacao(de=ct.INICIO, para=m.id, tipo="depois"), ct.Relacao(de=m.id, para=ct.FIM, tipo="depois")], "sozinho"
    else:
        membros, relacoes, forma = k.membros, k.relacoes, str(k.forma)
    if not membros:
        raise ErroArqueia("A equipe ainda não tem agentes. Ligue ao menos um.")
    if not any(r.de == ct.INICIO for r in relacoes) or not any(r.para == ct.FIM for r in relacoes) and forma != "passagem":
        raise ErroArqueia("Falta ligar o pedido e a resposta aos agentes da equipe.")
    d = Desenho(cap, raiz.rotulo, forma, [], relacoes, [], [], na_arqueia=na_arqueia is not None)
    membros = _so_os_chamados(d, membros)
    _sem_os_de_fora(d, membros)
    of, usados, nucleos = _Oficina(d, na_arqueia), set[str](), []
    por_agente: dict[str, list[Ferramenta]] = {}
    for m in (q for q in membros if q.tipo == "agente"):
        condutor = next((p for p in g.filhos(m.no) if p.tipo == "condutor"), None)
        iguais = sum(q.nome == m.nome or q.nome.startswith(f"{m.nome} (") for q in d.agentes)  # o mesmo agente em dois lugares da equipe
        a = Agente(m.id, m.no, nome_livre(m.nome, usados), f"{m.nome} ({iguais + 1})" if iguais else m.nome, str(g.no(m.no).params["instrucoes"]).strip(), "", m.funcao, m.quando, m.tarefa, m.passos, limite_em=condutor.id if condutor else "")
        fs, avisos = montar(pid, g, m.no, fluxo, lambda *_: None)
        d.notas += [Nota("nao", "Fica de fora", t, [m.no]) for t in avisos]
        a.ferramentas = [n for f in fs if (n := of.funcao(f))]
        a.ferramentas += [n for q in _trazidos(d, g, m.no, ligado) if (n := of.trazida(q))]
        por_agente[a.id] = fs
        _fora(d, g, m.no)
        d.agentes.append(a)
        nucleos.append((a, g.nucleo(m.no)))
    if k is not None and k.memoria == "partilhada":
        for a in d.agentes:
            a.ferramentas += [n for b in d.agentes if b is not a for f in por_agente[b.id] if f.tipo == "lembrar" and (n := of.funcao(f)) and n not in a.ferramentas]
    _llms(d, g, nucleos)
    if k is not None:
        d.notas.append(Nota("parecido", "Limites e falhas", "Os limites de tempo e de tokens da equipe, e o que fazer quando um agente falha, são da Arqueia. Lá vale o limite de passos de cada agente.", [cap]))
        if any(r.se and r.se.op == "opcao" for r in relacoes):
            d.notas.append(Nota("parecido", "Condições", "Uma condição pela opção que o SLM escolheu passa a procurar o nome dela na resposta do LLM.", [r.de for r in relacoes if r.se and r.se.op == "opcao"]))
    return d


def _so_os_chamados(d: Desenho, membros: list[ct.Membro]) -> list[ct.Membro]:
    """Quem ninguém chama não vai para o código, e a pessoa fica sabendo."""
    vistos, pilha = set[str](), [ct.INICIO]
    while pilha:
        if (i := pilha.pop()) not in vistos:
            vistos.add(i)
            pilha += [r.para for r in d.relacoes if r.de == i]
    d.notas += [Nota("nao", m.nome, "Ninguém chama este agente, e por isso ele não vai para o código. Ligue-o a outro.", [m.id, m.no]) for m in membros if m.id not in vistos]
    d.relacoes = [r for r in d.relacoes if r.de in vistos]
    return [m for m in membros if m.id in vistos]


def _sem_os_de_fora(d: Desenho, membros: list[ct.Membro]) -> None:
    fora = {m.id: m for m in membros if m.tipo == "fora"}
    if not fora:
        return
    if any(r.tipo != "consulta" and (r.de in fora or r.para in fora) for r in d.relacoes):
        raise ErroArqueia(f"{_lista([m.nome for m in fora.values()])} é um agente de fora e está no caminho da equipe. Sem ele, o caminho se quebra. Troque-o por um agente daqui antes de gerar.")
    d.relacoes = [r for r in d.relacoes if r.de not in fora and r.para not in fora]
    d.notas += [Nota("nao", m.nome, "É um agente de fora, por A2A. Ligue-o de novo no framework, com a conta de quem for usar.", [m.id]) for m in fora.values()]
