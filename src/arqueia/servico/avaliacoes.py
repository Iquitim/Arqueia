"""As avaliações das respostas do agente: guardar, rever, reservar para a prova e levar para o treino.

Ficam em ``dados/avaliacoes.json``, separadas dos exemplos de treino. Nada passa de um para o outro sem a pessoa pedir.
"""

from __future__ import annotations

import csv
import hashlib
import io
import uuid
from typing import Any

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito, agora
from arqueia.dominio.entradas import MAX_CELULA
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import decidir as dc

ARQUIVO = "avaliacoes.json"
MAXIMO = 5000
MINIMO_PROVA = 10  # com menos pedidos reservados, ainda é cedo para concluir
MOTIVOS = ("", "bloco", "valor", "resposta")
LIMITES = {"pedido": 4000, "resposta": 8000, "certo_bloco": 200, "certo_valor": 500, "certa_resposta": 4000}
MUDAM = ("gostou", "motivo", "certo_bloco", "certo_valor", "certa_resposta")


def da_prova(pedido: str) -> bool:
    """Um em cada cinco, escolhido pelo próprio texto: o mesmo pedido cai sempre do mesmo lado, em qualquer computador."""
    return hashlib.sha256(dc.limpar(pedido).encode()).digest()[0] % 5 == 0


def certo(a: dict[str, Any]) -> str:
    """A opção que ele deveria escolher, quando a avaliação diz isso. Vazio: não há o que ensinar ao SLM."""
    if a["gostou"]:
        return a.get("decidiu", "")
    return a.get("certo_bloco", "") or (a.get("decidiu", "") if a.get("motivo") in ("valor", "resposta") else "")


class Avaliacoes:
    def __init__(self, dep: Deposito) -> None:
        self.dep = dep

    def _tudo(self, pid: str) -> dict[str, list[dict[str, Any]]]:
        f = self.dep.pasta(pid) / "dados" / ARQUIVO
        d = aq.ler_json(f) if f.is_file() else {}
        return d if isinstance(d, dict) else {}

    def _gravar(self, pid: str, tudo: dict[str, list[dict[str, Any]]]) -> None:
        aq.gravar_json(self.dep.pasta(pid) / "dados" / ARQUIVO, tudo)

    def lista(self, pid: str, cap: str, t: Tabela | None = None) -> list[dict[str, Any]]:
        """``t``: os exemplos que estão no canvas agora. Se um Ctrl+Z tirou de lá uma avaliação, ela volta a não estar usada."""
        out, la = [], _nos_exemplos(t)
        for a in self._tudo(pid).get(cap, []):
            if isinstance(a, dict) and isinstance(a.get("pedido"), str) and isinstance(a.get("id"), str) and isinstance(a.get("gostou"), bool):
                out.append({**a, "prova": da_prova(a["pedido"]), "certo": certo(a), "usado": bool(a.get("usado")) and _esta(a, la)})
        return out

    def quantas(self, pid: str) -> int:
        return sum(len(v) for v in self._tudo(pid).values() if isinstance(v, list))

    def por(self, pid: str, cap: str, item: dict[str, Any]) -> dict[str, Any]:
        """Uma avaliação por resposta: avaliar de novo troca a anterior."""
        with self.dep.trava:
            tudo = self._tudo(pid)
            l = tudo.setdefault(cap, [])
            velha = next((a for a in l if item.get("fala") and a.get("fala") == item["fala"]), None)
            if velha is None and len(l) >= MAXIMO:
                raise ErroArqueia(f"São no máximo {MAXIMO} avaliações por agente. Exclua algumas antes.")
            a = velha if velha is not None else {"id": uuid.uuid4().hex[:12], "quando": agora()}
            a.update(_limpa({**{k: "" for k in ("motivo", "certo_bloco", "certo_valor", "certa_resposta", "decidiu")}, **item}), usado=False)
            if velha is None:
                l.append(a)
            self._gravar(pid, tudo)
            return a

    def mudar(self, pid: str, cap: str, i: str, x: dict[str, Any]) -> dict[str, Any]:
        with self.dep.trava:
            tudo = self._tudo(pid)
            a = next((a for a in tudo.get(cap, []) if a.get("id") == i), None)
            if a is None:
                raise ErroArqueia("Esta avaliação não existe mais.")
            antes = certo(a)
            a.update(_limpa({k: v for k, v in x.items() if k in MUDAM and v is not None}))
            if certo(a) != antes:
                a["usado"] = False  # o que está nos exemplos já não é o que a pessoa diz
            self._gravar(pid, tudo)
            return a

    def tirar(self, pid: str, cap: str, ids: list[str]) -> list[dict[str, Any]]:
        """Devolve as que saíram, para a tela poder desfazer."""
        with self.dep.trava:
            tudo = self._tudo(pid)
            fora = [a for a in tudo.get(cap, []) if a.get("id") in ids]
            tudo[cap] = [a for a in tudo.get(cap, []) if a.get("id") not in ids]
            self._gravar(pid, tudo)
            return fora

    def devolver(self, pid: str, cap: str, itens: list[dict[str, Any]]) -> None:
        with self.dep.trava:
            tudo = self._tudo(pid)
            l = tudo.setdefault(cap, [])
            tem = {a.get("id") for a in l}
            for a in itens[:MAXIMO]:
                if isinstance(a.get("pedido"), str) and isinstance(a.get("gostou"), bool) and a.get("id") not in tem:
                    l.append({**_limpa(a), "id": str(a.get("id") or uuid.uuid4().hex[:12])[:12], "quando": str(a.get("quando", agora()))[:40], "usado": bool(a.get("usado"))})
            l.sort(key=lambda a: str(a.get("quando")))
            del l[:-MAXIMO]
            self._gravar(pid, tudo)

    def levar(self, pid: str, cap: str, ids: list[str] | None, t: Tabela) -> tuple[Tabela | None, dict[str, int]]:
        """(tabela de exemplos com as avaliações, contagem). Os reservados entram marcados, para o treino os deixar de fora."""
        with self.dep.trava:
            tudo, la = self._tudo(pid), _nos_exemplos(t)
            quais = [a for a in tudo.get(cap, []) if (ids is None or a.get("id") in ids) and not (a.get("usado") and _esta(a, la))]
            leva = [a for a in quais if certo(a)]
            if not leva:
                return None, {"estudo": 0, "prova": 0, "sem_bloco": len(quais)}
            t = acrescentar(t, [(a["pedido"], certo(a), dc.PROVA if da_prova(a["pedido"]) else dc.ACERTO if a["gostou"] else dc.CORRECAO) for a in leva])
            for a in leva:
                a["usado"] = True
            self._gravar(pid, tudo)
        n = sum(da_prova(a["pedido"]) for a in leva)
        return t, {"estudo": len(leva) - n, "prova": n, "sem_bloco": len(quais) - len(leva)}

    def exemplos(self, pid: str, cap: str, maximo: int = 8) -> list[tuple[str, str]]:
        """Pares de pedido e resposta certa para o prompt de um LLM: o que a pessoa escreveu e, depois, o que ela aprovou. Os mais novos primeiro."""
        escritas, boas, vistos = [], [], set()
        for a in reversed(self.lista(pid, cap)):
            r = a.get("certa_resposta") or (a.get("resposta") if a["gostou"] and a.get("nucleo") == "llm" else "")
            if r and (k := dc.limpar(a["pedido"])) not in vistos:
                vistos.add(k)
                (escritas if a.get("certa_resposta") else boas).append((a["pedido"][:500], str(r)[:800]))
        return (escritas + boas)[:maximo]

    def csv(self, pid: str, cap: str) -> str:
        s = io.StringIO()
        w = csv.writer(s, delimiter=";", lineterminator="\n")
        w.writerow(["quando", "pedido", "usou", "resposta", "avaliação", "motivo", "bloco certo", "valor certo", "resposta certa", "reservado para a prova", "já usado"])
        for a in self.lista(pid, cap):
            w.writerow([_celula(v) for v in (a.get("quando", ""), a["pedido"], a.get("decidiu", ""), a.get("resposta", ""), "gostei" if a["gostou"] else "não gostei", a.get("motivo", ""), a.get("certo_bloco", ""), a.get("certo_valor", ""), a.get("certa_resposta", ""), "sim" if a["prova"] else "não", "sim" if a.get("usado") else "não")])
        return s.getvalue()


def _nos_exemplos(t: Tabela | None) -> set[tuple[str, str]] | None:
    return None if t is None else {(dc.limpar(p), u) for p, u, o in dc.linhas(t) if o in (dc.CORRECAO, dc.ACERTO, dc.PROVA)}


def _esta(a: dict[str, Any], la: set[tuple[str, str]] | None) -> bool:
    return la is None or (dc.limpar(a["pedido"].strip()[:MAX_CELULA]), certo(a)) in la


def _celula(v: Any) -> str:
    """Uma planilha executa o que começa com estes sinais. O apóstrofo faz com que seja só texto."""
    s = str(v)
    return f"'{s}" if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def _limpa(x: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {k: str(x.get(k) or "")[:n].strip() for k, n in LIMITES.items() if k in x}
    if "motivo" in x:
        out["motivo"] = x["motivo"] if x["motivo"] in MOTIVOS else ""
    if "gostou" in x:
        out["gostou"] = bool(x["gostou"])
        if out["gostou"]:
            out |= {"motivo": "", "certo_bloco": "", "certo_valor": "", "certa_resposta": ""}
    for k in ("decidiu", "nucleo", "fala"):
        if k in x:
            out[k] = str(x[k] or "")[:200]
    return out


def acrescentar(t: Tabela, novas: list[dc.Linha]) -> Tabela:
    """Uma avaliação toma o lugar da anterior sobre o mesmo pedido. Os exemplos criados por molde ficam como estão."""
    limpos = {dc.limpar(p) for p, _, _ in novas}
    fica = [l for l in dc.linhas(t) if not (l[2] in (dc.CORRECAO, dc.ACERTO, dc.PROVA) and dc.limpar(l[0]) in limpos)]
    return Tabela.de_dicts([dict(zip(dc.COLUNAS, l, strict=True)) for l in [*fica, *((p.strip()[:MAX_CELULA], u, o) for p, u, o in novas)]], MAX_CELULA)


__all__ = ["ARQUIVO", "MINIMO_PROVA", "Avaliacoes", "acrescentar", "certo", "da_prova"]
