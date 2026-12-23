"""Uma ferramenta trazida de fora, que a pessoa leu e ligou, roda no ambiente do framework, e nunca dentro da Arqueia (RF-1135)."""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import tempfile
from importlib.resources import files
from pathlib import Path
from typing import Any

from arqueia.abertos.motor import junto
from arqueia.erros import ErroArqueia
from arqueia.frameworks.ambiente import Ambientes
from arqueia.frameworks.tradutores import TODOS

TEMPO = 60  # segundos
# Só o que o Windows e o Python precisam para funcionar. As chaves e os endereços da pessoa não vão.
PASSAM = ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "LANG", "TZ")


def ambiente_de(ambientes: Ambientes, de: str) -> Any:
    """O ambiente do framework de onde a ferramenta veio, se já estiver pronto. Senão, qualquer um que esteja."""
    ordem = [TODOS[de]] if de in TODOS else []
    return next((a for t in [*ordem, *TODOS.values()] if (a := ambientes.de(t)).pronto), None)


def _casa(pasta: str) -> dict[str, str]:
    """Uma pasta pessoal vazia. Há bibliotecas que não abrem sem uma, e a de verdade não é da conta delas."""
    app = {"APPDATA": Path(pasta, "AppData", "Roaming"), "LOCALAPPDATA": Path(pasta, "AppData", "Local")}
    for p in app.values():
        p.mkdir(parents=True)
    return {**dict.fromkeys(("TEMP", "TMP", "HOME", "USERPROFILE"), pasta), **{k: str(p) for k, p in app.items()}}


def executar(ambientes: Ambientes, codigo: str, funcao: str, de: str, args: dict[str, Any], tempo: float = TEMPO) -> str:
    amb = ambiente_de(ambientes, de)
    if amb is None:
        raise ErroArqueia(f"Esta ferramenta é código em Python e roda em um ambiente separado. Prepare o do {TODOS[de].nome if de in TODOS else 'framework'} em Código, no botão Rodar aqui.")
    pasta = tempfile.mkdtemp(prefix="arqueia-")
    env = {k: v for k, v in os.environ.items() if k.upper() in PASSAM} | {"PATH": str(amb.python.parent), **_casa(pasta)}
    p = None
    try:
        Path(pasta, "trazida.py").write_text(codigo, encoding="utf-8")
        p = subprocess.Popen([str(amb.python), "-I", "-X", "utf8", "-c", (files("arqueia.frameworks.textos") / "executar.py").read_text(encoding="utf-8")], cwd=pasta, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # noqa: S603 (código que a pessoa leu e autorizou)
        trabalho = junto(p)  # se a Arqueia fechar, ele fecha
        saiu, _ = p.communicate(json.dumps({"funcao": funcao, "args": args}).encode(), tempo)
        del trabalho
        r = json.loads(saiu.decode("utf-8", "replace").rpartition("\n@@")[2])  # o JSON não tem quebras de linha de verdade
    except subprocess.TimeoutExpired as e:
        raise ErroArqueia(f"A ferramenta passou de {int(tempo)} segundos e foi parada.") from e
    except ValueError as e:
        raise ErroArqueia("A ferramenta fechou antes de responder.") from e
    finally:
        if p is not None and p.poll() is None:
            p.kill()
            with contextlib.suppress(subprocess.TimeoutExpired):
                p.wait(10)
        shutil.rmtree(pasta, ignore_errors=True)
    if "erro" in r:
        raise ErroArqueia(f"A ferramenta falhou. {r['erro']}")
    return str(r["voltou"])[:20_000]
