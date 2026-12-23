"""Pydantic AI: agentes com tipos conferidos."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class PydanticAI(Comum):
    id, nome, licenca, site = "pydantic_ai", "Pydantic AI", "MIT", "https://ai.pydantic.dev"
    modulo, ocupa = "pydantic_ai.models.openai", 89_000_000
    pacotes = ("pydantic-ai-slim[openai]==2.83.0",)
    ambiente = {"PYDANTIC_AI_NO_BANNER": "1", "PYDANTIC_AI_NO_VERSION_CHECK": "1"}
    assincrono = True
    leitura = Leitura(
        importa=("pydantic_ai",),
        agentes={"Agent": ("model",)},
        prompt=("system_prompt", "instructions"),
        mcp=("mcp_servers", "toolsets"),
    )
    ideia = "Um agente é uma função com tipos: o que entra, o que sai e o que as ferramentas recebem é conferido. A equipe é Python comum."
    palavras = {"Agente": "Agent", "Prompt de sistema": "instructions", "Chamar um colega": "delegação (agent delegation), por ferramenta", "Passar a conversa": "programmatic hand-off, em Python", "Limite de passos": "UsageLimits"}
    formas = {
        "supervisor": ("igual", "O chefe tem uma ferramenta para cada colega, como a documentação recomenda."),
        "passagem": ("parecido", "Não há uma peça para passar a conversa. Uma ferramenta anota quem fica com ela, e um laço em Python troca de agente."),
        "sequencia": ("igual", "Uma chamada depois da outra, em Python."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        return ["from pydantic_ai import Agent, UsageLimits", "from pydantic_ai.models.openai import OpenAIChatModel", "from pydantic_ai.providers.openai import OpenAIProvider"]

    def modelo(self, l: Llm) -> str:
        servico = 'servico = OpenAIProvider(base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"])\n' if l.var == "llm" else ""
        return f'{servico}{l.var} = OpenAIChatModel(os.environ["{l.ambiente}"], provider=servico)'

    def perguntar(self, d: Desenho) -> str:
        return f'''async def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    r = await agente.run(texto, usage_limits=UsageLimits(request_limit=LIMITES[agente.name]))
    return r.output.strip()


LIMITES = {{{", ".join(f"{texto(a.var)}: {a.passos}" for a in d.agentes)}}}'''

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        chamada(f"{a.var} = Agent(", [f"model={a.llm}", f"name={texto(a.var)}", f"instructions={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", 'model_settings={"temperature": 0}'], f, *a.blocos, a.limite_em)
