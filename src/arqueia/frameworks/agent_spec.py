"""Escreve uma equipe em Agent Spec, o formato aberto que não depende de framework (RF-1117). Quem lê é ``importar/agent_spec.py``.

O formato descreve um passo de cada vez. O que ele não diz vai em ``metadata.arqueia``, que os outros programas ignoram.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any

from arqueia.equipe.contrato import FIM, INICIO, Condicao, Relacao
from arqueia.erros import ErroArqueia
from arqueia.frameworks.contrato import Agente, Desenho, Funcao, Llm, Nota

VERSAO = "25.4.2"
OLLAMA = "http://localhost:11434"
SEM_MODELO = "escolha-o-modelo"
TIPOS = {"str": "string", "int": "integer", "float": "number", "bool": "boolean"}
SENAO, ESCOLHA, RESPOSTA, PEDIDO = "default", "caminho", "resposta", "pedido"
Peca = dict[str, Any]


def marca(fluxo: Peca) -> str:
    """Muda se alguém mexer nos caminhos do arquivo. Aí o que vale é o arquivo, e não o que a Arqueia anotou."""
    fios = [(c.get("from_node"), c.get("from_branch"), c.get("to_node")) for c in fluxo.get("control_flow_connections") or [] if isinstance(c, dict)]
    return hashlib.sha256(json.dumps(sorted(json.dumps(f, sort_keys=True) for f in fios)).encode()).hexdigest()


def frase(se: Condicao) -> str:
    return {"contem": f"a resposta contém “{se.valor}”", "igual": f"a resposta é “{se.valor}”", "maior": f"o número da resposta é maior que {se.valor}", "menor": f"o número da resposta é menor que {se.valor}", "opcao": f"a escolha é “{se.valor}”", "senao": "nenhum dos outros vale"}[se.op]


def _valor(t: str) -> str:
    """No formato, duas chaves abrem um campo a preencher. No texto da pessoa, são só texto."""
    return t.replace("{{", "{ {")


def _texto(titulo: str, como: str = "", padrao: str | None = None) -> Peca:
    return {"title": titulo, "type": "string", **({"description": como} if como else {}), **({"default": padrao} if padrao is not None else {})}


def _esquema(tipo: str) -> Peca:
    base = tipo.replace(" | None", "").strip()
    if base.startswith("Literal["):
        return {"type": "string", "enum": re.findall(r'"([^"]*)"', base)}
    if base.startswith("list"):
        return {"type": "array", "items": {"type": TIPOS.get(base[5:-1], "string")}}
    return {"type": "object", "additionalProperties": {}} if base.startswith("dict") else {"type": TIPOS.get(base, "string")}


def _padrao(p: str | None) -> Peca:
    return {} if p is None else {"default": {"None": None, "True": True, "False": False}[p] if p in ("None", "True", "False") else json.loads(p)}


class _Escrita:
    def __init__(self, d: Desenho) -> None:
        self.d, self.partes = d, {}
        self.notas = [n for n in d.notas if n.nivel == "nao"]

    def id(self, *de: str) -> str:
        """O mesmo desenho dá sempre o mesmo arquivo."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(("arqueia", self.d.no, *de))))

    def parte(self, tipo: str, chave: str, nome: str, como: str | None = None, meta: Peca | None = None, **x: Any) -> Peca:
        i = self.id(tipo, chave)
        self.partes[i] = {"component_type": tipo, "id": i, "name": nome, "description": como, "metadata": {"arqueia": meta} if meta else {}, **x}
        return {"$component_ref": i}

    # -------------------------------------------------------- agentes
    def llm(self, l: Llm) -> Peca:
        return self.parte("OllamaConfig", l.var, l.rotulo or l.var, model_id=l.modelo or SEM_MODELO, url=OLLAMA)

    def ferramenta(self, f: Funcao) -> Peca:
        entra = [{"title": p.nome, **_esquema(p.tipo), **({"description": p.como} if p.como else {}), **_padrao(p.padrao)} for p in f.params]
        for e in entra:
            if "default" in e and e["default"] is None:  # pode vir vazio
                e["anyOf"] = [{k: e.pop(k) for k in ("type", "items", "enum") if k in e}, {"type": "null"}]
        return self.parte("ServerTool", f.nome, f.nome, f.como, inputs=entra, outputs=[_texto(RESPOSTA)], requires_confirmation=False)

    def agente(self, a: Agente, extra: str = "", entra: list[Peca] | None = None, sai: list[Peca] | None = None) -> Peca:
        fs = {f.nome: f for f in self.d.funcoes}
        meta = {"quando": a.quando, "passos": a.passos, **({"acrescimo": extra} if extra else {}), **({"tarefa": a.tarefa} if a.tarefa else {})}
        return self.parte(
            "Agent", a.id, a.nome, a.descricao if not a.funcao else a.funcao, meta, inputs=entra or [], outputs=sai or [],
            llm_config=self.llm(next(l for l in self.d.llms if l.var == a.llm)), system_prompt=_valor(a.instrucoes) + extra,
            tools=[self.ferramenta(fs[n]) for n in a.ferramentas], toolboxes=[], human_in_the_loop=not entra,
        )

    def com_ajuda(self, a: Agente, eu: Peca, vindo: tuple[str, ...] = (), **portas: Any) -> Peca:
        """Quem consulta colegas vira o gerente de um grupo. O colega que também consulta vira um grupo dentro deste."""
        outros = [q for q in self.d.de(a.id, "consulta") if q.id not in (*vindo, a.id)]
        if not outros:
            return eu
        return self.parte("ManagerWorkers", a.id, self.d.nome if not vindo and self.d.forma == "supervisor" else f"{a.nome} e colegas", None, {"chefe": a.id}, **({"inputs": [], "outputs": []} | portas), group_manager=eu, workers=[self.com_ajuda(q, self.agente(q, self._tarefa(q)), (*vindo, a.id)) for q in outros])

    @staticmethod
    def _tarefa(a: Agente) -> str:
        return f"\n\nTarefa: {_valor(a.tarefa)}" if a.tarefa else ""

    # -------------------------------------------------------- um passo depois do outro
    def ordem(self) -> list[str]:
        """Quem trabalha antes vem antes. Os caminhos que voltam não contam."""
        voltam, d = self.d.voltam, self.d
        faltam = {a.id: {r.de for r in d.relacoes if r.para == a.id and r.tipo != "consulta" and r.de != INICIO and id(r) not in voltam and r.tipo == "depois"} for a in d.agentes if any(r.para == a.id and r.tipo != "consulta" for r in d.relacoes)}
        out: list[str] = []
        while faltam:
            k = next((q for q, antes in faltam.items() if not antes & faltam.keys()), next(iter(faltam)))
            del faltam[k]
            out.append(k)
        return out

    def fluxo(self) -> Peca:
        d, ordem = self.d, self.ordem()
        saem: dict[str, list[Relacao]] = {i: [r for r in d.relacoes if r.de == i and r.tipo != "consulta"] for i in [INICIO, *ordem]}
        tem_ramo = {i for i, rs in saem.items() if any(r.se or r.tipo == "passa" for r in rs)}
        junto = any(len(rs) > 1 for i, rs in saem.items() if i not in tem_ramo)
        if junto and tem_ramo:
            raise ErroArqueia("O Agent Spec segue um caminho de cada vez, e esta equipe abre caminhos ao mesmo tempo e também tem condições. Leve o código de um dos frameworks.")
        if junto:
            self.notas.append(Nota("parecido", "Ao mesmo tempo", "O Agent Spec segue um agente de cada vez. Quem aqui trabalha ao mesmo tempo, lá trabalha em fila, com as mesmas entradas."))
        if any(r.voltas for r in d.relacoes):
            self.notas.append(Nota("parecido", "Limite de voltas", "O formato não diz quantas vezes um caminho pode voltar. O limite vai anotado, e só a Arqueia o lê."))
        if tem_ramo:
            self.notas.append(Nota("parecido", "Condições", "O Agent Spec só compara valores exatos. O agente passa a dizer, junto da resposta, qual caminho seguir, e segue um só."))
        quem = {a.id: a for a in d.agentes}
        nos: dict[str, Peca] = {INICIO: self.parte("StartNode", INICIO, "Pedido", inputs=[_texto(PEDIDO)], outputs=[_texto(PEDIDO)], branches=["next"])}
        ramos: dict[str, dict[str, Relacao]] = {}
        chegam: dict[str, list[str]] = {i: list(dict.fromkeys(r.de for r in d.relacoes if r.para == i and r.tipo != "consulta" and r.de != INICIO)) for i in [*ordem, FIM]}
        for i in ordem:
            nos[i], ramos[i] = self._no(quem[i], [quem[q] for q in chegam[i]], saem[i] if i in tem_ramo else [])
        ultimos = [q for q in ordem if q in chegam[FIM]]
        entra = [_texto(f"{RESPOSTA}_{n}" if len(ultimos) > 1 else RESPOSTA, padrao="" if len(ultimos) > 1 else None) for n, _ in enumerate(ultimos, 1)]
        nos[FIM] = self.parte("EndNode", FIM, "Resposta", inputs=entra, outputs=entra, branches=[], branch_name="next")
        fios, dados = self._fios(nos, ramos, saem, ordem, junto), []
        for i in ordem:
            dados.append(self._dado(nos[INICIO], PEDIDO, nos[i], PEDIDO))
            dados += [self._dado(nos[q], RESPOSTA, nos[i], f"de_{n}") for n, q in enumerate(chegam[i], 1)]
        dados += [self._dado(nos[q], RESPOSTA, nos[FIM], e["title"]) for q, e in zip(ultimos, entra, strict=True)]
        for i, rs in ramos.items():
            if rs:
                dados.append(self._dado(nos[i], ESCOLHA, nos[f"{i}?"], ESCOLHA))
        x = {"inputs": [_texto(PEDIDO)], "outputs": entra, "start_node": nos[INICIO], "nodes": list(nos.values()), "control_flow_connections": fios, "data_flow_connections": dados}
        no_de = {i: nos[i]["$component_ref"] for i in ordem}
        meta = {"forma": d.forma, "marca": marca(x), "agentes": no_de, "caminhos": [r.model_dump(exclude_none=True) for r in d.relacoes]}
        return self.parte("Flow", "fluxo", d.nome, None, meta, **x)

    def _no(self, a: Agente, antes: list[Agente], saidas: list[Relacao]) -> tuple[Peca, dict[str, Relacao]]:
        """O agente dentro do fluxo: o que ele recebe entra pelo prompt, e a escolha de caminho sai junto da resposta."""
        ramos = {f"caminho_{n}": r for n, r in enumerate((r for r in saidas if not (r.se and r.se.op == "senao")), 1)}
        entra = [_texto(PEDIDO), *(_texto(f"de_{n}", f"o que {q.nome} respondeu", "") for n, q in enumerate(antes, 1))]
        extra = f"{self._tarefa(a)}\n\nPedido: {{{{{PEDIDO}}}}}" + "".join(f"\n\n{_valor(q.nome)} respondeu: {{{{de_{n}}}}}" for n, q in enumerate(antes, 1))
        sai = [_texto(RESPOSTA)]
        if ramos:
            nomes = {q.id: q.nome for q in self.d.agentes} | {FIM: "terminar"}
            regra = "; ".join(f"{k}: se {frase(r.se) if r.se else f'{nomes[r.para]} deve continuar' if r.tipo == 'passa' else 'for a vez de ' + nomes[r.para]}" for k, r in ramos.items())
            sai.append({**_texto(ESCOLHA, f"{regra}; {SENAO}: nos outros casos"), "enum": [*ramos, SENAO]})
        eu = self.agente(a, extra, entra, sai)
        return self.parte("AgentNode", a.id, a.nome, None, {"agente": a.id}, inputs=entra, outputs=sai, branches=["next"], agent=self.com_ajuda(a, eu, inputs=entra, outputs=sai)), ramos

    def _fios(self, nos: dict[str, Peca], ramos: dict[str, dict[str, Relacao]], saem: dict[str, list[Relacao]], ordem: list[str], junto: bool) -> list[Peca]:
        if junto:
            linha = [INICIO, *ordem, FIM]
            return [self._fio(nos[a], nos[b]) for a, b in zip(linha, linha[1:], strict=False)]
        fios = []
        for i, rs in saem.items():
            if not (ramos.get(i)):
                if rs:
                    fios.append(self._fio(nos[i], nos[rs[0].para]))
                continue
            nos[f"{i}?"] = q = self.parte("BranchingNode", i, f"Depois de {next(a.nome for a in self.d.agentes if a.id == i)}", inputs=[_texto(ESCOLHA)], outputs=[], branches=sorted({*ramos[i], SENAO}), mapping={k: k for k in ramos[i]})
            fios.append(self._fio(nos[i], q))
            fios += [self._fio(q, nos[r.para], k) for k, r in ramos[i].items()]
            senao = next((r.para for r in rs if r.se and r.se.op == "senao"), FIM)
            fios.append(self._fio(q, nos[senao], SENAO))
        return fios

    def _fio(self, de: Peca, para: Peca, ramo: str | None = None) -> Peca:
        i = self.id("fio", de["$component_ref"], para["$component_ref"], ramo or "")
        return {"component_type": "ControlFlowEdge", "id": i, "name": f"fio_{i[:8]}", "description": None, "metadata": {}, "from_node": de, "from_branch": ramo, "to_node": para}

    def _dado(self, de: Peca, sai: str, para: Peca, entra: str) -> Peca:
        i = self.id("dado", de["$component_ref"], sai, para["$component_ref"], entra)
        return {"component_type": "DataFlowEdge", "id": i, "name": f"dado_{i[:8]}", "description": None, "metadata": {}, "source_node": de, "source_output": sai, "destination_node": para, "destination_input": entra}

    # -------------------------------------------------------- a equipe
    def tudo(self) -> Peca:
        d = self.d
        if len(d.agentes) == 1:
            return self.agente(d.agentes[0], self._tarefa(d.agentes[0]))
        if d.forma == "passagem":
            um = {a.id: self.com_ajuda(a, self.agente(a, self._tarefa(a))) for a in d.agentes}
            return self.parte("Swarm", "equipe", d.nome, inputs=[], outputs=[], first_agent=um[d.entrada[0].id], relationships=[[um[r.de], um[r.para]] for r in d.relacoes if r.tipo == "passa"], handoff="always")
        if d.forma in ("sequencia", "grafo"):
            return self.fluxo()
        chefe = d.entrada[0] if d.entrada else d.agentes[0]
        return self.com_ajuda(chefe, self.agente(chefe, self._tarefa(chefe)))


def escrever(d: Desenho) -> tuple[Peca, list[Nota]]:
    e = _Escrita(d)
    raiz = e.partes.pop(e.tudo()["$component_ref"])
    if d.funcoes:
        e.notas.append(Nota("parecido", "Ferramentas", "O formato leva o nome, a descrição e os parâmetros de cada ferramenta, e não o código. O código vai no projeto de um framework."))
    if sem := [l for l in d.llms if not l.modelo]:
        e.notas.append(Nota("parecido", "Modelo", f"Falta dizer qual LLM usar. No arquivo está “{SEM_MODELO}”.", [l.no for l in sem]))
    return {**raiz, "$referenced_components": e.partes, "agentspec_version": VERSAO}, e.notas
