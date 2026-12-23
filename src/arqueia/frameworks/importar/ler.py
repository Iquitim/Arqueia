"""De arquivos de texto a um projeto entendido. Nenhuma linha do que foi lido é executada (RF-1132)."""

from __future__ import annotations

from typing import Any

from arqueia.erros import ErroArqueia
from arqueia.frameworks.contrato import Tradutor
from arqueia.frameworks.importar import segredos
from arqueia.frameworks.importar.agentes import Leitor
from arqueia.frameworks.importar.equipes import Equipes
from arqueia.frameworks.importar.lido import Lido
from arqueia.frameworks.importar.valores import Mesa
from arqueia.frameworks.tradutores import TODOS

MAX_AGENTES = 40


def limpar(arquivos: dict[str, str]) -> tuple[dict[str, str], list[dict[str, Any]]]:
    out, achados = {}, []
    for n, t in arquivos.items():
        out[n], q = segredos.tirar(n, t)
        achados += q
    return out, achados


def _de_qual(mesa: Mesa, lidos: list[tuple[Tradutor, Lido]]) -> tuple[Tradutor, Lido]:
    """Um projeto pode importar mais de um. Vale o que tem mais agentes, e depois mais ligações entre eles."""
    return max(lidos, key=lambda q: (len(q[1].agentes), len(q[1].equipes)))


def ler(arquivos: dict[str, str], nome: str = "") -> Lido:
    """``arquivos``: já em texto, com o caminho de cada um."""
    limpos, achados = limpar(arquivos)
    mesa = Mesa(limpos)
    usa = {q.split(".")[0] for m in mesa.mods.values() for q, _ in m.importa.values()}
    lidos = []
    for t in TODOS.values():
        if usa & set(t.leitura.importa):
            l = Lido(t.nome, t.id, nome)
            leitor = Leitor(mesa, t.leitura, l)
            leitor.achar()
            Equipes(leitor).achar()
            if l.agentes:
                lidos.append((t, l))
    if not lidos:
        conhece = ", ".join(t.nome for t in TODOS.values())
        raise ErroArqueia(f"Não achei agentes neste projeto. A Arqueia lê projetos em Python feitos com: {conhece}. Também lê o Agent Spec, em JSON ou YAML.")
    _, l = _de_qual(mesa, lidos)
    l.segredos, l.arquivos = achados, len(mesa.mods)
    l.avisos += [f"Não consegui ler {a}: {m}." for a, m in mesa.falhas[:10]]
    if len(lidos) > 1:
        outros = [t.nome for t, q in lidos if q is not l]
        l.avisos.append(f"O projeto também usa {', '.join(outros)}. Trouxe os agentes feitos com {l.framework}.")
    if len(l.agentes) > MAX_AGENTES:
        raise ErroArqueia(f"Achei {len(l.agentes)} agentes, e isto parece uma coleção de exemplos. Escolha a pasta de um só.")
    return l
