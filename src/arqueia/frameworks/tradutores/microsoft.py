"""Microsoft Agent Framework: agentes, orquestrações prontas e passagens."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class Microsoft(Comum):
    id, nome, licenca, site = "microsoft", "Microsoft Agent Framework", "MIT", "https://learn.microsoft.com/agent-framework/"
    modulo, ocupa = "agent_framework.orchestrations", 72_000_000
    pacotes = ("agent-framework-core==1.29.0", "agent-framework-openai==1.19.1", "agent-framework-orchestrations==1.4.2")
    ambiente = {"ENABLE_INSTRUMENTATION": "false"}
    leitura = Leitura(
        importa=("agent_framework", "agent_framework_orchestrations"),
        agentes={"Agent": ("client", "instructions"), "ChatAgent": ("chat_client", "instructions"), "ClaudeAgent": ("instructions",), ".as_agent": (), ".create_agent": ()},
        modelo=("client", "chat_client"),
        equipes={
            "SequentialBuilder": Regra("sequencia", ("participants",)), "ConcurrentBuilder": Regra("junto", ("participants",)),
            "HandoffBuilder": Regra("passagem", ("participants",), primeiro="with_start_agent"),
            "GroupChatBuilder": Regra("chefe", ("participants",), chefe="orchestrator_agent"), "MagenticBuilder": Regra("chefe", ("participants",), chefe="manager_agent"),
        },
        grafos=("WorkflowBuilder",),
        vira_ferramenta=("AgentExecutor",),
    )
    ideia = "Junta o AutoGen e o Semantic Kernel. Os agentes são participantes de orquestrações prontas: em sequência, por passagem ou em um fluxo."
    palavras = {"Agente": "Agent, um participante", "Prompt de sistema": "instructions", "Passar a conversa": "handoff, no HandoffBuilder", "Chamar um colega": "agente como ferramenta (as_tool)", "Sequência": "SequentialBuilder", "Modelo": "client"}
    assincrono, colega_nativo, passagem_nativa, fluxo_nativo, fluxo_no_prompt = True, True, True, ("sequencia",), True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com as_tool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("igual", "Um HandoffBuilder, com quem pode passar a quem."),
        "sequencia": ("parecido", "Um SequentialBuilder. Todos leem a conversa inteira, e não só a resposta do anterior."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from agent_framework import Agent", "from agent_framework.openai import OpenAIChatCompletionClient"]
        if self.usa_nativo(d):
            out.append(f"from agent_framework.orchestrations import {'HandoffBuilder' if d.passam else 'SequentialBuilder'}")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAIChatCompletionClient(model=os.environ["{l.ambiente}"], base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"])'

    def perguntar(self, d: Desenho) -> str:
        return '''async def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return (await agente.run(texto)).text.strip()'''

    def colega(self, a: Agente) -> str:
        return f"{a.var}.as_tool(name={texto(f'perguntar_{a.var}')}, description={texto(f'Pergunta a {a.nome}. {a.descricao}')}, arg_name=\"pergunta\")"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        args = [f"client={a.llm}", f"name={texto(a.var)}", f"description={texto(a.descricao)}", f"instructions={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", 'default_options={"temperature": 0}']
        if d.passam:
            args.append("require_per_service_call_history_persistence=True")
        chamada(f"{a.var} = Agent(", args, f, *a.blocos)

    def nativo(self, d: Desenho, f: Folha) -> None:
        if not d.passam:
            chamada("equipe = SequentialBuilder(", [f"participants=[{', '.join(a.var for a in d.fila or [])}]"], f, d.no, *(r.de for r in d.fluxo), *(r.para for r in d.fluxo))
            f("equipe = equipe.build()", d.no)
            f.pular(2)
            f("def conversar(pedido: str) -> str:", d.no)
            f("    r = LACO.run_until_complete(equipe.run(pedido))")
            f("    return r.get_outputs()[-1].text.strip()")
            return
        f("def montar():", d.no)
        f('    """A equipe guarda a conversa. Por isso, cada pedido começa com uma nova."""')
        f(f"    equipe = HandoffBuilder(participants=[{', '.join(a.var for a in d.agentes)}], termination_condition=lambda falas: falas[-1].role == \"assistant\" and bool(falas[-1].text))", d.no)
        for a in d.agentes:
            if q := d.de(a.id, "passa"):
                f(f"    equipe = equipe.add_handoff({a.var}, [{', '.join(b.var for b in q)}])", a.id, a.no, *(b.id for b in q))
        f(f"    return equipe.with_start_agent({d.entrada[0].var}).build()", *d.entrada[0].blocos)
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        f("    r = LACO.run_until_complete(montar().run(pedido))")
        f("    falas = [e.data.text for e in r if e.type == \"output\" and getattr(e.data, \"text\", \"\")]")
        f("    return falas[-1].strip()")
