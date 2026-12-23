"""Roda a prova de uma equipe contra um agente só, por trás, sem mexer na conversa nem no projeto."""

from __future__ import annotations

import threading
from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from arqueia.agente import membros
from arqueia.agente.voz import Conversa
from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import agora
from arqueia.dominio.grafo import Fio, Grafo
from arqueia.equipe import contrato
from arqueia.equipe.contrato import Contrato
from arqueia.equipe.linha import Linha
from arqueia.equipe.passos import Corrida, Parou
from arqueia.equipe.prova import Resposta, rodar, veredito
from arqueia.erros import ErroArqueia
from arqueia.servico import equipes

if TYPE_CHECKING:
    from arqueia.agente.conversa import Agente

TODAS = "todas"  # um agente só, com tudo o que os da equipe usam


class Muda(Conversa):
    """Ninguém está olhando durante a prova: o que pediria permissão é recusado."""

    def perguntar(self, **_: Any) -> tuple[bool, bool]:
        return False, False


def sozinho(g: Grafo, k: Contrato) -> tuple[Grafo, str] | None:
    """O chefe, ou o primeiro com LLM, ligado a tudo o que a equipe usa e sem colegas. Só um LLM serve: um SLM não aprendeu a usar o que é dos outros."""
    chefe = next((m for m in k.membros if m.nucleo == "llm"), None)
    if chefe is None:
        return None
    n = g.model_copy(deep=True)
    fora = {q.id for q in n.nos if q.tipo == "cap_equipe" or (q.pai and n.no(q.pai).tipo == "cap_equipe")}
    n.nos = [q for q in n.nos if q.id not in fora]
    n.fios = [f for f in n.fios if not {f.de, f.para} & fora and not n.no(f.de).tipo == n.no(f.para).tipo == "cap_agente"]
    condutor = next(q.id for q in n.filhos(chefe.no) if q.tipo == "condutor")
    for m in k.membros:
        if m.tipo != "agente" or m.no == chefe.no:
            continue
        nucleo = n.nucleo(m.no)
        for q in n.ligados(m.no):
            if nucleo is None or q.id != nucleo.id:
                n.fios.append(Fio(de=q.id, para=chefe.no))
        for q in n.filhos(m.no):
            if q.bloco.sai == "apoio" and q.tipo not in ("mcp", "a2a"):
                q.pai = chefe.no
                n.fios.append(Fio(de=q.id, para=condutor))
    # Os mesmos passos de raciocínio que a equipe inteira tem.
    n.no(condutor).params["limite"] = min(20, sum(m.passos for m in k.membros if m.nucleo == "llm"))
    n.fios = [Fio(**dict(t)) for t in dict.fromkeys(tuple(f.model_dump(exclude_none=True).items()) for f in n.fios)]
    return n, chefe.no


class Provas:
    def __init__(self, ag: Agente) -> None:
        self.ag = ag
        self.vivas: dict[tuple[str, str], dict[str, Any]] = {}

    def _arquivo(self, pid: str, cap: str) -> Any:
        return self.ag.fluxo.m.dep.pasta(pid) / "equipe" / f"{cap}-prova.json"

    def ver(self, pid: str, g: Grafo, cap: str) -> dict[str, Any]:
        v, f, k = self.vivas.get((pid, cap)), self._arquivo(pid, cap), contrato.ler(g, cap)
        contra = [{"id": m.no, "nome": m.nome} for m in k.membros if m.tipo == "agente"] if k else []
        if k and sozinho(g, k):
            contra.insert(0, {"id": TODAS, "nome": "Um agente só, com tudo o que a equipe usa"})
        return {"contra": contra, "anda": {q: v[q] for q in ("feitos", "total")} if v and not v["fim"] else None, "erro": v["erro"] if v else "", "ultima": aq.ler_json(f) if f.is_file() else None}

    def parar(self, pid: str, cap: str) -> None:
        if v := self.vivas.get((pid, cap)):
            v["parar"] = True

    def comecar(self, pid: str, g: Grafo, cap: str, casos: list[tuple[str, str]], contra: str) -> None:
        k = contrato.ler(g, cap)
        if k is None:
            raise ErroArqueia("Este agente não faz parte de uma equipe.")
        if porque := equipes.impede(g, k, self.ag.fluxo.m.dep.ler(pid)["usos"]):
            raise ErroArqueia(porque)
        if (v := self.vivas.get((pid, cap))) and not v["fim"]:
            raise ErroArqueia("A prova já está em andamento.")
        so = sozinho(g, k) if contra in ("", TODAS) else (g, contra) if contra in {m.no for m in k.membros} else None
        if so is None:
            raise ErroArqueia("Escolha com qual agente comparar. Sem um LLM na equipe, não dá para juntar tudo em um só.")
        v = self.vivas[pid, cap] = {"feitos": 0, "total": 2 * len(casos), "fim": False, "parar": False, "erro": ""}
        nome = "Um agente só, com tudo o que a equipe usa" if contra in ("", TODAS) else so[0].no(so[1]).rotulo
        threading.Thread(target=self._rodar, args=(pid, g, cap, k, so, nome, casos, v), daemon=True).start()

    def _rodar(self, pid: str, g: Grafo, cap: str, k: Contrato, so: tuple[Grafo, str], nome: str, casos: list[tuple[str, str]], v: dict[str, Any]) -> None:
        def equipe(pedido: str) -> Resposta:
            c = Muda(pid, cap, [{"i": 0, "quem": "eu", "texto": pedido}])
            f = Corrida(k, lambda q: membros.rodar(self.ag, c, g, k, q), Linha(), lambda: v["parar"]).correr(pedido)
            return Resposta(f.texto, sum(f.tokens), f.passos)

        def um(pedido: str) -> Resposta:
            m = contrato.ficha(so[0], so[1])
            ks = Contrato.model_validate({"id": "so", "nome": nome, "forma": "supervisor", "membros": [m], "relacoes": [{"de": "inicio", "para": m.id, "tipo": "depois"}, {"de": m.id, "para": "fim", "tipo": "depois"}], "limites": k.limites, "falha": k.falha})
            c = Muda(pid, so[1], [{"i": 0, "quem": "eu", "texto": pedido}])
            f = Corrida(ks, lambda q: membros.rodar(self.ag, c, so[0], ks, q), Linha(), lambda: v["parar"]).correr(pedido)
            return Resposta(f.texto, sum(f.tokens), f.passos)

        try:
            r = rodar(casos, {"equipe": equipe, "so": um}, lambda n: v.update(feitos=n))
            aq.gravar_json(self._arquivo(pid, cap), {"quando": agora(), "contra": nome, "equipe": asdict(r["equipe"]), "so": asdict(r["so"]), "veredito": veredito(r["equipe"], r["so"])})
        except Parou:
            v["erro"] = "A prova foi interrompida, e nada foi guardado."
        except ErroArqueia as e:
            v["erro"] = e.mensagem
        except Exception as e:
            v["erro"] = f"A prova parou por um erro: {e!r}"[:300]
        finally:
            v["fim"] = True
