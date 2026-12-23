"""Executa o fluxo: cada bloco recebe o que os anteriores entregaram e passa o seu resultado adiante."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

from arqueia.dominio.grafo import Grafo, No, ordenar
from arqueia.erros import ErroArqueia
from arqueia.familias.serie.modelo import extrair
from arqueia.servico import decidir, tabelas, usar_modelos
from arqueia.servico.modelos import RAPIDAS, Modelos
from arqueia.servico.saida import Saida, plural
from arqueia.servico.usar_modelos import continuar

FAZER: dict[str, Callable[[No, list[Any]], Saida]] = {
    f.__name__: f
    for f in (
        usar_modelos.aplicar, usar_modelos.escrever, usar_modelos.comparar,
        tabelas.filtrar, tabelas.calcular, tabelas.resumir,
        decidir.regras, decidir.escolher, decidir.pares, decidir.distribuir, decidir.dimensionar, decidir.rota,
    )
}


# ---------------------------------------------------------------- execução
class Fluxo:
    def __init__(self, modelos: Modelos, nome_llm: Callable[[str], str] = str) -> None:
        self.m, self.nome_llm = modelos, nome_llm
        self.saidas: dict[str, dict[str, Saida]] = {}

    def _um(self, pid: str, g: Grafo, no: No, v: dict[str, Any]) -> Saida:
        fam = no.bloco.familia
        if no.tipo == "tabela":
            t = v[no.id] = self.m.tabela(pid, no)
            return Saida(f"{plural(t.n, 'linha', 'linhas')}, {plural(len(t.nomes), 'coluna', 'colunas')}", {"tipo": "dados"}, t)
        if no.tipo == "serie":
            y, _, _ = extrair(self.m.tabela(pid, no), no.params)
            return Saida(plural(len(y), "período", "períodos"), {"tipo": "dados"})
        if no.tipo == "llm":
            return Saida(self.nome_llm(no.params["modelo"]) or "escolha o modelo", {"tipo": "dados"})
        if no.tipo in ("textos", "midia", "decisoes"):
            if not no.params["arquivo"]:
                raise ErroArqueia(f"{no.rotulo} ainda está sem dados. Clique no bloco e escolha um arquivo.")
            return Saida("pronto", {"tipo": "dados"})
        if fam in ("agente", "equipe"):
            return Saida("pronto para conversar", {"tipo": "agente"})
        if fam:
            if fam in RAPIDAS and no.id not in self.m.dep.ler(pid)["usos"]:
                self.m.salvar(pid, g, no.id)
            m = v[no.id] = self.m.no_fluxo(pid, no.id).com_prompt(no.params.get("prompt"))
            return Saida(m.ficha["leitura"]["placar"], {"tipo": "modelo", "versao": m.ficha["n"], "familia": fam})
        entradas = []
        for q in g.ligados(no.id):
            if q.id not in v:
                raise ErroArqueia(f"Espera por {q.rotulo}, que não entregou resultado.")
            entradas.append(v[q.id])
        s = FAZER[no.tipo](no, entradas)
        v[no.id] = s.tabela
        return s

    def executar(self, pid: str, g: Grafo, ate: str | None = None) -> Iterator[dict[str, Any]]:
        """Percorre os blocos de fora, na ordem. Um que falha não derruba os que não dependem dele."""
        fora = {n.id for n in g.nos if n.pai is None}
        entra = {n.id: [f.de for f in g.fios if f.para == n.id and f.de in fora] for n in g.nos if n.pai is None}
        if ate:
            pilha, quer = [ate], set()
            while pilha:
                if (a := pilha.pop()) not in quer:
                    quer.add(a)
                    pilha += entra[a]
            entra = {i: d for i, d in entra.items() if i in quer}
        v: dict[str, Any] = {}
        saidas = self.saidas.setdefault(pid, {})
        for i in ordenar(entra):
            yield {"no": i, "comecou": True}
            t0 = time.perf_counter()
            try:
                s = saidas[i] = self._um(pid, g, g.no(i), v)
                yield {"no": i, **s.ver(), "ms": round(1000 * (time.perf_counter() - t0), 1)}
            except ErroArqueia as x:
                saidas.pop(i, None)
                yield {"no": i, "falta": x.mensagem}

    def saida(self, pid: str, g: Grafo, nid: str, refazer: bool = False) -> Saida:
        """O último resultado do bloco. Se não houver, executa só o que ele precisa."""
        if refazer or nid not in self.saidas.get(pid, {}):
            *_, fim = self.executar(pid, g, nid)
            if "falta" in fim:
                raise ErroArqueia(fim["falta"])
        return self.saidas[pid][nid]


__all__ = ["FAZER", "Fluxo", "Saida", "continuar"]
