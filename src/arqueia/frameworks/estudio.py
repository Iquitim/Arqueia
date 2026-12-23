"""O que a tela pede: o código de um desenho, o projeto para levar e a conversa em um framework."""

from __future__ import annotations

import json
import shutil
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from arqueia.agente import trazido
from arqueia.agente.rede import ollama_modelos
from arqueia.equipe import contrato as ct
from arqueia.erros import ErroArqueia
from arqueia.exportar.pacote import nome_ollama
from arqueia.frameworks import agent_spec, desenho, projeto, volta
from arqueia.frameworks.ambiente import Ambientes
from arqueia.frameworks.contrato import Desenho, Projeto
from arqueia.frameworks.importar.executar import ambiente_de, executar
from arqueia.frameworks.importar.servico import Importacoes
from arqueia.frameworks.rodar import Corrida, assinatura, por_aqui, por_servico
from arqueia.frameworks.tradutores import TODOS

if TYPE_CHECKING:
    from arqueia.servico.laboratorio import Laboratorio

ABERTAS = 2  # projetos abertos ao mesmo tempo: é o que cabe em uma comparação
Chave = tuple[str, str, str]


class Estudio:
    def __init__(self, lab: Laboratorio, nomes_servidos: Callable[[str], dict[str, str]]) -> None:
        """``nomes_servidos``: os modelos de um projeto que o serviço local atende agora, bloco → nome."""
        self.lab, self.nomes = lab, nomes_servidos
        self.ambientes = Ambientes(lab.pastas.raiz, lab.abertos.baixas)
        self.corridas: dict[Chave, tuple[str, Corrida]] = {}
        self.trava, self.rascunhos = threading.Lock(), lab.pastas.raiz / "frameworks-em-uso"
        shutil.rmtree(self.rascunhos, ignore_errors=True)
        lab.ao_fechar.append(self.fechar)
        self.importacoes = Importacoes(lab)
        lab.agente.executar = lambda codigo, funcao, de, args: executar(self.ambientes, codigo, funcao, de, args)

    def lista(self) -> list[dict[str, Any]]:
        amb = self.ambientes.ver()
        return [{"id": t.id, "nome": t.nome, "site": t.site, "licenca": t.licenca, "ideia": t.ideia, "palavras": t.palavras, "pacotes": list(t.pacotes), "formas": {k: {"nivel": n, "texto": x} for k, (n, x) in t.formas.items()}, "ambiente": amb[t.id]} for t in TODOS.values()]

    # -------------------------------------------------------- código
    def _montar(self, pid: str, cap: str, fw: str, junto: bool) -> tuple[Desenho, Projeto]:
        d = desenho.ler(pid, self.lab.grafo(pid), cap, self.lab.fluxo, None if junto else self.nomes(pid), lambda n: trazido.ligado(n, self.lab.agente.apr))
        return d, projeto.montar(d, projeto.tradutor(fw))

    def codigo(self, pid: str, cap: str, fw: str, junto: bool = True) -> dict[str, Any]:
        d, p = self._montar(pid, cap, fw, junto)
        return {"framework": fw, "forma": d.forma, "arquivos": p.arquivos, "mapa": p.mapa, "notas": [n.ver() for n in p.notas], "agentes": [{"id": a.id, "no": a.no, "nome": a.nome} for a in d.agentes], "ferramentas": {x.nome: x.no for x in d.funcoes}, "sem_llm": any(not l.modelo for l in d.llms), "modelos": {n: no for n, (no, _, _) in d.modelos.items()}, "vai_junto": sorted([*(f"dados/{n}" for n in d.dados), *(f"modelos/{n}" for n in d.modelos)])}

    def _tudo(self, pid: str, cap: str, fw: str, junto: bool) -> tuple[Desenho, dict[str, str | bytes]]:
        d, p = self._montar(pid, cap, fw, junto)
        return d, projeto.completar(p, d, projeto.tradutor(fw), lambda no, n: self.lab.dep.pesos(pid, no, n), lambda arq: volta.guardar(d, self.lab.grafo(pid), arq, fw))

    def zip(self, pid: str, cap: str, fw: str, junto: bool) -> tuple[str, bytes]:
        d, arquivos = self._tudo(pid, cap, fw, junto)
        nome = f"{nome_ollama(d.nome)}-{fw.replace('_', '-')}"
        return nome, projeto.zipar(arquivos, nome)

    def agent_spec(self, pid: str, cap: str) -> dict[str, Any]:
        d = desenho.ler(pid, self.lab.grafo(pid), cap, self.lab.fluxo, None, lambda n: trazido.ligado(n, self.lab.agente.apr))
        corpo, notas = agent_spec.escrever(d)
        return {"nome": f"{nome_ollama(d.nome)}.agent-spec.json", "texto": json.dumps(corpo, ensure_ascii=False, indent=2), "notas": [n.ver() for n in notas]}

    # -------------------------------------------------------- código trazido de fora
    def trazido(self, pid: str, no: str) -> dict[str, Any]:
        n = self.lab.grafo(pid).no(no)
        if n.tipo != "codigo":
            raise ErroArqueia("Este bloco não é um código trazido de fora.")
        de = str(n.params["de"])
        return {"ligado": trazido.ligado(n, self.lab.agente.apr), "marca": trazido.marca(n), "pronto": ambiente_de(self.ambientes, de) is not None, "framework": TODOS[de].nome if de in TODOS else "", "usa": desenho.bibliotecas(str(n.params["codigo"]))}

    def ligar(self, pid: str, no: str, marca: str, sim: bool) -> dict[str, Any]:
        """``marca``: a do código que a pessoa viu. Se ele mudou nesse meio-tempo, ela precisa ler de novo."""
        n = self.lab.grafo(pid).no(no)
        if n.tipo != "codigo" or not n.params["funcao"]:
            raise ErroArqueia("Este código não funciona sozinho, e por isso não pode ser ligado.")
        if marca != trazido.marca(n):
            raise ErroArqueia("O código mudou depois que você abriu. Leia de novo antes de ligar.")
        (self.lab.agente.apr.por if sim else self.lab.agente.apr.tirar)(marca)
        return self.trazido(pid, no)

    # -------------------------------------------------------- rodar
    def llms(self) -> list[dict[str, str]]:
        """Os LLMs que já estão neste computador."""
        ab, out = self.lab.abertos, []
        for m in ab.ver()["modelos"]:
            out += [{"ref": a["ref"], "nome": m["nome"], "de": "Catálogo"} for a in m["arquivos"] if a["tem"] and "agente" in m["categorias"]][:1]
        return out + [{"ref": n, "nome": n, "de": "Ollama"} for n in ollama_modelos() or []]

    def rodar(self, pid: str, cap: str, fw: str, texto: str, usar: str, servico: dict[str, str] | None) -> dict[str, Any]:
        t = projeto.tradutor(fw)
        amb = self.ambientes.de(t)
        if not amb.pronto:
            raise ErroArqueia(f"Prepare o ambiente do {t.nome} antes de rodar.")
        if not texto.strip():
            raise ErroArqueia("Escreva um pedido.")
        d, arquivos = self._tudo(pid, cap, fw, True)
        g = self.lab.grafo(pid)
        k = ct.ler(g, cap)
        modelos = {}
        for l in d.llms:
            n = g.no(l.no)
            ref = str(n.params["modelo"]).strip() if n.tipo == "llm" else usar
            if not ref and not servico:
                raise ErroArqueia("Escolha qual LLM vai decidir pelos agentes.")
            modelos[l.var] = (ref, str(n.params.get("ajuste") or "") if n.tipo == "llm" else "")
        falar = por_servico(**servico) if servico else por_aqui(self.lab.abertos, self.lab.agente.fila, modelos)
        marca = assinatura(arquivos, str(modelos), *(servico or {}).values())
        chave = (pid, cap, fw)
        with self.trava:
            velha = self.corridas.get(chave)
            if velha and velha[0] == marca and velha[1].viva:
                c = velha[1]
            else:
                if velha:
                    velha[1].fechar()
                for outra in [q for q in self.corridas if q != chave][: max(0, len(self.corridas) - ABERTAS + 1)]:
                    self.corridas.pop(outra)[1].fechar()
                limites = (k.limites.minutos, k.limites.tokens) if k else (10, 60_000)
                c = Corrida(t, amb, d, arquivos, falar, self.rascunhos / f"{fw}-{marca[:12]}", limites, {})
                self.corridas[chave] = (marca, c)
            c.perguntar(texto.strip())
        return c.ver()

    def ver(self, pid: str, cap: str, fw: str) -> dict[str, Any] | None:
        par = self.corridas.get((pid, cap, fw))
        return par[1].ver() if par else None

    def parar(self, pid: str, cap: str, fw: str) -> None:
        with self.trava:
            par = self.corridas.get((pid, cap, fw))
        if par:
            par[1].fechar()

    def remover(self, fw: str) -> None:
        for k in [q for q in self.corridas if q[2] == fw]:
            self.corridas.pop(k)[1].fechar()
        self.ambientes.remover(projeto.tradutor(fw))

    def fechar(self) -> None:
        for _, c in self.corridas.values():
            c.fechar()
        self.corridas.clear()
        shutil.rmtree(self.rascunhos, ignore_errors=True)
