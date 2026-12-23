"""O desenho que viaja dentro do projeto gerado. Se o código não mudou, ele volta como era; se mudou, vale o que o código diz."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.erros import ErroArqueia
from arqueia.frameworks.contrato import Desenho

ARQUIVO, FORMATO = "desenho.arqueia.json", 1
CODIGO = ("equipe.py", "ferramentas.py")  # o que a pessoa mudaria


def _texto(x: str | bytes) -> str:
    return (x.decode("utf-8", "replace") if isinstance(x, bytes) else x).replace("\r\n", "\n").rstrip()


def marca(arquivos: dict[str, Any]) -> str:
    return hashlib.sha256("\0".join(_texto(arquivos.get(a, "")) for a in CODIGO).encode()).hexdigest()


def _limpo(n: No, d: Desenho) -> No | None:
    """O que pode sair daqui: nada de endereços, de provas nem de exemplos, que podem ter dados da pessoa."""
    p = dict(n.params)
    if n.tipo in ("mcp", "a2a"):
        p = {**n.bloco.params, "nome": p.get("nome", "")}
    elif n.tipo == "cap_equipe":
        p["prova"] = []
    elif n.tipo == "cap_agente":
        p["exemplos"] = False
    elif n.tipo == "llm":
        p = {**n.bloco.params, "modelo": p["modelo"]}
    elif n.tipo == "membro_fora":
        p["endereco"] = ""
    return n.model_copy(update={"params": p, "afastou": None})


def guardar(d: Desenho, g: Grafo, arquivos: dict[str, str | bytes], fw: str) -> str:
    """``arquivos``: o projeto gerado, para tirar a impressão digital do código."""
    agentes = {a.no for a in d.agentes}
    de_equipe = {d.no} if g.no(d.no).tipo == "cap_equipe" else set()
    modelos = {no: pasta for pasta, (no, _, _) in d.modelos.items()}
    leva = agentes | de_equipe | set(modelos)
    leva |= {n.id for n in g.nos if n.pai in leva} | {q.id for a in agentes if (q := g.nucleo(a)) and q.tipo == "llm"}
    nos = [q for n in g.nos if n.id in leva and (q := _limpo(n, d))]
    for no in d.origem:  # uma tabela, ou o resultado de blocos que ficaram, vai como a cópia que está em dados/
        o = g.no(no)
        nos.append(No(id=no, tipo="tabela", x=o.x, y=o.y, nome=o.rotulo, params={"arquivo": None, "fonte": None}))
        leva.add(no)
    fios = [f for f in g.fios if f.de in leva and f.para in leva and not (f.de in d.origem and f.para in d.origem)]
    corpo = {"formato": FORMATO, "codigo": marca(arquivos), "framework": fw, "nome": d.nome, "raiz": d.no, "nos": [n.model_dump(exclude_none=True) for n in nos], "fios": [f.model_dump(exclude_none=True) for f in fios], "dados": d.origem, "modelos": modelos}
    return json.dumps(corpo, ensure_ascii=False, indent=1) + "\n"


def ler(arquivos: dict[str, str]) -> tuple[dict[str, Any], bool] | None:
    """(o desenho guardado, se o código ainda é o mesmo). ``None``: este projeto não foi gerado aqui."""
    try:
        c = json.loads(arquivos[ARQUIVO])
        if c["formato"] != FORMATO:
            return None
        g = Grafo(nos=c["nos"], fios=[Fio(**f) for f in c["fios"]]).conferir_forma()
        c = {**c, "grafo": g, "dados": {str(k): str(v) for k, v in c["dados"].items()}, "modelos": {str(k): str(v) for k, v in c["modelos"].items()}}
        return c, c["codigo"] == marca(arquivos)
    except (KeyError, ValueError, TypeError, AttributeError, ErroArqueia):
        return None
