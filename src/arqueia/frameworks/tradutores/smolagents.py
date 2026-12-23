"""smolagents, da Hugging Face: agentes pequenos, com um gerente e agentes gerenciados."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class Smolagents(Comum):
    id, nome, licenca, site = "smolagents", "smolagents", "Apache 2.0", "https://huggingface.co/docs/smolagents"
    modulo, ocupa = "smolagents", 106_000_000
    pacotes = ("smolagents[openai]==1.26.1",)
    ambiente = {"HF_HUB_DISABLE_TELEMETRY": "1"}
    leitura = Leitura(
        importa=("smolagents",),
        agentes={"CodeAgent": ("tools", "model"), "ToolCallingAgent": ("tools", "model")},
        passos=("max_steps",),
        consulta=("managed_agents",),
    )
    ideia = "Pouco código e agentes que agem passo a passo, até chamar a ferramenta final_answer. Um gerente pode ter agentes gerenciados."
    palavras = {"Agente": "ToolCallingAgent", "Prompt de sistema": "instructions", "Chamar um colega": "agente gerenciado (managed_agents)", "Limite de passos": "max_steps", "Responder": "a ferramenta final_answer"}
    colega_nativo = True
    formas = {
        "supervisor": ("parecido", "Os colegas são managed_agents e recebem só a tarefa que o gerente escreve. O pedido original da pessoa não vai junto."),
        "passagem": ("parecido", "Não há uma peça para passar a conversa. Uma ferramenta anota quem fica com ela, e um laço em Python troca de agente."),
        "sequencia": ("igual", "Uma chamada depois da outra, em Python."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        return ["from smolagents import LogLevel, OpenAIModel, ToolCallingAgent" + (", tool" if d.funcoes or d.passam else "")]

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAIModel(model_id=os.environ["{l.ambiente}"], api_base=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        return '''def perguntar(agente: ToolCallingAgent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return str(agente.run(texto)).strip()'''

    def ferramenta(self, nome: str) -> str:
        return f"tool(ferramentas.{nome})"

    def funcao_local(self, nome: str) -> str:
        return f"tool({nome})"

    def ferramentas_de(self, d: Desenho, a: Agente, nativo: bool) -> list[str]:
        quem = {self.colega(q) for q in d.de(a.id, "consulta")}
        return [t for t in super().ferramentas_de(d, a, nativo) if t not in quem]

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        args = [f"name={texto(a.var)}", f"description={texto(a.descricao)}", f"model={a.llm}", f"instructions={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", f"max_steps={a.passos}", "verbosity_level=LogLevel.OFF"]
        if q := d.de(a.id, "consulta"):
            args.insert(-2, f"managed_agents=[{', '.join(b.var for b in q)}]")
        chamada(f"{a.var} = ToolCallingAgent(", args, f, *a.blocos, a.limite_em, *(b.id for b in d.de(a.id, "consulta")))
