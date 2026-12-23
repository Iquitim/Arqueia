"""A leitura acontece em um processo à parte, sem rede, sem escrita e com tempo contado.

Ler já não executa o projeto. Isto é a segunda barreira: se um arquivo feito de má-fé enganar o leitor, ele não tem o que alcançar.
"""

from __future__ import annotations

import json
import multiprocessing as mp
import sys
from dataclasses import asdict
from multiprocessing.connection import Connection
from typing import Any

from arqueia.erros import ErroArqueia
from arqueia.frameworks.importar import agent_spec
from arqueia.frameworks.importar.ler import ler
from arqueia.frameworks.importar.lido import AgenteLido, Caminho, EquipeLida, Lido, Pronto, Trecho

TEMPO = 60  # segundos
FECHADAS = ("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod", "os.link", "os.symlink", "os.putenv", "shutil.", "winreg.", "ctypes.", "urllib.", "import", "exec")
ENSAIO = "from agents import Agent\ndef f(a: list[int], b: 'str' = '') -> str:\n    'Faz.'\na = Agent(name='A', instructions=f'oi {1}', tools=[f])\n"


def _porteiro(evento: str, args: tuple[Any, ...]) -> None:
    if evento.startswith(FECHADAS) or evento == "open" and (not isinstance(args[1], str) or set(args[1]) & set("wax+")):
        raise PermissionError(f"A leitura tentou {evento}: {str(args[:1])[:80]}")


def entender(arquivos: dict[str, str], nome: str) -> Lido:
    return agent_spec.ler(arquivos, nome) or ler(arquivos, nome)


def _filho(cano: Connection) -> None:
    pedido = json.loads(cano.recv_bytes())
    entender({"a.py": ENSAIO}, "")  # carrega tudo o que a leitura usa, antes de fechar as portas
    entender({"a.yaml": "component_type: Agent\nid: 2026-01-01\nname: 1.5\n"}, "")
    json.dumps(asdict(Lido()))
    sys.addaudithook(_porteiro)
    try:
        r: dict[str, Any] = {"lido": asdict(entender(pedido["arquivos"], pedido["nome"]))}
    except ErroArqueia as e:
        r = {"erro": e.mensagem}
    except (RecursionError, MemoryError):
        r = {"erro": "Este projeto é fundo demais para ler. Escolha a pasta de um exemplo menor."}
    except Exception as e:
        r = {"erro": "Não consegui entender este projeto. Nada foi criado nem executado.", "detalhe": repr(e)}
    cano.send_bytes(json.dumps(r, ensure_ascii=False).encode())
    cano.close()


def _trechos(l: list[dict[str, Any]]) -> list[Trecho]:
    return [Trecho(**t) for t in l]


def _remontar(d: dict[str, Any]) -> Lido:
    ags = [AgenteLido(**{**a, "trechos": _trechos(a["trechos"]), "prontos": [Pronto(**p) for p in a["prontos"]]}) for a in d["agentes"]]
    eqs = [EquipeLida(**{**e, "caminhos": [Caminho(**c) for c in e["caminhos"]], "trechos": _trechos(e["trechos"])}) for e in d["equipes"]]
    return Lido(**{**d, "agentes": ags, "equipes": eqs, "trechos": _trechos(d["trechos"])})


def ler_isolado(arquivos: dict[str, str], nome: str, tempo: float = TEMPO) -> Lido:
    ctx = mp.get_context("spawn")
    daqui, dela = ctx.Pipe()
    p = ctx.Process(target=_filho, args=(dela,), daemon=True, name="importar")
    p.start()
    dela.close()
    try:
        daqui.send_bytes(json.dumps({"arquivos": arquivos, "nome": nome}, ensure_ascii=False).encode())
        if not daqui.poll(tempo):
            raise ErroArqueia("A leitura demorou demais. Escolha a pasta de um exemplo menor.")
        r = json.loads(daqui.recv_bytes())
    except (EOFError, OSError) as e:
        raise ErroArqueia("A leitura parou no meio. Nada foi criado.", repr(e)) from e
    finally:
        daqui.close()
        if p.is_alive():
            p.join(1)
        if p.is_alive():
            p.kill()
        p.join()
    if "erro" in r:
        raise ErroArqueia(r["erro"], r.get("detalhe"))
    return _remontar(r["lido"])
