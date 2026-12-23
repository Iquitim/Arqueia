"""LlamaIndex Workflows: agentes de função e AgentWorkflow."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class LlamaIndex(Comum):
    id, nome, licenca, site = "llamaindex", "LlamaIndex Workflows", "MIT", "https://developers.llamaindex.ai"
    modulo, ocupa = "llama_index.llms.openai_like", 147_000_000
    pacotes = ("llama-index-workflows==2.26.1", "llama-index-core==0.14.26", "llama-index-llms-openai-like==0.9.0")
    leitura = Leitura(
        importa=("llama_index", "workflows"),
        agentes={"FunctionAgent": (), "ReActAgent": (), "CodeActAgent": (), "ReActAgent.from_tools": ("tools",), "FunctionCallingAgent.from_tools": ("tools",), "OpenAIAgent.from_tools": ("tools",)},
        prompt=("system_prompt",),
        modelo=("llm",),
        passa=("can_handoff_to",),
        equipes={"AgentWorkflow": Regra("passagem", ("agents",), ("agents",), primeiro="root_agent")},
    )
    ideia = "Nasceu para perguntas sobre documentos. Os agentes se passam a conversa dentro de um AgentWorkflow."
    palavras = {"Agente": "FunctionAgent", "Prompt de sistema": "system_prompt", "Passar a conversa": "handoff, com can_handoff_to", "Passagem": "AgentWorkflow", "Chamar um colega": "ferramenta que roda o agente", "Limite de passos": "max_iterations, com early_stopping_method"}
    assincrono, passagem_nativa = True, True
    formas = {
        "supervisor": ("igual", "O chefe tem uma ferramenta para cada colega, o padrão orchestrator da documentação."),
        "passagem": ("igual", "Um AgentWorkflow, em que cada agente diz a quem pode passar a conversa."),
        "sequencia": ("igual", "Uma chamada depois da outra, em Python."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        return ["from llama_index.core.agent.workflow import FunctionAgent" + (", AgentWorkflow" if self.usa_nativo(d) else ""), "from llama_index.llms.openai_like import OpenAILike"]

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAILike(model=os.environ["{l.ambiente}"], api_base=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0, is_chat_model=True, is_function_calling_model=True, timeout=300)'

    def perguntar(self, d: Desenho) -> str:
        if self.usa_nativo(d) and not any(r.tipo == "consulta" for r in d.relacoes):
            return ""
        return f'''async def perguntar(agente: FunctionAgent, texto: str) -> str:
    """Uma conversa nova com um agente."""
    return str(await agente.run(texto, max_iterations=LIMITES[agente.name])).strip()


LIMITES = {{{", ".join(f"{texto(a.var)}: {a.passos}" for a in d.agentes)}}}'''

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        args = [f"name={texto(a.var)}", f"description={texto(a.descricao)}", f"system_prompt={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", f"llm={a.llm}"]
        if self.usa_nativo(d):
            args.append(f"can_handoff_to=[{', '.join(texto(b.var) for b in d.de(a.id, 'passa'))}]")
        else:
            args.append('early_stopping_method="generate"')  # no limite de passos, responde com o que já tem
        chamada(f"{a.var} = FunctionAgent(", args, f, *a.blocos, a.limite_em)

    def nativo(self, d: Desenho, f: Folha) -> None:
        chamada("equipe = AgentWorkflow(", [f"agents=[{', '.join(a.var for a in d.agentes)}]", f"root_agent={texto(d.entrada[0].var)}", 'early_stopping_method="generate"'], f, d.no, *(r.de for r in d.relacoes if r.tipo == "passa"))
        f.pular(2)
        f("async def trabalhar(pedido: str) -> str:")
        f(f"    return str(await equipe.run(pedido, max_iterations={sum(a.passos for a in d.agentes)})).strip()")
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        if any(r.tipo == "consulta" for r in d.relacoes):
            f("    pedido_atual.set(pedido)")
        f("    return LACO.run_until_complete(trabalhar(pedido))")
