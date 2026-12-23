"""O código gerado, com o bloco de origem de cada linha. O mapa fica fora do arquivo que a pessoa leva."""

from __future__ import annotations

from collections.abc import Iterable


class Folha:
    """Um arquivo sendo escrito. ``f("texto", bloco, bloco)`` acrescenta uma ou mais linhas."""

    def __init__(self) -> None:
        self.linhas: list[tuple[str, tuple[str, ...]]] = []

    def __call__(self, texto: str = "", *blocos: str) -> None:
        nos = tuple(dict.fromkeys(b for b in blocos if b))
        self.linhas += [(l, nos) for l in texto.split("\n")]

    def titulo(self, texto: str) -> None:
        self.pular()
        self(f"# {'-' * max(4, 70 - len(texto))} {texto}")

    def pular(self, quantas: int = 1) -> None:
        """Deixa exatamente ``quantas`` linhas em branco antes do que vem."""
        while self.linhas and not self.linhas[-1][0]:
            self.linhas.pop()
        if self.linhas:
            self.linhas += [("", ())] * quantas

    def arrumar(self) -> None:
        """Duas linhas em branco em volta de cada função e classe, como manda o costume do Python."""
        out: list[tuple[str, tuple[str, ...]]] = []
        aberta = funcao = False  # dentro de aspas triplas; dentro de uma função
        for l, b in self.linhas:
            topo = bool(l) and not l[0].isspace() and not aberta and l[0] not in ")]}"
            if topo:
                abre = l.startswith(("def ", "async def ", "class ", "@"))
                antes = next((q for q, _ in reversed(out) if q), "")
                if out and (funcao or abre) and not (antes.startswith("@") or (antes.startswith("# ") and "----" not in antes and out[-1][0])):
                    while out and not out[-1][0]:
                        out.pop()
                    out += [("", ())] * 2
                funcao = abre
            if l.count('"""') % 2:
                aberta = not aberta
            out.append((l, b))
        self.linhas = out

    @property
    def texto(self) -> str:
        return "\n".join(l for l, _ in self.linhas).rstrip() + "\n"

    @property
    def mapa(self) -> list[list[str]]:
        """Linha a linha, os blocos que a geraram."""
        return [list(b) for _, b in self.linhas][: self.texto.count("\n")]


def entre_aspas(texto: str) -> str:
    """Um texto longo, com aspas triplas, sem nada que as feche antes da hora."""
    t = texto.replace("\\", "\\\\").replace('"""', "'''").strip()
    return f'"""{t}{" " if t.endswith(chr(34)) else ""}"""'


def quebrar(itens: Iterable[str], abre: str, fecha: str, recuo: str = "", largo: int = 130) -> str:
    """``f(a, b, c)`` em uma linha, ou um item por linha quando não cabe."""
    l = list(itens)
    uma = f"{recuo}{abre}{', '.join(l)}{fecha}"
    if len(uma) <= largo and "\n" not in uma:
        return uma
    return "\n".join([f"{recuo}{abre}".rstrip(), *(f"{recuo}    {i}," for i in l), f"{recuo}{fecha}"])
