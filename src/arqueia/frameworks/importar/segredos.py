"""Chaves e senhas escritas no código. Elas saem do texto antes de qualquer outra leitura (RF-1136)."""

from __future__ import annotations

import math
import re

FORA = "CHAVE_REMOVIDA"
CONHECIDAS = re.compile(
    r"sk-[A-Za-z0-9_-]{16,}|(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{16,}|xox[abeprs]-[A-Za-z0-9-]{10,}"
    r"|hf_[A-Za-z0-9]{24,}|gsk_[A-Za-z0-9]{24,}|(?:tvly|lsv2|pplx|xai|r8|co)[-_][A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
)
SENHA_EM_URL = re.compile(r"(?<=://)([^\s:/@'\"{}]+):([^\s:/@'\"{}]+)(?=@)")
# Um nome que promete segredo, recebendo um texto fixo.
NOME = re.compile(r"""(?ix)
    ( (?:^|[^a-z0-9]) (?:[a-z0-9]+[_-])* (?:api[_-]?key|apikey|secret|token|password|passwd|senha|chave|credential|private[_-]?key|access[_-]?key|auth) (?:[_-][a-z0-9]+)* ["']?\]? \s* (?::\s*[a-z]+\s*)? [:=] \s* )
    (["']) ([^"'\n]{6,}) \2""")
SETENV = re.compile(r"""(?i)(environ\.setdefault\(\s*["'][a-z0-9_]*(?:key|secret|token|password)[a-z0-9_]*["']\s*,\s*)(["'])([^"'\n]{6,})\2""")
FALSAS = re.compile(r"(?i)^(your|my|the|a|an|sua|seu|insert|enter|replace|change|dummy|fake|test|example|none|null|not[-_ ]?needed|empty|xxx+|\.\.\.|<|\{|\$|ollama|placeholder|" + FORA + ")|[ {}<>$%]|_API_KEY$|_TOKEN$|_SECRET$")


def _parece(nome: str, t: str) -> bool:
    """Uma chave mistura letras e números sem padrão. Já uma senha pode ser qualquer palavra: na dúvida, sai."""
    if FALSAS.search(t):
        return False
    if SENHA.search(nome):
        return True
    conta = {c: t.count(c) for c in set(t)}
    acaso = -sum(n / len(t) * math.log2(n / len(t)) for n in conta.values())
    return len(t) >= 16 and acaso > 3.2 and bool(re.search(r"\d", t)) and max(map(len, re.split(r"[-_./:]", t))) >= 12


SENHA = re.compile(r"(?i)passw|senha|secret")
# Em YAML, TOML e linhas de comando, o valor vem sem aspas.
SOLTA = re.compile(r"""(?im)^(\s*(?:-\s+|\#\s*|!|export\s+|%env\s+)*[a-z0-9_.-]*(?:api[_-]?key|secret|token|password|passwd|senha)\s*[:=][ \t]*)([^\s"'#,(){}\[\]]{6,})[ \t]*$""")
PORTADOR = re.compile(r"(?i)(\b(?:bearer|basic)\s+)([a-z0-9._~+/=-]{20,})")


def tirar(arquivo: str, texto: str) -> tuple[str, list[dict[str, object]]]:
    """O texto sem as chaves, com as mesmas linhas, e onde cada uma estava. O valor não é guardado em lugar nenhum."""
    achados: list[tuple[int, str]] = []

    def por(m: re.Match[str], que: str, novo: str) -> str:
        achados.append((m.string.count("\n", 0, m.start()) + 1, que))
        return novo + "\n" * m.group(0).count("\n")

    def nomeada(m: re.Match[str]) -> str:
        if not _parece(m[1], m[3]):
            return m[0]
        return por(m, "senha ou chave com nome", f"{m[1]}{m[2]}{FORA}{m[2]}")

    texto = CONHECIDAS.sub(lambda m: por(m, "chave de um serviço", FORA), texto)
    texto = SENHA_EM_URL.sub(lambda m: por(m, "senha em um endereço", f"{m[1]}:{FORA}"), texto)
    texto = PORTADOR.sub(lambda m: por(m, "chave em um cabeçalho", m[1] + FORA) if re.search(r"\d", m[2]) else m[0], texto)
    for r in (NOME, SETENV):
        texto = r.sub(nomeada, texto)
    texto = SOLTA.sub(lambda m: por(m, "senha ou chave com nome", m[1] + FORA) if _parece(m[1], m[2]) else m[0], texto)
    return texto, [{"arquivo": arquivo, "linha": l, "que": q} for l, q in sorted(set(achados))]
