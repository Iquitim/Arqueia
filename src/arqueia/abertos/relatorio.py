"""O texto que a pessoa pode ler, copiar e mandar para quem faz a Arqueia. Nada é enviado, e nada dos projetos entra aqui."""

from __future__ import annotations

import platform
from typing import TYPE_CHECKING

from arqueia import __version__
from arqueia.abertos.baixar import gb
from arqueia.abertos.modelos import PROPRIO

if TYPE_CHECKING:
    from arqueia.abertos.modelos import Abertos


def escrever(ab: Abertos) -> str:
    """Um arquivo GGUF próprio aparece sem nome: o nome pode dizer algo sobre a pessoa."""
    m, d = ab.maquina(), ab.pref.d
    linhas = [
        f"Arqueia {__version__}", f"Sistema: {platform.system()} {platform.release()} ({platform.version()})", f"Processador: {m.processador}, {m.nucleos} núcleos lógicos", f"Memória: {gb(m.memoria)}, com {gb(m.livre)} livres",
        *([f"Placa: {p.nome}, {gb(p.memoria)}, {'dedicada' if p.dedicada else 'integrada'}" for p in m.placas] or ["Placa: nenhuma que o motor reconheça"]), "",
        "Modelos medidos neste computador:",
    ]
    for ref, ritmo in d["medidos"].items():
        nome = "arquivo GGUF próprio" if ref.startswith(PROPRIO) else ref.partition(":")[2]
        onde = d["onde"].get(ref)
        linhas.append(f"- {nome}: {ritmo:.0f} tokens por segundo" + (f", mais rápido em {onde}" if onde else ""))
    if not d["medidos"]:
        linhas.append("- nenhum")
    if ab.motor.sem_placa:
        linhas.append(f"Modelos que a placa recusou nesta sessão: {len(ab.motor.sem_placa)}")
    return "\n".join(linhas) + "\n\nO que aconteceu:\n"


__all__ = ["escrever"]
