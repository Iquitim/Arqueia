"""O arquivo .arqueia que a pessoa salva e abre. A cópia de trabalho continua na pasta da Arqueia, salva sozinha.

O elo entre os dois fica em ``arquivo.json``, dentro da pasta do projeto, e nunca vai no pacote: ele tem o caminho do disco.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import ELO, MAX_PACOTE, Deposito
from arqueia.erros import ErroArqueia

EXTENSAO = ".arqueia"


class MudouFora(ErroArqueia):
    """O arquivo no disco não é mais o que a Arqueia gravou ou abriu."""


def _marca(dep: Deposito, pid: str) -> str:
    """Resumo do que iria para o arquivo. As datas de alteração não contam como mudança."""
    p = {k: v for k, v in dep.ler(pid).items() if k not in ("alterado", "criado")}
    outros = [[n, f.stat().st_size, f.stat().st_mtime_ns] for n, f in dep.arquivos(pid) if n != "projeto.json"]
    return hashlib.sha256(json.dumps([p, outros], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _foto(f: Path) -> list[int]:
    s = f.stat()
    return [s.st_size, s.st_mtime_ns]


def elo(dep: Deposito, pid: str) -> dict[str, Any] | None:
    f = dep.pasta(pid) / ELO
    try:
        e = aq.ler_json(f) if f.is_file() else None
        return e if e and Path(e["caminho"]).is_absolute() and "marca" in e and "foto" in e else None
    except (ErroArqueia, KeyError, TypeError, ValueError):
        return None


def _ligar(dep: Deposito, pid: str, f: Path, sha: str) -> None:
    for q in dep.listar():  # um arquivo pertence a um projeto só
        if q["id"] != pid and (e := elo(dep, q["id"])) and _mesmo(e["caminho"], f):
            (dep.pasta(q["id"]) / ELO).unlink(missing_ok=True)
    aq.gravar_json(dep.pasta(pid) / ELO, {"caminho": str(f), "sha256": sha, "foto": _foto(f), "marca": _marca(dep, pid)})


def _mesmo(a: str, b: Path) -> bool:
    return str(a).casefold() == str(b).casefold()


def estado(dep: Deposito, pid: str) -> dict[str, Any] | None:
    """Para a tela: em que arquivo o projeto está e se há mudança que ainda não foi para lá."""
    if not (e := elo(dep, pid)):
        return None
    f = Path(e["caminho"])
    return {"nome": f.name, "caminho": str(f), "salvo": e["marca"] == _marca(dep, pid), "existe": f.is_file()}


def salvar(dep: Deposito, pid: str, destino: Path | None = None, substituir: bool = False) -> dict[str, Any]:
    """Sem ``destino``, grava no arquivo de sempre. O arquivo antigo só some quando o novo está inteiro no disco."""
    if destino is None:
        if not (e := elo(dep, pid)):
            raise ErroArqueia("Este projeto ainda não tem um arquivo. Escolha onde salvar.")
        f = Path(e["caminho"])
        if f.is_file() and not substituir and _foto(f) != e["foto"]:
            raise MudouFora(f"{f.name} foi alterado fora desta janela depois que você o salvou.")
    else:
        f = destino if destino.suffix.lower() == EXTENSAO else destino.with_name(destino.name + EXTENSAO)
        f = f.absolute()
    with dep.trava:
        dado = dep.exportar(pid)
        try:
            if not f.parent.is_dir():  # um pendrive tirado não pode virar uma pasta nova em outro lugar
                raise FileNotFoundError(f.parent)
            aq.gravar(f, dado)
        except (OSError, ErroArqueia) as x:
            raise ErroArqueia(f"Não consegui gravar {f.name}. Confira se a pasta existe, se há espaço e se ela permite escrita. O projeto continua guardado na Arqueia.", repr(x)) from x
        _ligar(dep, pid, f, aq.resumo(dado))
    return estado(dep, pid) or {}


def abrir(dep: Deposito, f: Path) -> str:
    """O projeto do arquivo. Se ele já estava aqui e o arquivo é o mesmo, volta a ele; se mudou, entra como outro, e o antigo fica."""
    f = f.absolute()
    if f.suffix.lower() != EXTENSAO:
        raise ErroArqueia(f"{f.name} não é um projeto da Arqueia. Eles terminam em {EXTENSAO}.")
    try:
        if f.stat().st_size > MAX_PACOTE:
            raise ErroArqueia("O arquivo é grande demais para ser um projeto.")
        dado = f.read_bytes()
    except OSError as x:
        raise ErroArqueia(f"Não consegui abrir {f.name}. Confira se o arquivo ainda está no lugar.", repr(x)) from x
    sha = aq.resumo(dado)
    for q in dep.listar():
        if not q.get("estragado") and (e := elo(dep, q["id"])) and _mesmo(e["caminho"], f) and e.get("sha256") == sha:
            return q["id"]
    with dep.trava:
        pid = dep.importar(dado)
        _ligar(dep, pid, f, sha)
    return pid


__all__ = ["EXTENSAO", "MudouFora", "abrir", "elo", "estado", "salvar"]
