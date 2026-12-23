"""Haystack: componentes que se encaixam, entre eles o agente."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class Haystack(Comum):
    id, nome, licenca, site = "haystack", "Haystack", "Apache 2.0", "https://haystack.deepset.ai"
    modulo, ocupa = "haystack.components.agents", 84_000_000
    pacotes = ("haystack-ai==3.6.0",)
    ambiente = {"HAYSTACK_TELEMETRY_ENABLED": "False"}
    leitura = Leitura(
        importa=("haystack", "haystack_experimental", "haystack_integrations"),
        agentes={"Agent": ()},
        prompt=("system_prompt",),
        modelo=("chat_generator",),
        passos=("max_agent_steps",),
        grafos=("Pipeline", "AsyncPipeline"),
        vira_ferramenta=("ComponentTool", "AgentTool"),
    )
    ideia = "Tudo é um componente com entradas e saídas. O agente é um deles, e pode ser ferramenta de outro."
    palavras = {"Agente": "Agent, um componente", "Prompt de sistema": "system_prompt", "Modelo": "chat_generator", "Chamar um colega": "AgentTool", "Limite de passos": "max_agent_steps"}
    colega_nativo = True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com AgentTool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("parecido", "Não há uma peça para passar a conversa. Uma ferramenta anota quem fica com ela, e um laço em Python troca de agente."),
        "sequencia": ("igual", "Uma chamada depois da outra, em Python."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from haystack.components.agents import Agent", "from haystack.components.generators.chat import OpenAIChatGenerator", "from haystack.dataclasses import ChatMessage", "from haystack.utils import Secret"]
        nomes = ["AgentTool"] * any(r.tipo == "consulta" for r in d.relacoes) + ["tool"] * bool(d.funcoes or d.passam)
        if nomes:
            out.append(f"from haystack.tools import {', '.join(nomes)}")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAIChatGenerator(model=os.environ["{l.ambiente}"], api_base_url=os.environ["LLM_URL"], api_key=Secret.from_env_var("LLM_CHAVE"), generation_kwargs={{"temperature": 0}}, timeout=300)'

    def perguntar(self, d: Desenho) -> str:
        return '''def perguntar(agente: Agent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return (agente.run(messages=[ChatMessage.from_user(texto)])["last_message"].text or "").strip()'''

    def ferramenta(self, nome: str) -> str:
        return f"tool(ferramentas.{nome})"

    def funcao_local(self, nome: str) -> str:
        return f"tool({nome})"

    def colega(self, a: Agente) -> str:
        return f"AgentTool({a.var}, name={texto(f'perguntar_{a.var}')}, description={texto(f'Pergunta a {a.nome}. {a.descricao}')})"

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        chamada(f"{a.var} = Agent(", [f"chat_generator={a.llm}", f"system_prompt={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", f"max_agent_steps={a.passos}"], f, *a.blocos, a.limite_em)
