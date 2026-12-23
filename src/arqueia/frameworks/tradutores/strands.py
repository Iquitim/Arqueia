"""Strands Agents: agentes que viram ferramentas, enxames (Swarm) e grafos (Graph)."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, condicao, destinos, texto


class Strands(Comum):
    id, nome, licenca, site = "strands", "Strands Agents", "Apache 2.0", "https://strandsagents.com"
    modulo, ocupa = "strands", 130_000_000
    pacotes = ("strands-agents[openai]==1.70.0",)
    ambiente = {"OTEL_SDK_DISABLED": "true"}
    leitura = Leitura(
        importa=("strands", "strands_tools"),
        agentes={"Agent": ("model", "messages", "tools", "system_prompt")},
        prompt=("system_prompt",),
        equipes={"Swarm": Regra("passagem", ("nodes",), ("nodes",), primeiro="entry_point")},
        grafos=("GraphBuilder",),
    )
    ideia = "O modelo conduz. Você dá a ele um prompt e ferramentas, e uma equipe é um conjunto de agentes que se chamam, se passam ou seguem um grafo."
    palavras = {"Agente": "Agent", "Fio": "aresta (edge)", "Condição": "condition da aresta", "Passar a conversa": "handoff, dentro de um Swarm", "Chamar um colega": "agente como ferramenta (as_tool)", "Passagem": "Swarm", "Grafo": "Graph"}
    colega_nativo, passagem_nativa, fluxo_nativo = True, True, ("sequencia", "grafo")
    fluxo_no_prompt = True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com as_tool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("parecido", "No Swarm, qualquer agente pode passar a conversa a qualquer outro, e não só a quem está ligado a ele."),
        "sequencia": ("igual", "Um Graph com os agentes em fila. Cada um recebe o pedido e o que o anterior respondeu."),
        "grafo": ("igual", "Um Graph, com uma função para cada condição. O limite de voltas é contado nas execuções."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from strands import Agent" + (", tool" if d.funcoes or d.passam else ""), "from strands.models.openai import OpenAIModel"]
        if self.usa_nativo(d):
            out.append(f"from strands.multiagent import {'Swarm' if d.passam else 'GraphBuilder'}")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAIModel(client_args={{"base_url": os.environ["LLM_URL"], "api_key": os.environ["LLM_CHAVE"]}}, model_id=os.environ["{l.ambiente}"], params={{"temperature": 0}})'

    def perguntar(self, d: Desenho) -> str:
        if self.usa_nativo(d):
            return ""
        return f'''def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente: sem limpar, ele se lembraria da anterior."""
    agente.messages.clear()
    return str(agente(texto, limits={{"turns": LIMITES[agente.name]}})).strip()


LIMITES = {{{", ".join(f"{texto(a.var)}: {_passos(d, a)}" for a in d.agentes)}}}'''

    def ferramenta(self, nome: str) -> str:
        return f"tool(ferramentas.{nome})"

    def funcao_local(self, nome: str) -> str:
        return f"tool({nome})"

    def colega(self, a: Agente) -> str:
        return f"{a.var}.as_tool(name={texto(f'perguntar_{a.var}')}, description={texto(f'Pergunta a {a.nome}. {a.descricao}')})"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        chamada(f"{a.var} = Agent(", [f"name={texto(a.var)}", f"description={texto(a.descricao)}", f"model={a.llm}", f"system_prompt={self.sistema(d, a)}", _lista(tools), "callback_handler=None"], f, *a.blocos, a.limite_em)

    # -------------------------------------------------------- nativo
    def nativo(self, d: Desenho, f: Folha) -> None:
        if d.passam:
            chamada("equipe = Swarm(", [f"[{', '.join(a.var for a in d.agentes)}]", f"entry_point={d.entrada[0].var}", "max_handoffs=8"], f, d.no, *(r.de for r in d.relacoes if r.tipo == "passa"))
            f.pular(2)
            f("def conversar(pedido: str) -> str:", d.no)
            f("    r = equipe(pedido)")
            f("    ultimo = r.node_history[-1].node_id  # quem ficou com a conversa")
            f("    return str(r.results[ultimo].result).strip()")
            return
        self._grafo(d, f)

    def _grafo(self, d: Desenho, f: Folha) -> None:
        voltam = d.voltam
        junta = [a for a in d.agentes if sum(r.para == a.id and id(r) not in voltam for r in d.fluxo) > 1]
        com = [r for r in d.fluxo if r.se or id(r) in voltam]
        if com:
            f('''def quando(quem: str, para: str, caminhos: list):
    """A condição de uma aresta. ``caminhos``: todas as saídas do agente, como (de, para, condição, voltas)."""

    def abre(estado) -> bool:
        vezes = sum(n.node_id == quem for n in estado.execution_order)
        ainda = [c for c in caminhos if c[3] is None or vezes <= c[3]]  # um caminho que volta tem limite
        abrem = abertos(str(estado.results[quem].result), ainda)
        return para in ([c[1] for c in abrem if c[3]] or [c[1] for c in abrem])  # voltar vem antes de seguir

    return abre''')
            f.pular(2)
        if junta:
            f('''def todos(*quem: str):
    """Só segue depois que todos estes responderam."""
    return lambda estado: all(q in estado.results for q in quem)''')
            f.pular(2)
        f("grafo = GraphBuilder()", d.no)
        for a in d.agentes:
            f(f"grafo.add_node({a.var}, {texto(a.var)})", *a.blocos)
        for r in d.fluxo:
            if r.de == "inicio":
                f(f"grafo.set_entry_point({texto(d.agente(r.para).var)})", r.de, r.para)
        for a in d.agentes:
            rs = destinos(d, a.id)
            for r in (q for q in rs if q.para != "fim"):
                b = d.agente(r.para)
                args = [texto(a.var), texto(b.var)]
                if any(q.se or id(q) in voltam for q in rs):
                    cs = ", ".join(f"({texto(a.var)}, {texto('fim' if q.para == 'fim' else d.agente(q.para).var)}, {condicao(q.se)}, {(q.voltas or 3) if id(q) in voltam else None})" for q in rs)
                    args.append(f"condition=quando({texto(a.var)}, {texto(b.var)}, [{cs}])")
                elif b in junta and self._sempre(d, b):
                    args.append(f"condition=todos({', '.join(texto(d.agente(q.de).var) for q in d.fluxo if q.para == b.id and id(q) not in voltam and q.de != 'inicio')})")
                chamada("grafo.add_edge(", args, f, r.de, r.para)
        if voltam:
            f("grafo.reset_on_revisit()  # a cada volta, o agente recomeça sem a conversa anterior")
        f(f"grafo.set_max_node_executions({4 * len(d.agentes) + 8})")
        f("equipe = grafo.build()", d.no)
        fim = [d.agente(r.de) for r in d.fluxo if r.para == "fim"]
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        f("    r = equipe(pedido)")
        if len(fim) == 1:
            f(f"    return str(r.results[{texto(fim[0].var)}].result).strip()")
        else:
            f(f"    finais = {{{', '.join(f'{texto(a.var)}: {texto(a.nome)}' for a in fim)}}}")
            f("    falas = [(finais[n.node_id], str(r.results[n.node_id].result).strip()) for n in r.execution_order if n.node_id in finais]")
            f("    return juntar(list(dict(falas).items()))")

    def _sempre(self, d: Desenho, b: Agente) -> bool:
        """Todos os que chegam a ``b`` trabalham em qualquer pedido: dá para esperar por eles."""
        voltam = d.voltam
        return not any(r.se or id(r) in voltam for r in d.fluxo)


def _passos(d: Desenho, a: Agente) -> int:
    """No Strands, os passos dos colegas contam no limite de quem os chama."""
    return a.passos + sum(_passos(d, q) for q in d.de(a.id, "consulta") if q is not a)


def _lista(tools: list[str]) -> str:
    return "tools=[" + ", ".join(tools) + "]" if len(", ".join(tools)) < 100 else "tools=[\n        " + ",\n        ".join(tools) + ",\n    ]"
