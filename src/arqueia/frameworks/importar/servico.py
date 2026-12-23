"""Importar em dois tempos: primeiro a conferência, e só depois, se a pessoa quiser, o projeto (RF-1134)."""

from __future__ import annotations

import json
import threading
import uuid
from collections import OrderedDict
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import numpy as np

from arqueia.agente.rede import ollama_modelos
from arqueia.armazenamento.arquivos import desempacotar
from arqueia.armazenamento.projetos import nome_limpo
from arqueia.dominio.grafo import Grafo
from arqueia.dominio.tabela import importar as ler_tabela
from arqueia.erros import ErroArqueia, NaoAchado
from arqueia.frameworks import volta
from arqueia.frameworks.importar import abrir
from arqueia.frameworks.importar.desenhar import desenhar
from arqueia.frameworks.importar.isolado import ler_isolado
from arqueia.frameworks.importar.ler import limpar
from arqueia.frameworks.tradutores import TODOS
from arqueia.servico.entrada import guardar_tabela

if TYPE_CHECKING:
    from arqueia.servico.laboratorio import Laboratorio

GUARDA = 4  # leituras à espera da pessoa
Encher = Callable[[str, Grafo], None]


class Importacoes:
    def __init__(self, lab: Laboratorio) -> None:
        self.lab, self.trava = lab, threading.Lock()
        self.lidas: OrderedDict[str, tuple[str, Grafo, Encher]] = OrderedDict()

    def ler(self, dados: dict[str, bytes], nome: str) -> dict[str, Any]:
        """A conferência. Nada é criado, e o projeto original não é tocado."""
        textos = abrir.em_texto(dados)
        guardado = volta.ler(textos)
        if guardado and guardado[1]:
            g, c, encher = self._de_volta(guardado[0], textos, dados)
        else:
            textos.pop(volta.ARQUIVO, None)
            daqui = set(ollama_modelos() or [])
            g, c = desenhar(ler_isolado(textos, nome_limpo(nome, "")), daqui.__contains__)
            if guardado:
                c["avisos"].insert(0, "Este projeto saiu da Arqueia, mas o código mudou depois. Li o código como ele está agora. As tabelas e os modelos treinados não voltam.")

            def encher(_: str, __: Grafo) -> None:
                return None

        i = uuid.uuid4().hex[:12]
        c |= {"id": i, "nome": nome_limpo(c["nome"] or nome, "Projeto importado"), "blocos": sum(n.pai is None for n in g.nos)}
        with self.trava:
            self.lidas[i] = (c["nome"], g, encher)
            while len(self.lidas) > GUARDA:
                self.lidas.popitem(last=False)
        return c

    def criar(self, i: str, nome: str) -> str:
        with self.trava:
            if i not in self.lidas:
                raise NaoAchado("Esta leitura não está mais aberta. Escolha o projeto de novo.")
            padrao, g, encher = self.lidas[i]
        pid = self.lab.dep.criar(nome or padrao)
        try:
            g = g.model_copy(deep=True)
            encher(pid, g)
            self.lab.dep.gravar_grafo(pid, g)
        except Exception:
            self.lab.excluir(pid)
            raise
        self.esquecer(i)
        return pid

    def esquecer(self, i: str) -> None:
        with self.trava:
            self.lidas.pop(i, None)

    # -------------------------------------------------------- o que saiu daqui
    def _de_volta(self, c: dict[str, Any], textos: dict[str, str], dados: dict[str, bytes]) -> tuple[Grafo, dict[str, Any], Encher]:
        """O desenho como era, com as tabelas e os modelos treinados que foram junto."""
        g: Grafo = c["grafo"]
        ids = {n.id: n for n in g.nos}
        tabelas = {no: dados[f"dados/{a}"] for no, a in c["dados"].items() if no in ids and ids[no].tipo == "tabela" and f"dados/{a}" in dados}
        modelos = {no: _modelo(f"modelos/{p}", textos, dados) for no, p in c["modelos"].items() if no in ids and ids[no].bloco.familia in FONTES}

        def encher(pid: str, novo: Grafo) -> None:
            for no, bruto in tabelas.items():
                novo.no(no).params["arquivo"] = guardar_tabela(self.lab.dep, pid, ler_tabela("tabela.csv", bruto))
            for no, m in modelos.items():
                if m:
                    self.lab.dep.guardar_versao(pid, no, _ficha(novo, no, m[0]), m[1])

        agentes = [n for n in g.nos if n.tipo == "cap_agente"]
        falta = [f"Escolher o modelo de {n.rotulo}." for n in agentes if (q := g.nucleo(n.id)) is None or not str(q.params["modelo"]).strip()]
        falta += [f"Preencher de novo {n.rotulo}. Os endereços não vão no projeto gerado." for n in g.nos if n.tipo in ("mcp", "a2a", "membro_fora")]
        mudou = [f"{ids[no].rotulo} voltou como a tabela que foi no projeto." for no in tabelas]
        mudou += [f"{ids[no].rotulo} voltou treinado. Para treinar de novo, ligue os dados dele." if m else f"{ids[no].rotulo} voltou sem o treino, porque faltam os arquivos dele." for no, m in modelos.items()]
        return g, {
            "framework": TODOS[c["framework"]].nome if c["framework"] in TODOS else "Arqueia", "nome": str(c["nome"]), "arquivos": len(textos), "daqui": True,
            "agentes": [{"nome": n.rotulo, "funcao": n.params["funcao"], "modelo": "", "arquivo": "equipe.py", "linha": 0, "tem": len(g.instrumentos(n.id))} for n in agentes],
            "equipes": [{"nome": n.rotulo, "forma": n.params["forma"], "agentes": [q.rotulo for p in g.filhos(n.id) if p.tipo == "membro" and (q := g.agente_de(p))]} for n in g.nos if n.tipo == "cap_equipe"],
            "fora": [{"nome": n.rotulo, "arquivo": n.params["origem"], "linha": n.params["linha"], "codigo": n.params["codigo"], "motivo": n.params["motivo"], "roda": bool(n.params["funcao"]), "no": n.id, "agente": ids[n.pai].rotulo if n.pai else ""} for n in g.nos if n.tipo == "codigo"],
            "mudou": mudou, "falta": falta, "segredos": limpar(textos)[1], "avisos": [],
        }, encher


FONTES = {"texto": "textos", "tabela": "tabela", "serie": "serie"}


def _modelo(pasta: str, textos: dict[str, str], dados: dict[str, bytes]) -> tuple[dict[str, Any], dict[str, np.ndarray]] | None:
    """Os pesos são só números: o formato é lido sem aceitar objetos do Python."""
    try:
        m = json.loads(textos[f"{pasta}/modelo.json"])
        pesos = desempacotar(dados[f"{pasta}/pesos.npz"])
        return ({k: m[k] for k in ("familia", "nome", "modelo", "medidas", "leitura")} | {"prompt": m.get("prompt", "")}, {**pesos, "erros": np.zeros(0)}) if m["familia"] in FONTES else None
    except (KeyError, ValueError, TypeError, ErroArqueia):
        return None


def _ficha(g: Grafo, no: str, m: dict[str, Any]) -> dict[str, Any]:
    """O retrato que o modelo teria se tivesse sido treinado neste projeto. Os dados do treino não vieram."""
    dentro = {n.id for n in g.filhos(no)}
    return {
        **{k: v for k, v in m.items() if k != "prompt"}, "params": g.no(no).params, "fonte": {"tipo": FONTES[m["familia"]], "params": {}}, "assinatura": g.assinatura(no),
        "desenho": {"nos": [n.model_dump(exclude_none=True) for n in g.filhos(no)], "fios": [f.model_dump() for f in g.fios if f.de in dentro]}, "impressao": "", "ms": 0,
    }
