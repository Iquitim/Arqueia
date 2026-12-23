"""LangGraph com LangChain: agentes prontos do LangChain, e a equipe como um grafo de estados."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, condicao, destinos, texto


class LangGraph(Comum):
    id, nome, licenca, site = "langgraph", "LangGraph e LangChain", "MIT", "https://docs.langchain.com/oss/python/langgraph/overview"
    modulo, ocupa = "langgraph.graph, langchain_openai", 87_000_000
    pacotes = ("langgraph==1.3.6", "langchain==1.7.1", "langchain-openai", "langchain-core")
    ambiente = {"LANGSMITH_TRACING": "false"}
    leitura = Leitura(
        importa=("langgraph", "langchain", "langgraph_supervisor", "langgraph_swarm", "langchain_classic"),
        agentes={"create_agent": ("model", "tools"), "create_react_agent": ("model", "tools", "prompt"), "create_tool_calling_agent": ("model", "tools", "prompt"), "create_deep_agent": ("model", "tools")},
        prompt=("system_prompt", "prompt", "state_modifier", "messages_modifier"),
        funcao=(),
        equipes={"create_supervisor": Regra("chefe", ("agents",), ("agents",)), "create_swarm": Regra("passagem", ("agents",), ("agents",), primeiro="default_active_agent")},
        grafos=("StateGraph", "MessageGraph"),
        vira_ferramenta=("AgentExecutor", "create_agent_tool"),
    )
    ideia = "A equipe é um grafo. Cada nó é um agente que lê e escreve em um estado comum, e as arestas dizem quem vem depois."
    palavras = {"Agente": "agent, um nó (node)", "Fio": "aresta (edge)", "Condição": "aresta condicional (conditional edge)", "Passar a conversa": "Command(goto=...)", "Chamar um colega": "ferramenta (tool) que chama o agente", "O que passa de um para outro": "estado (state)"}
    passagem_nativa, fluxo_nativo = True, ("sequencia", "grafo")
    formas = {
        "supervisor": ("igual", "O chefe tem uma ferramenta para cada colega, como o LangChain recomenda."),
        "passagem": ("igual", "Cada agente é um nó, e a ferramenta de passagem devolve um Command que muda de nó."),
        "sequencia": ("igual", "Um StateGraph com os agentes em fila."),
        "grafo": ("igual", "Um StateGraph com arestas condicionais. O limite de voltas é contado no estado."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from langchain.agents import create_agent"]
        if self.usa_nativo(d) and d.passam:
            out += ["from langchain.agents import AgentState", "from langchain.tools import InjectedToolCallId, tool", "from langchain_core.messages import ToolMessage"]
        out.append("from langchain_openai import ChatOpenAI")
        if self.usa_nativo(d):
            out.append("from langgraph.graph import END, START, StateGraph")
            out += ["from langgraph.types import Command", "from typing import Annotated"] if d.passam else ["from operator import add", "from typing import Annotated, TypedDict"]
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = ChatOpenAI(model=os.environ["{l.ambiente}"], base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        return '''def perguntar(agente, texto: str) -> str:
    """Uma conversa nova com um agente."""
    r = agente.invoke({"messages": [{"role": "user", "content": texto}]}, {"recursion_limit": LIMITES[agente.name]})
    return r["messages"][-1].text


# Cada passo do agente são dois nós do grafo: o modelo e as ferramentas.
LIMITES = {''' + ", ".join(f"{texto(a.var)}: {2 * a.passos + 1}" for a in d.agentes) + "}"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        if self.usa_nativo(d) and d.passam:
            tools = tools + [f"passar_para_{q.var}" for q in d.de(a.id, "passa")]
        chamada(f"{a.var} = create_agent(", [f"model={a.llm}", f"tools=[{', '.join(tools)}]", f"system_prompt={self.sistema(d, a)}", f"name={texto(a.var)}"], f, *a.blocos, a.limite_em)

    # -------------------------------------------------------- nativo
    def nativo(self, d: Desenho, f: Folha) -> None:
        if d.passam:
            self._passagens(d, f)
        else:
            self._grafo(d, f)

    def _passagens(self, d: Desenho, f: Folha) -> None:
        f("grafo = StateGraph(AgentState)", d.no)
        for a in d.agentes:
            f(f"grafo.add_node({a.var})", *a.blocos)
        f(f"grafo.add_edge(START, {texto(d.entrada[0].var)})", *d.entrada[0].blocos)
        f("equipe = grafo.compile()", d.no)
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        if any(r.tipo == "consulta" for r in d.relacoes):
            f("    pedido_atual.set(pedido)")
        f(f'    r = equipe.invoke({{"messages": [{{"role": "user", "content": pedido}}]}}, {{"recursion_limit": {4 * sum(a.passos for a in d.agentes)}}})')
        f('    return r["messages"][-1].text')

    def antes_dos_agentes(self, d: Desenho, f: Folha) -> None:
        if not (self.usa_nativo(d) and d.passam):
            return
        f("def ferramenta_de_passagem(nome: str, quem: str, descricao: str):")
        f('''    """Uma ferramenta que entrega a conversa a outro agente: o grafo sai deste nó e vai para o dele."""

    @tool(f"passar_para_{nome}", description=descricao)
    def passar(motivo: str, tool_call_id: Annotated[str, InjectedToolCallId]) -> Command:
        aviso = ToolMessage(f"A conversa agora é de {quem}. Motivo: {motivo}", tool_call_id=tool_call_id)
        return Command(goto=nome, graph=Command.PARENT, update={"messages": [aviso]})

    return passar''')
        f.pular(2)
        for a in d.agentes:
            de = [r.de for r in d.relacoes if r.tipo == "passa" and r.para == a.id]
            if de:
                f(f"passar_para_{a.var} = ferramenta_de_passagem({texto(a.var)}, {texto(a.nome)}, {texto(f'Entrega a conversa a {a.nome}. {a.descricao}')})", *a.blocos, *de)

    def _grafo(self, d: Desenho, f: Folha) -> None:
        f("""class Estado(TypedDict):
    pedido: str
    falas: Annotated[list, add]  # (quem disse, o que disse), na ordem

""", d.no)
        f("def no(agente, quem: str, le: tuple, tarefa: str = \"\"):")
        f('''    """Um nó do grafo. ``le``: de quem este agente recebe as respostas."""

    def trabalhar(estado: Estado) -> dict:
        ultimas = dict(estado["falas"])
        texto = mensagem(estado["pedido"], [(q, ultimas[q]) for q in le if q in ultimas], tarefa)
        return {"falas": [(quem, perguntar(agente, texto))]}

    return trabalhar''')
        f.pular(2)
        com = [a for a in d.agentes if self._precisa_escolher(d, a.id)]
        if com or self._precisa_escolher(d, "inicio"):
            f('''def escolher(quem: str, caminhos: list):
    """Para onde ir depois de um nó. ``caminhos``: (de, para, condição, voltas)."""

    def rota(estado: Estado) -> list[str]:
        vezes = sum(q == quem for q, _ in estado["falas"])
        texto = dict(estado["falas"]).get(quem, estado["pedido"])
        ainda = [c for c in caminhos if c[3] is None or vezes <= c[3]]  # um caminho que volta tem limite
        abrem = abertos(texto, ainda)
        return [c[1] for c in abrem if c[3]] or [c[1] for c in abrem] or [END]  # voltar vem antes de seguir

    return rota''')
            f.pular(2)
        f("grafo = StateGraph(Estado)", d.no)
        voltam = d.voltam
        for a in d.agentes:
            chegam = [r for r in d.fluxo if r.para == a.id and id(r) not in voltam]
            le = tuple(dict.fromkeys(d.agente(r.de).nome for r in d.fluxo if r.para == a.id and r.de != "inicio"))
            args = [texto(a.var), f"no({a.var}, {texto(a.nome)}, {_tupla(le)}{f', {texto(a.tarefa)}' if a.tarefa else ''})"]
            if len(chegam) > 1:
                args.append("defer=True")  # espera por todos os que ainda trabalham
            chamada("grafo.add_node(", args, f, *a.blocos)
        for i in ["inicio", *(a.id for a in d.agentes)]:
            rs = destinos(d, i)
            de = "START" if i == "inicio" else texto(d.agente(i).var)
            if self._precisa_escolher(d, i):
                cs = [f"({texto(i if i == 'inicio' else d.agente(i).nome)}, {_alvo(d, r.para)}, {condicao(r.se)}, {(r.voltas or 3) if id(r) in voltam else None})" for r in rs]
                quem = texto("" if i == "inicio" else d.agente(i).nome)
                chamada(f"grafo.add_conditional_edges({de}, ", [f"escolher({quem}, [{', '.join(cs)}])", f"[{', '.join(dict.fromkeys([*(_alvo(d, r.para) for r in rs), 'END']))}]"], f, i, *(r.para for r in rs))
            else:
                for r in rs:
                    f(f"grafo.add_edge({de}, {_alvo(d, r.para)})", r.de, r.para)
        f("equipe = grafo.compile()", d.no)
        fim = [d.agente(r.de).nome for r in d.fluxo if r.para == "fim"]
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        if any(r.tipo == "consulta" for r in d.relacoes):
            f("    pedido_atual.set(pedido)")
        f('    falas = equipe.invoke({"pedido": pedido, "falas": []})["falas"]')
        if len(fim) == 1:
            f("    return falas[-1][1]")
        else:
            f(f"    finais = [(q, t) for q, t in dict(falas).items() if q in {_tupla(tuple(dict.fromkeys(fim)))}]")
            f("    return juntar(finais or falas[-1:])")

    @staticmethod
    def _precisa_escolher(d: Desenho, i: str) -> bool:
        voltam = d.voltam
        return any(r.se or id(r) in voltam for r in destinos(d, i))


def _alvo(d: Desenho, i: str) -> str:
    return "END" if i == "fim" else texto(d.agente(i).var)


def _tupla(l: tuple[str, ...]) -> str:
    return "(" + ", ".join(texto(q) for q in l) + ("," if len(l) == 1 else "") + ")"
