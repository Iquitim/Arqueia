"""Erros que a pessoa lê: o que houve e como corrigir."""

from __future__ import annotations


class ErroArqueia(Exception):
    """Mensagem pronta para a tela. ``detalhe`` guarda a parte técnica."""

    def __init__(self, mensagem: str, detalhe: str = "", codigo: int = 422) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhe = detalhe
        self.codigo = codigo


class NaoAchado(ErroArqueia):
    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo=404)
