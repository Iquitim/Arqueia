"""OpenAI Agents SDK: agentes, ferramentas e passagens (handoffs)."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class OpenAIAgents(Comum):
    id, nome, licenca, site = "openai_agents", "OpenAI Agents SDK", "MIT", "https://openai.github.io/openai-agents-python/"
    modulo, ocupa = "agents", 106_000_000
    pacotes = ("openai-agents==0.29.0",)
    ambiente = {"OPENAI_AGENTS_DISABLE_TRACING": "1"}
    leitura = Leitura(
        importa=("agents",),
        agentes={"Agent": ("name", "handoff_description", "tools"), "SandboxAgent": ("name",), "RealtimeAgent": ("name",)},
        funcao=("handoff_description",),
        passa=("handoffs",),
        vira_ferramenta=("handoff", "realtime_handoff"),
    )
    ideia = "Poucas peças: agentes, ferramentas e passagens. A ordem do trabalho, quando é fixa, fica em Python comum."
    palavras = {"Agente": "Agent", "Prompt de sistema": "instructions", "Passar a conversa": "handoff", "Chamar um colega": "agente como ferramenta (as_tool)", "Limite de passos": "max_turns", "Rodar": "Runner"}
    colega_nativo, passagem_nativa = True, True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com as_tool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("igual", "Cada agente tem os seus handoffs. Quem recebe a conversa lê tudo o que veio antes."),
        "sequencia": ("igual", "Uma chamada depois da outra em Python, como o próprio SDK recomenda."),
        "grafo": ("parecido", "O SDK não tem grafo. As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        return ["from agents import Agent, ModelSettings, OpenAIChatCompletionsModel, Runner" + (", function_tool" if d.funcoes or d.passam and not self.usa_nativo(d) else ""), "from openai import AsyncOpenAI"]

    def modelo(self, l: Llm) -> str:
        cliente = 'cliente = AsyncOpenAI(base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"])\n' if l.var == "llm" else ""
        return f'{cliente}{l.var} = OpenAIChatCompletionsModel(model=os.environ["{l.ambiente}"], openai_client=cliente)'

    def perguntar(self, d: Desenho) -> str:
        return f'''def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return Runner.run_sync(agente, texto, max_turns={max(a.passos for a in d.agentes) * (len(d.agentes) if d.passam else 1)}).final_output'''

    def ferramenta(self, nome: str) -> str:
        return f"function_tool(ferramentas.{nome})"

    def funcao_local(self, nome: str) -> str:
        return f"function_tool({nome})"

    def colega(self, a: Agente) -> str:
        return f"{a.var}.as_tool({texto(f'perguntar_{a.var}')}, {texto(f'Pergunta a {a.nome}. {a.descricao}')}, max_turns={a.passos})"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        args = [f"name={texto(a.nome)}", f"handoff_description={texto(a.descricao)}", f"instructions={self.sistema(d, a)}", f"model={a.llm}", "model_settings=ModelSettings(temperature=0)", f"tools=[{', '.join(tools)}]"]
        chamada(f"{a.var} = Agent(", args, f, *a.blocos, a.limite_em)

    def nativo(self, d: Desenho, f: Folha) -> None:
        f("# Quem pode passar a conversa a quem. Fica depois dos agentes porque dois deles podem se passar a conversa.")
        for a in d.agentes:
            if q := d.de(a.id, "passa"):
                f(f"{a.var}.handoffs = [{', '.join(b.var for b in q)}]", a.id, a.no, *(b.id for b in q))
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        f(f"    return perguntar({d.entrada[0].var}, pedido)", *d.entrada[0].blocos)
