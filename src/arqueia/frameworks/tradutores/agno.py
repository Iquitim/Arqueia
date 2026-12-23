"""Agno: agentes, times e fluxos."""

from __future__ import annotations

from arqueia.frameworks.contrato import Agente, Desenho, Llm
from arqueia.frameworks.importar.lido import Leitura, Regra
from arqueia.frameworks.mapa import Folha
from arqueia.frameworks.tradutores.comum import Comum, chamada, texto


class Agno(Comum):
    id, nome, licenca, site = "agno", "Agno", "Apache 2.0", "https://docs.agno.com"
    modulo, ocupa = "agno.team, agno.models.openai", 105_000_000
    pacotes = ("agno==3.3.5", "openai")
    ambiente = {"AGNO_TELEMETRY": "false"}
    leitura = Leitura(
        importa=("agno",),
        agentes={"Agent": ()},
        prompt=("description", "instructions", "system_message"),
        funcao=("role",),
        passos=("tool_call_limit",),
        equipes={
            "Team": Regra("chefe", ("members",)), "Workflow": Regra("sequencia", ("steps",)), "Steps": Regra("sequencia", ("steps",)),
            "Parallel": Regra("junto", ("*",)), "Condition": Regra("talvez", ("steps", "else_steps")), "Router": Regra("um_de", ("choices",)), "Loop": Regra("ciclo", ("steps",)),
        },
        vira_ferramenta=(),
    )
    ideia = "Três peças: o agente, o time com um líder e o fluxo com passos em ordem."
    palavras = {"Agente": "Agent", "Prompt de sistema": "instructions", "Função": "role", "Supervisor": "Team, com um líder que delega", "Chamar um colega": "delegar a um member", "Sequência": "Workflow, com steps"}
    fluxo_nativo, fluxo_no_prompt = ("sequencia",), True
    formas = {
        "supervisor": ("igual", "Um Team no modo coordinate: o líder é o seu chefe, e delega aos membros."),
        "passagem": ("parecido", "O modo route do Agno só passa uma vez. Aqui, uma ferramenta anota quem fica com a conversa, e um laço em Python troca de agente."),
        "sequencia": ("igual", "Um Workflow, com um passo para cada agente. Cada um recebe a resposta do anterior."),
        "grafo": ("parecido", "As condições e as voltas ficam em Python, no arquivo caminhos.py."),
    }

    def importar(self, d: Desenho) -> list[str]:
        out = ["from agno.agent import Agent", "from agno.models.openai.like import OpenAILike"]
        if any(r.tipo == "consulta" for r in d.relacoes):
            out += ["from agno.team import Team", "from agno.team.mode import TeamMode"]
        if self.usa_nativo(d):
            out.append("from agno.workflow import Step, Workflow")
        return out

    def modelo(self, l: Llm) -> str:
        return f'{l.var} = OpenAILike(id=os.environ["{l.ambiente}"], base_url=os.environ["LLM_URL"], api_key=os.environ["LLM_CHAVE"], temperature=0)'

    def perguntar(self, d: Desenho) -> str:
        if self.usa_nativo(d):
            return ""
        return '''def perguntar(agente, texto: str) -> str:
    """Uma conversa nova com um agente ou com um time."""
    return (agente.run(texto).content or "").strip()'''

    colega_nativo = True

    def ferramentas_de(self, d: Desenho, a: Agente, nativo: bool) -> list[str]:
        """No Agno, o colega é membro do time, e não ferramenta."""
        quem = {self.colega(q) for q in d.de(a.id, "consulta")}
        return [t for t in super().ferramentas_de(d, a, nativo) if t not in quem]

    def agente(self, d: Desenho, a: Agente, tools: list[str], f: Folha) -> None:
        colegas = d.de(a.id, "consulta")
        args = [f"name={texto(a.nome)}", f"role={texto(a.descricao)}", f"model={a.llm}", f"instructions={self.sistema(d, a)}", f"tools=[{', '.join(tools)}]", "telemetry=False"]
        if colegas:
            args = [f"members=[{', '.join(q.var for q in colegas)}]", "mode=TeamMode.coordinate", *args, f"max_iterations={a.passos}"]
        chamada(f"{a.var} = {'Team' if colegas else 'Agent'}(", args, f, *a.blocos, a.limite_em, *(q.id for q in colegas))

    def sistema(self, d: Desenho, a: Agente) -> str:
        return super().sistema(d, a).replace(" + CHEFE", "")  # o Team já explica ao líder como delegar

    def nativo(self, d: Desenho, f: Folha) -> None:
        passos = [f"Step(name={texto(a.var)}, {'team' if d.de(a.id, 'consulta') else 'agent'}={a.var})" for a in d.fila or []]
        chamada("equipe = Workflow(", ['name="equipe"', f"steps=[{', '.join(passos)}]", "telemetry=False"], f, d.no, *(r.de for r in d.fluxo), *(r.para for r in d.fluxo))
        f.pular(2)
        f("def conversar(pedido: str) -> str:", d.no)
        f("    return str(equipe.run(pedido).content).strip()")
