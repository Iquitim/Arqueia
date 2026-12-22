"""O que este computador tem e o que cabe nele. Tudo é lido aqui, e nada sai daqui."""

from __future__ import annotations

import ctypes
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from arqueia.abertos.baixar import gb

GB = 2**30
PARA_O_WINDOWS = 4 * GB  # o que o sistema e os outros programas costumam ocupar
NA_PLACA = 1 * GB  # a tela também usa a memória da placa
MOTOR = GB // 2  # o que o motor ocupa além do modelo
BANDA = 38e9  # bytes por segundo que uma memória comum entrega ao processador; só serve para a estimativa
LENTO = 8.0  # abaixo disso, em tokens por segundo, a espera incomoda


@dataclass(frozen=True)
class Placa:
    id: str
    nome: str
    memoria: int
    livre: int
    dedicada: bool


@dataclass(frozen=True)
class Maquina:
    processador: str
    nucleos: int
    memoria: int
    livre: int
    placas: list[Placa] = field(default_factory=list)
    disco: int = 0

    @property
    def placa(self) -> Placa | None:
        """A que o motor usa: a dedicada com mais memória."""
        return max((p for p in self.placas if p.dedicada), key=lambda p: p.memoria, default=None)

    def ver(self) -> dict[str, Any]:
        return {**asdict(self), "usa": self.placa.id if self.placa else None, "textos": {"memoria": gb(self.memoria), "livre": gb(self.livre), "disco": gb(self.disco), "placa": f"{self.placa.nome}, {gb(self.placa.memoria)}" if self.placa else None}}


def dedicada(nome: str) -> bool:
    return bool(re.search(r"nvidia|geforce|quadro|\brtx\b|\bgtx\b|radeon (rx|pro|vii)|\barc\b.*\b[ab]\d{3}", nome, re.I))


def ler_placas(texto: str) -> list[Placa]:
    """Linhas como ``Vulkan0: NVIDIA GeForce RTX 5070 (11943 MiB, 11175 MiB free)``."""
    return [Placa(i, n.strip(), int(t) * 2**20, int(l) * 2**20, dedicada(n)) for i, n, t, l in re.findall(r"^\s*(\w+\d+): (.+) \((\d+) MiB, (\d+) MiB free\)", texto, re.M)]


class _Memoria(ctypes.Structure):
    _fields_ = [("tamanho", ctypes.c_ulong), ("carga", ctypes.c_ulong), *[(n, ctypes.c_ulonglong) for n in ("total", "livre", "pagina", "pagina_livre", "virtual", "virtual_livre", "estendida")]]


def _memoria() -> tuple[int, int]:
    if sys.platform != "win32":
        n = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        return n, n // 2
    m = _Memoria(ctypes.sizeof(_Memoria))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.total, m.livre


def _processador() -> str:
    if sys.platform != "win32":
        return "Processador"
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return re.sub(r"\s+", " ", str(winreg.QueryValueEx(k, "ProcessorNameString")[0])).strip()
    except OSError:
        return "Processador"


def placas(servidor: Path | None, ambiente: Callable[[], dict[str, str]] = lambda: dict(os.environ)) -> list[Placa]:
    if not servidor or not servidor.is_file():
        return []
    try:
        r = subprocess.run([str(servidor), "--list-devices"], capture_output=True, timeout=20, env=ambiente(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)  # noqa: S603 (é o motor que vem com a Arqueia)
        return ler_placas((r.stdout + r.stderr).decode("utf-8", "replace"))
    except (OSError, subprocess.TimeoutExpired):
        return []


def ler(pasta: Path, ps: list[Placa]) -> Maquina:
    total, livre = _memoria()
    while not pasta.exists():
        pasta = pasta.parent
    return Maquina(_processador(), os.cpu_count() or 1, total, livre, ps, shutil.disk_usage(pasta).free)


# ---------------------------------------------------------------- o selo
NOMES = {"bem": "Roda bem", "devagar": "Roda devagar", "nao": "Não recomendado"}


def selo(m: Maquina, arquivo: int, conversa: int, ativo: float = 1.0, medido: float | None = None) -> dict[str, Any]:
    """``conversa``: memória do contexto. ``ativo``: parte do modelo que trabalha em cada token (menor em mistura de especialistas)."""
    pede, p = arquivo + conversa + MOTOR, m.placa
    na_placa = max(0, p.memoria - NA_PLACA) if p else 0
    na_memoria = max(0, m.memoria - PARA_O_WINDOWS)
    if p and pede <= na_placa:
        nivel, onde, motivo = "bem", "placa", f"Precisa de {gb(pede)}, e a placa {p.nome} tem {gb(p.memoria)}."
    elif pede <= na_memoria + na_placa:
        fora = 1 - min(1.0, na_placa / pede)
        ritmo = BANDA / max(1.0, arquivo * ativo * fora)
        nivel, onde = ("bem" if ritmo >= LENTO else "devagar"), ("dividido" if na_placa > GB else "processador")
        motivo = f"Precisa de {gb(pede)}. " + (f"Uma parte fica na placa, de {gb(p.memoria)}, e o resto na memória do computador." if onde == "dividido" and p else f"Roda no processador, com a memória do computador, de {gb(m.memoria)}.")
    else:
        nivel, onde = "nao", "falta"
        motivo = f"Precisa de {gb(pede)}, e aqui dá para usar cerca de {gb(na_memoria + na_placa)}, já com a folga do Windows."
    if medido:
        nivel = "bem" if medido >= LENTO else "devagar"
        motivo = f"Medido aqui: {medido:.0f} tokens por segundo. " + motivo
    agora = ""
    if nivel != "nao" and onde != "placa" and pede > m.livre + (p.livre if p else 0):
        agora = f"Agora há só {gb(m.livre)} de memória livre. Feche outros programas antes de usar."
    return {"nivel": nivel, "nome": NOMES[nivel], "motivo": motivo, "onde": onde, "pede": pede, "estimativa": not medido, "agora": agora}


def selo_treino(m: Maquina, pico: int, pico_curto: int, parametros: int) -> dict[str, Any]:
    """``pico`` e ``pico_curto``: memória medida no treino, com LoRA e com QLoRA."""
    p = m.placa if m.placa and re.search(r"nvidia|geforce|rtx|gtx|quadro", m.placa.nome, re.I) else None
    if p and pico <= p.memoria - NA_PLACA:
        return {"nivel": "bem", "nome": NOMES["bem"], "tecnica": "lora", "onde": "placa", "motivo": f"O treino precisa de cerca de {gb(pico)}, e a placa tem {gb(p.memoria)}."}
    if p and pico_curto <= p.memoria - NA_PLACA:
        return {"nivel": "bem", "nome": NOMES["bem"], "tecnica": "qlora", "onde": "placa", "motivo": f"Com QLoRA, o treino precisa de cerca de {gb(pico_curto)}, e a placa tem {gb(p.memoria)}."}
    pede = parametros * 4 + 2 * GB  # no processador os pesos ocupam 4 bytes cada
    if pede <= m.memoria - PARA_O_WINDOWS:
        return {"nivel": "devagar", "nome": NOMES["devagar"], "tecnica": "lora", "onde": "processador", "motivo": f"O treino vai no processador, com cerca de {gb(pede)} de memória. Pode levar bem mais tempo. A placa só acelera o treino se for NVIDIA."}
    return {"nivel": "nao", "nome": NOMES["nao"], "tecnica": "lora", "onde": "falta", "motivo": f"O treino precisa de cerca de {gb(pede)} de memória, e este computador tem {gb(m.memoria)}."}
