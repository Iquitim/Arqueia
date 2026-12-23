"""AG2, o sucessor comunitário do AutoGen."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class AG2(Comum):
    id, nome, licenca, site = "ag2", "AG2", "Apache 2.0", "https://ag2.ai"
    modulo, ocupa = "ag2.config", 70_000_000
    pacotes = ("ag2[openai]==1.4.4",)
    leitura = Leitura(
        importa=("ag2", "autogen"),
        agentes={"Agent": ("name", "prompt"), "ConversableAgent": ("name", "system_message"), "AssistantAgent": ("name", "system_message"), "SwarmAgent": ("name", "system_message")},
        prompt=("prompt", "system_message"),
        modelo=("config", "llm_config"),
        ferramentas=("tools", "functions"),
        equipes={**dict.fromkeys(("DefaultPattern", "AutoPattern", "RoundRobinPattern", "RandomPattern"), Regra("passagem", ("agents",), primeiro="initial_agent")), "GroupChat": Regra("passagem", ("agents",), ("agents",))},
    )
    ideia = "Agentes que conversam. Cada um recebe uma mensagem, usa ferramentas ou outros agentes e responde."
    palavras = {"Agente": "Agent", "Prompt de sistema": "prompt", "Modelo": "config", "Chamar um colega": "agente como ferramenta (as_tool)", "Conversar": "agent.ask"}
    assincrono, colega_nativo = True, True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com as_tool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("parecido", "Uma ferramenta anota quem fica com a conversa, e um laço em Python troca de agente. A rede de agentes do AG2 pede um servidor próprio."),
        "sequencia": ("igual", "Uma chamada depois da outra, em Python."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        return ["from ag2 import Agent", "from ag2.config import OpenAICompletionsConfig"]

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAICompletionsConfig(model=os.environ["{l.ambiente}"], base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        return '''async def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return ((await agente.ask(texto)).body or "").strip()'''

    def colega(self, a: Agente) -> str:
        return f"{a.var}.as_tool(name={texto(f'perguntar_{a.var}')}, description={texto(f'Pergunta a {a.nome}. {a.descricao}')})"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        chamada(f"{a.var} = Agent(", [texto(a.var), f"prompt={self.sistema(d, a)}", f"config={a.llm}", f"tools=[{', '.join(tools)}]"], f, *a.blocos)
