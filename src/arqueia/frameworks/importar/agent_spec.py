"""Agent Spec: agentes e fluxos em JSON ou YAML, sem framework. Aqui se lê; quem escreve é ``frameworks/agent_spec.py``."""

from __future__ import annotations

import json
from typing import Any

import yaml

from arqueia.equipe.contrato import Relacao
from arqueia.frameworks.agent_spec import marca
from arqueia.frameworks.importar import segredos
from arqueia.frameworks.importar.agentes import bonito
from arqueia.frameworks.importar.lido import FIM, INICIO, AgenteLido, Caminho, EquipeLida, Lido, Pronto, Trecho

NOME, ID = "Agent Spec", "agent_spec"
AGENTES = ("Agent", "SpecializedAgent")
EQUIPES = ("Swarm", "ManagerWorkers", "Flow")
FUNDO = 60


def _abrir(nome: str, t: str) -> dict[str, Any] | None:
    if not nome.endswith((".json", ".yaml", ".yml")) or "component_type" not in t:
        return None
    try:
        d = json.loads(t) if nome.endswith(".json") else yaml.safe_load(t)
    except (ValueError, yaml.YAMLError, RecursionError):
        return None
    return d if isinstance(d, dict) and d.get("component_type") in (*AGENTES, *EQUIPES) else None


def _anotado(d: dict[str, Any]) -> dict[str, Any]:
    meta = d.get("metadata")
    x = meta.get("arqueia") if isinstance(meta, dict) else None
    return x if isinstance(x, dict) else {}


class _Spec:
    def __init__(self, raiz: dict[str, Any], arquivo: str, texto: str, l: Lido) -> None:
        self.arquivo, self.texto, self.l = arquivo, texto, l
        self.partes: dict[str, dict[str, Any]] = {}
        self.feitos: dict[str, AgenteLido] = {}
        self.tarefas: dict[str, str] = {}  # agente → a tarefa, que a Arqueia escreveu no fim do prompt
        self._juntar(raiz, 0)

    def _juntar(self, d: Any, fundo: int) -> None:
        """As partes ditas uma vez e citadas em outros lugares por ``$component_ref``."""
        if fundo > FUNDO:
            return
        if isinstance(d, dict):
            for k, v in (d.get("$referenced_components") or {}).items() if isinstance(d.get("$referenced_components"), dict) else []:
                if isinstance(v, dict):
                    self.partes.setdefault(str(k), v)
            if "component_type" in d and "id" in d:
                self.partes.setdefault(str(d["id"]), d)
            d = list(d.values())
        if isinstance(d, list):
            for v in d:
                self._juntar(v, fundo + 1)

    def ver(self, d: Any) -> dict[str, Any]:
        if isinstance(d, dict) and "$component_ref" in d:
            d = self.partes.get(str(d["$component_ref"]))
        return d if isinstance(d, dict) else {}

    def lista(self, v: Any) -> list[dict[str, Any]]:
        return [self.ver(x) for x in v] if isinstance(v, list) else []

    def linha(self, nome: str) -> int:
        i = self.texto.find(json.dumps(nome, ensure_ascii=False))
        return self.texto.count("\n", 0, i if i >= 0 else max(0, self.texto.find(nome))) + 1

    # -------------------------------------------------------- agentes
    def agente(self, d: dict[str, Any]) -> AgenteLido | None:
        if d.get("component_type") == "SpecializedAgent":
            extra = self.ver(d.get("agent_specialization_parameters"))
            base = self.ver(d.get("agent"))
            d = {**base, "id": d.get("id"), "name": d.get("name"), "system_prompt": "\n\n".join(str(q) for q in (base.get("system_prompt"), extra.get("additional_instructions")) if q), "tools": [*(base.get("tools") or []), *(extra.get("additional_tools") or [])]}
        if d.get("component_type") not in AGENTES:
            return None
        k = str(d.get("id") or id(d))
        if k in self.feitos:
            return self.feitos[k]
        nome = str(d.get("name") or "Agente")
        a = self.feitos[k] = AgenteLido(f"a{len(self.l.agentes)}", bonito(nome), self.arquivo, self.linha(nome), str(d.get("system_prompt") or "").strip(), str(d.get("description") or "").strip(), modelo=str(self.ver(d.get("llm_config")).get("model_id") or ""))
        x = _anotado(d)
        a.quando, a.passos = str(x.get("quando") or ""), x["passos"] if isinstance(x.get("passos"), int) else 0
        if a.modelo == "escolha-o-modelo":
            a.modelo = ""
        if (extra := str(x.get("acrescimo") or "")) and a.prompt.endswith(extra.strip()):
            a.prompt = a.prompt.removesuffix(extra.strip()).strip()
            self.tarefas[a.chave] = str(x.get("tarefa") or "")
        self.l.agentes.append(a)
        for t in self.lista(d.get("tools")) + self.lista(d.get("toolboxes")):
            self._ferramenta(a, t)
        return a

    def _ferramenta(self, a: AgenteLido, t: dict[str, Any]) -> None:
        tipo, nome = str(t.get("component_type")), str(t.get("name") or "ferramenta")
        ligacao = self.ver(t.get("client_transport"))
        if ligacao.get("url"):
            a.prontos.append(Pronto(nome, "mcp", {"nome": nome, "transporte": "endereco", "endereco": str(ligacao["url"])}))
        elif ligacao.get("command"):
            a.prontos.append(Pronto(nome, "mcp", {"nome": nome, "transporte": "programa", "comando": " ".join([str(ligacao["command"]), *map(str, ligacao.get("args") or [])])}))
        else:
            motivo = {"ServerTool": "O formato diz só o nome e os parâmetros. O código dela fica com quem roda o agente.", "ClientTool": "Ela roda no programa de quem chama o agente.", "RemoteTool": "Ela chama um endereço da internet. Use o bloco Servidor MCP, se o serviço tiver um."}.get(tipo, f"A Arqueia não tem um bloco para {tipo}.")
            a.trechos.append(Trecho(nome, self.arquivo, self.linha(nome), json.dumps(t, ensure_ascii=False, indent=1)[:20_000], motivo, str(t.get("description") or "")[:400]))

    # -------------------------------------------------------- equipes
    def equipe(self, d: dict[str, Any]) -> None:
        jeito = {"Swarm": self._swarm, "ManagerWorkers": self._gerente, "Flow": self._fluxo}[d["component_type"]]
        e = EquipeLida(bonito(str(d.get("name") or "Equipe")), "grafo", [])
        jeito(d, e)
        e.agentes = list(dict.fromkeys(e.agentes))
        e.tarefas = {k: t for k in e.agentes if (t := e.tarefas.get(k) or self.tarefas.get(k))}
        if len(e.agentes) > 1:
            self.l.equipes.append(e)

    def _um(self, d: dict[str, Any], e: EquipeLida) -> str:
        """Um agente da equipe. Uma equipe dentro de outra entra pelo primeiro agente dela."""
        if a := self.agente(d):
            e.agentes.append(a.chave)
            return a.chave
        if d.get("component_type") == "ManagerWorkers" and (chefe := self._um(self.ver(d.get("group_manager")), e)):
            novos = [Caminho(chefe, q, "consulta") for w in self.lista(d.get("workers")) if (q := self._um(w, e)) and q != chefe]
            e.caminhos += [c for c in novos if c not in e.caminhos]
            return chefe
        if d.get("component_type") in EQUIPES:
            antes = len(self.l.equipes)
            self.equipe(d)
            if len(self.l.equipes) > antes:
                e.faltou.append(f"{d.get('name')} é uma equipe dentro desta. Ela veio à parte, e aqui está só o primeiro agente dela.")
                return self._um_chave(self.l.equipes[-1].agentes[0], e)
        e.faltou.append(f"Uma parte do tipo {d.get('component_type') or 'desconhecido'} não tem bloco na Arqueia.")
        return ""

    @staticmethod
    def _um_chave(k: str, e: EquipeLida) -> str:
        e.agentes.append(k)
        return k

    def _swarm(self, d: dict[str, Any], e: EquipeLida) -> None:
        e.forma = "passagem"
        e.caminhos.append(Caminho(INICIO, self._um(self.ver(d.get("first_agent")), e)))
        for par in d.get("relationships") or []:
            de, para = (self._um(self.ver(q), e) for q in par[:2])
            if de and para:
                e.caminhos.append(Caminho(de, para, "passa"))
        if any(c.tipo == "consulta" for c in e.caminhos):
            e.forma = "grafo"
        e.caminhos = [c for c in e.caminhos if c.para] + [Caminho(a, FIM) for a in dict.fromkeys(e.agentes)]

    def _gerente(self, d: dict[str, Any], e: EquipeLida) -> None:
        e.forma = "supervisor"
        if chefe := self._um(d, e):
            e.caminhos = [Caminho(INICIO, chefe), *e.caminhos, Caminho(chefe, FIM)]

    def _fluxo(self, d: dict[str, Any], e: EquipeLida) -> None:
        nos = {str(n.get("id")): n for n in [*self.lista(d.get("nodes")), self.ver(d.get("start_node"))] if n}
        chave: dict[str, str] = {}
        for k, n in nos.items():
            tipo = n.get("component_type")
            if tipo in ("StartNode", "EndNode"):
                chave[k] = INICIO if tipo == "StartNode" else FIM
            elif tipo == "AgentNode" and (a := self._um(self.ver(n.get("agent")), e)):
                chave[k] = a
            elif tipo == "BranchingNode":
                chave[k] = ""
            else:
                chave[k] = ""
                e.trechos.append(Trecho(str(n.get("name") or tipo), self.arquivo, self.linha(str(n.get("name"))), json.dumps(n, ensure_ascii=False, indent=1)[:20_000], f"A Arqueia não tem um bloco para {tipo}. O caminho segue sem ele."))
        fios = [(str(self.ver(c.get("from_node")).get("id")), str(self.ver(c.get("to_node")).get("id")), c.get("from_branch"), c) for c in self.lista(d.get("control_flow_connections"))]
        fios = [f for f in fios if f[0] in chave and f[1] in chave]
        if not self._como_era(d, e, chave):
            self._caminhos(e, chave, nos, fios)

    @staticmethod
    def _como_era(d: dict[str, Any], e: EquipeLida, chave: dict[str, str]) -> bool:
        """O arquivo saiu da Arqueia, e ninguém mudou os caminhos: vale o desenho de lá, que diz mais que o formato."""
        x = _anotado(d)
        if x.get("marca") != marca(d) or x.get("forma") not in ("sequencia", "grafo"):
            return False
        de = {i: chave.get(str(no), "") for i, no in (x.get("agentes") or {}).items()} | {INICIO: INICIO, FIM: FIM}
        try:
            rs = [Relacao(**r) for r in x["caminhos"]]
            novos = [Caminho(de[r.de], de[r.para], r.tipo, r.se.model_dump() if r.se else None, r.voltas) for r in rs if r.tipo != "consulta"]
        except (KeyError, TypeError, ValueError):
            return False
        if not all(c.de and c.para for c in novos):
            return False
        e.forma, e.caminhos = x["forma"], [*e.caminhos, *novos]
        return True

    def _caminhos(self, e: EquipeLida, chave: dict[str, str], nos: dict[str, Any], fios: list[Any]) -> None:
        def segue(k: str, ramo: Any, vistos: tuple[str, ...]) -> list[tuple[str, Any]]:
            """Até onde um fio leva, passando pelo que não é agente."""
            if chave[k] or k in vistos:
                return [(chave[k], ramo)] if chave[k] else []
            mapa = nos[k].get("mapping") or {}
            out = []
            for de, para, r, _ in fios:
                if de == k:
                    valor = next((v for v, q in mapa.items() if q == r), None) if isinstance(mapa, dict) else None
                    out += segue(para, {"op": "contem", "valor": str(valor)} if valor is not None else {"op": "senao", "valor": ""} if mapa else ramo, (*vistos, k))
            return out

        for de, para, _, _ in fios:
            if not chave[de]:
                continue
            for alvo, se in segue(para, None, ()):
                if alvo != chave[de] and alvo != INICIO:
                    e.caminhos.append(Caminho(chave[de], alvo, "depois", se))
        saem = [c.de for c in e.caminhos if c.de != INICIO]
        reta = not any(c.se or c.voltas for c in e.caminhos) and len(saem) == len(set(saem)) and sum(c.de == INICIO for c in e.caminhos) == 1 and all(c.tipo == "depois" for c in e.caminhos)
        e.forma = "sequencia" if reta else "grafo"


def ler(arquivos: dict[str, str], nome: str = "") -> Lido | None:
    """``None``: não há Agent Spec aqui. Se o projeto também tem código, vale o código."""
    if any(a.endswith(".py") for a in arquivos):
        return None
    l = Lido(NOME, ID, nome)
    for a, bruto in arquivos.items():
        t, achados = segredos.tirar(a, bruto)
        if (d := _abrir(a, t)) is None:
            continue
        l.segredos += achados
        l.arquivos += 1
        s = _Spec(d, a, t, l)
        if d["component_type"] in EQUIPES:
            s.equipe(d)
        else:
            s.agente(d)
    return l if l.agentes else None
