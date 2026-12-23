"""CrewAI: agentes com papel, objetivo e história, e tarefas entregues a eles."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class CrewAI(Comum):
    id, nome, licenca, site = "crewai", "CrewAI", "MIT", "https://docs.crewai.com"
    modulo, ocupa = "crewai", 569_000_000
    pacotes = ("crewai==1.15.54",)
    ambiente = {"CREWAI_DISABLE_TELEMETRY": "true", "CREWAI_TRACING_ENABLED": "false", "OTEL_SDK_DISABLED": "true"}
    leitura = Leitura(
        importa=("crewai", "crewai_tools"),
        agentes={"Agent": ()},
        nome=("role", "name"),
        prompt=("backstory",),
        funcao=("goal",),
        modelo=("llm",),
        passos=("max_iter",),
        mcp=("mcps",),
        equipes={"Crew": Regra("tarefas", ("agents",))},
        tarefa=("Task",),
        yaml={"agents_config": "config/agents.yaml", "tasks_config": "config/tasks.yaml"},
    )
    ideia = "Uma tripulação. Cada agente tem papel, objetivo e história, e o trabalho é dividido em tarefas com um resultado esperado."
    palavras = {"Agente": "Agent, com role, goal e backstory", "Prompt de sistema": "backstory", "Função": "goal", "A parte de cada um": "Task", "Equipe": "Crew", "Sequência": "Process.sequential", "O que passa de um para outro": "context da tarefa"}
    fluxo_nativo = ("sequencia",)
    formas = {
        "supervisor": ("parecido", "O chefe chama os colegas por ferramentas. O modo hierárquico do CrewAI cria um gerente próprio, que não é o seu."),
        "passagem": ("parecido", "O CrewAI não tem passagem de conversa. Uma ferramenta anota quem fica com ela, e um laço em Python troca de agente."),
        "sequencia": ("igual", "Uma Crew em Process.sequential, com uma Task para cada agente."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from crewai import LLM, Agent"]
        if self.usa_nativo(d):
            out[0] += ", Crew, Process, Task"
        if self.perguntar(d):
            out.append("from crewai.events.event_listener import event_listener")
        if d.funcoes or any(r.tipo != "depois" for r in d.relacoes):
            out.append("from crewai.tools import tool")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = LLM(model="openai/" + os.environ["{l.ambiente}"], base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        if self.usa_nativo(d) and not any(r.tipo == "consulta" for r in d.relacoes):
            return ""
        return '''event_listener.formatter.verbose = False  # sem desenhar quadros no terminal a cada passo


def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return agente.kickoff(texto).raw.strip()'''

    def ferramenta(self, nome: str) -> str:
        return f"tool({texto(nome)})(ferramentas.{nome})"

    def funcao_local(self, nome: str) -> str:
        return f"tool({texto(nome)})({nome})"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        chamada(f"{a.var} = Agent(", [f"role={texto(a.nome)}", f"goal={texto(a.funcao or 'Responder à pessoa com o que as ferramentas dizem.')}", f"backstory={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", f"llm={a.llm}", f"max_iter={a.passos}", "verbose=False"], f, *a.blocos, a.limite_em)

    def nativo(self, d: Desenho, f: Folha) -> None:
        fila = d.fila or []
        for a in fila:
            i = fila.index(a)
            parte = texto("Pedido da pessoa: {pedido}" + (f"\nA sua parte: {a.tarefa}" if a.tarefa else ""))
            args = [f"description={parte}", 'expected_output="A resposta da sua parte, em português"', f"agent={a.var}"]
            if i:
                args.append(f"context=[parte_de_{fila[i - 1].var}]")
            chamada(f"parte_de_{a.var} = Task(", args, f, a.id, a.no)
        f.pular()
        chamada("equipe = Crew(", [f"agents=[{', '.join(a.var for a in fila)}]", f"tasks=[{', '.join(f'parte_de_{a.var}' for a in fila)}]", "process=Process.sequential", "verbose=False"], f, d.no, *(r.de for r in d.fluxo), *(r.para for r in d.fluxo))
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        if any(r.tipo == "consulta" for r in d.relacoes):
            f("    pedido_atual.set(pedido)")
        f('    return equipe.kickoff(inputs={"pedido": pedido}).raw.strip()')
