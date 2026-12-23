"""Google ADK: agentes em árvore, com transferência, e agentes de fluxo."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, passagem_simples, texto


class Adk(Comum):
    id, nome, licenca, site = "adk", "Google ADK", "Apache 2.0", "https://adk.dev"
    modulo, ocupa = "google.adk.runners", 353_000_000
    pacotes = ("google-adk==2.17.1", "litellm==1.115.0")
    ambiente = {"OTEL_SDK_DISABLED": "true", "LITELLM_TELEMETRY": "False", "LITELLM_LOCAL_MODEL_COST_MAP": "True"}
    leitura = Leitura(
        importa=("google",),
        agentes={"Agent": (), "LlmAgent": ()},
        prompt=("global_instruction", "static_instruction", "instruction"),
        passa=("sub_agents",),
        equipes={"SequentialAgent": Regra("sequencia", ("sub_agents",)), "ParallelAgent": Regra("junto", ("sub_agents",)), "LoopAgent": Regra("ciclo", ("sub_agents",))},
        vira_ferramenta=("AgentTool",),
    )
    ideia = "Uma árvore de agentes. O de cima transfere a conversa para os de baixo ou os usa como ferramentas."
    palavras = {"Agente": "LlmAgent", "Prompt de sistema": "instruction", "Função": "description", "Passar a conversa": "transferência para um sub_agent", "Chamar um colega": "AgentTool", "Sequência": "SequentialAgent", "Rodar": "Runner"}
    assincrono, colega_nativo, passagem_nativa, fluxo_nativo = True, True, True, ("sequencia",)
    fluxo_no_prompt = True
    formas = {
        "supervisor": ("parecido", "O colega vira ferramenta com AgentTool e recebe só a pergunta do chefe. O pedido original da pessoa não vai junto."),
        "passagem": ("parecido", "A transferência segue uma árvore: cada agente tem um pai só. Se dois passam ao mesmo, ou se um passa de volta, a troca é feita em Python."),
        "sequencia": ("parecido", "Um SequentialAgent. Todos leem a conversa inteira, e não só a resposta do anterior."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def usa_nativo(self, d: Desenho) -> bool:
        if d.passam:
            return passagem_simples(d) and _arvore(d)
        return super().usa_nativo(d)

    def importar(self, d: Desenho) -> list[str]:
        out = ["from google.adk.agents import LlmAgent" + (", SequentialAgent" if self.usa_nativo(d) and not d.passam else ""), "from google.adk.models.lite_llm import LiteLlm", "from google.adk.runners import InMemoryRunner", "from uuid import uuid4"]
        if any(r.tipo == "consulta" for r in d.relacoes):
            out.append("from google.adk.tools.agent_tool import AgentTool")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = LiteLlm(model="openai/" + os.environ["{l.ambiente}"], api_base=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        return '''async def perguntar(agente, texto: str) -> str:
    """Uma conversa nova com um agente. A resposta é o último texto que alguém disse."""
    eventos = await InMemoryRunner(agent=agente, app_name="equipe").run_debug(texto, session_id=str(uuid4()), quiet=True)
    falas = ["".join(p.text or "" for p in e.content.parts or [] if not p.thought) for e in eventos if e.content]
    return next((f.strip() for f in reversed(falas) if f.strip()), "")'''

    def colega(self, a: Agente) -> str:
        return f"AgentTool({a.var})"

    def ordem(self, d: Desenho) -> list[Agente]:
        """Quem está mais embaixo na árvore vem primeiro."""
        if not (d.passam and self.usa_nativo(d)):
            return d.em_ordem
        out: list[Agente] = []

        def ir(a: Agente) -> None:
            for q in [*d.de(a.id, "consulta"), *d.de(a.id, "passa")]:
                ir(q)
            if a not in out:
                out.append(a)

        ir(d.entrada[0])
        return out

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        # A instruction do ADK troca {isto} por valores da sessão. Uma função devolve o texto como ele é.
        args = [f"name={texto(a.var)}", f"description={texto(a.descricao)}", f"model={a.llm}", f"instruction=lambda _: {self.sistema(d, a)}", f"tools=[{', '.join(tools)}]"]
        if self.usa_nativo(d) and (q := d.de(a.id, "passa")):
            args.append(f"sub_agents=[{', '.join(b.var for b in q)}]")
        chamada(f"{a.var} = LlmAgent(", args, f, *a.blocos)

    def nativo(self, d: Desenho, f: Folha) -> None:
        raiz = d.entrada[0].var
        if not d.passam:
            chamada("equipe = SequentialAgent(", ['name="equipe"', f"sub_agents=[{', '.join(a.var for a in d.fila or [])}]"], f, d.no, *(r.de for r in d.fluxo), *(r.para for r in d.fluxo))
            f.pular(2)
            raiz = "equipe"
        f("def conversar(pedido: str) -> str:", d.no)
        f(f"    return LACO.run_until_complete(perguntar({raiz}, pedido))")


def _arvore(d: Desenho) -> bool:
    """Cada agente recebe a conversa de um só, e ninguém devolve."""
    recebem = [r.para for r in d.relacoes if r.tipo == "passa"]
    return len(recebem) == len(set(recebem)) and d.entrada[0].id not in recebem
