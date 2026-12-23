"""O projeto inteiro que a pessoa leva: a equipe no framework, as ferramentas, os modelos, um teste e as instruções (RF-1114)."""

from __future__ import annotations

import io
import json
import re
import zipfile
from collections.abc import Callable
from importlib.resources import files
from typing import Any

from arqueia.equipe.repasse import numeros, valor
from arqueia.erros import ErroArqueia
from arqueia.exportar import pacote
from arqueia.frameworks import volta
from arqueia.frameworks.contrato import Desenho, Funcao, Projeto, Tradutor
from arqueia.frameworks.mapa import Folha, entre_aspas, quebrar
from arqueia.frameworks.tradutores import TODOS

PARTE = re.compile(r"[ \t]*(--hash=\S+|\\$)")
OLLAMA = "http://localhost:11434/v1"
Pesos = Callable[[str, int], dict[str, Any]]


def _modelo(nome: str) -> str:
    return (files("arqueia.frameworks.textos") / nome).read_text(encoding="utf-8")


def tradutor(qual: str) -> Tradutor:
    if qual not in TODOS:
        raise ErroArqueia("A Arqueia não conhece este framework.")
    return TODOS[qual]


def travas(t: Tradutor) -> str:
    """Todas as bibliotecas, com a versão e o SHA-256 de cada arquivo."""
    return (files("arqueia.frameworks") / "travas" / f"{t.id}.txt").read_text(encoding="utf-8")


# ------------------------------------------------------------ ferramentas.py
def _funcao(x: Funcao, f: Folha) -> None:
    f.pular(2)
    f(quebrar([f"{p.nome}: {p.tipo}" + (f" = {p.padrao}" if p.padrao is not None else "") for p in x.params], f"def {x.nome}(", ") -> str:"), x.no)
    doc = entre_aspas(x.como)[:-3]
    if x.params:
        doc += "\n\n    Args:\n" + "\n".join(f"        {p.nome}: {p.como.replace(chr(92), '/')}" for p in x.params) + "\n    "
    f(f'    {doc}"""', x.no)
    for l in x.corpo:
        f(f"    {l}", x.no)


def ferramentas(d: Desenho) -> Folha:
    f = Folha()
    f('"""O que os agentes podem usar. São funções comuns: o nome, os tipos e a descrição de cada uma é o que o LLM lê."""')
    f.pular()
    if any("Literal[" in p.tipo for x in d.funcoes for p in x.params):
        f("from typing import Literal")
        f.pular()
    for m in sorted({m for x in d.funcoes for m in x.usa}):
        f(f"import {m}")
    for x in d.funcoes:
        _funcao(x, f)
    f.arrumar()
    return f


# ------------------------------------------------------------ o que vai em volta
def _env(d: Desenho) -> str:
    out = ["# Copie este arquivo com o nome .env e preencha. Não publique o .env: ele pode ter chaves.", "", "# Qualquer serviço que fale o formato da API da OpenAI. Este é o endereço do Ollama neste computador.", f"LLM_URL={OLLAMA}", "# O Ollama não pede chave, mas o campo não pode ficar vazio.", "LLM_CHAVE=ollama"]
    for l in d.llms:
        out += ["", f"# {l.rotulo}. No Ollama, baixe antes com: ollama pull {l.modelo}" if l.modelo else "# Escreva o nome de um modelo que saiba usar ferramentas (tool calling)."]
        out.append(f"{l.ambiente}={l.modelo}")
    if d.na_arqueia:
        out += ["", "# Serviço local da Arqueia, que atende os modelos treinados.", "ARQUEIA_URL=http://127.0.0.1:47851", "ARQUEIA_CHAVE="]
    return "\n".join(out) + "\n"


def _falas(d: Desenho) -> list[str]:
    """O que o LLM de mentira precisa dizer para passar por todos os caminhos com condição."""
    out = ["certo"]
    for r in d.fluxo:
        if r.se and r.se.op in ("contem", "igual", "opcao"):
            out.append(r.se.valor)
        elif r.se and r.se.op in ("maior", "menor") and (n := numeros(r.se.valor)):
            out.append(f"{valor(n[0]) + (1 if r.se.op == 'maior' else -1):g}".replace(".", ","))
    return list(dict.fromkeys(out))


def _teste(d: Desenho) -> str:
    def j(x: Any) -> str:
        return json.dumps(x, ensure_ascii=False).replace("\\", "\\\\").replace('"""', "'''")

    return _modelo("testar.py").replace("@AGENTES@", j({a.nome: a.var for a in d.agentes})).replace("@FERRAMENTAS@", j([x.nome for x in d.funcoes])).replace("@FALAS@", j(_falas(d)))


def _leia(d: Desenho, t: Tradutor, arquivos: dict[str, str | bytes]) -> str:
    diz = {
        "equipe.py": f"os agentes e como eles trabalham, com {t.nome}. Comece a ler por aqui", "ferramentas.py": "o que os agentes podem usar", "conversa.py": "o que um agente diz ao outro",
        "caminhos.py": "as condições e as voltas entre os agentes", "treinados.py": "abre os modelos da pasta modelos", "tabelas.py": "responde perguntas sobre os arquivos da pasta dados", "memoria.py": "lê e guarda anotações e fatos",
        "arqueia.py": "chama os modelos na Arqueia aberta", "trazidas.py": "chama as ferramentas que vieram de outro projeto, em arquivos com o nome trazida", "desenho.arqueia.json": "o desenho, para abrir este projeto de volta na Arqueia", "testar.py": "confere se tudo está no lugar, sem precisar de um LLM", "requirements.txt": "as bibliotecas, com a versão testada de cada uma", ".env.example": "o que preencher antes de usar",
    }  # fmt: skip
    pastas = ["`modelos/`: os modelos treinados na Arqueia"] * any(a.startswith("modelos/") for a in arquivos) + ["`dados/`: as tabelas, os fatos e as anotações"] * any(a.startswith("dados/") for a in arquivos)
    lista = "\n".join(f"- {x}" for x in [*(f"`{a}`: {diz[a]}" for a in diz if a in arquivos or a in ("testar.py", "requirements.txt", ".env.example")), *pastas])
    agentes = "\n".join(f"- **{a.nome}**: {a.funcao or 'sem função escrita'}" for a in d.agentes)
    muda = "\n".join(f"- **{n.assunto}**: {n.texto}" for n in d.notas + t.notas(d) if n.nivel != "igual") or "- Nada."
    return f"""# {d.nome}

{"Um agente" if len(d.agentes) == 1 else "Uma equipe de agentes"} com [{t.nome}]({t.site}), a partir de um desenho feito na Arqueia. Não depende da Arqueia para rodar{", a não ser pelos modelos treinados, que são atendidos por ela" if d.na_arqueia else ""}.

{agentes}

## Como usar

Precisa do Python 3.13.

1. Crie um ambiente: `python -m venv .venv`
2. Ative. No Windows, `.venv\\Scripts\\activate`. No Linux e no Mac, `source .venv/bin/activate`
3. Instale: `pip install -r requirements.txt`
4. Confira: `python testar.py`
5. Copie `.env.example` com o nome `.env` e diga qual LLM usar
6. Converse: `python equipe.py "escreva aqui o seu pedido"`

## O que há aqui

{lista}

## O que muda em relação ao desenho

{muda}

## Cuidados

- Um LLM pode errar e pode usar a ferramenta errada. Confira antes de decidir algo importante.
- A telemetria do framework vem desligada.
- As licenças das bibliotecas estão em `LICENCAS.md`.
"""


def _licencas(t: Tradutor) -> str:
    return f"""# Licenças

- {t.nome}: {t.licenca}. Site: {t.site}
- python-dotenv: BSD de três cláusulas
- NumPy: BSD de três cláusulas

As outras bibliotecas de `requirements.txt` vêm com a licença de cada uma. Para ver todas depois de instalar: `pip install pip-licenses` e `pip-licenses`.

O código deste projeto e os modelos treinados são de quem fez o desenho.
"""


def montar(d: Desenho, t: Tradutor) -> Projeto:
    """O código e o mapa, sem os modelos nem os dados. É rápido, e roda a cada mudança no desenho."""
    equipe = Folha()
    t.escrever(d, equipe)
    ferr = ferramentas(d)
    arquivos: dict[str, str | bytes] = {"equipe.py": equipe.texto, "ferramentas.py": ferr.texto}
    if re.search(r"^from conversa import", equipe.texto, re.M):
        arquivos["conversa.py"] = _modelo("conversa.py")
    if re.search(r"^from caminhos import", equipe.texto, re.M):
        arquivos["caminhos.py"] = _modelo("caminhos.py")
    for m in sorted({m for x in d.funcoes for m in x.usa}):
        arquivos[f"{m}.py"] = d.trazidos.get(m) or _modelo(f"{m}.py")
    return Projeto(arquivos, {"equipe.py": equipe.mapa, "ferramentas.py": ferr.mapa}, d.notas + t.notas(d))


def completar(p: Projeto, d: Desenho, t: Tradutor, pesos: Pesos, desenho: Callable[[dict[str, str | bytes]], str] | None = None) -> dict[str, str | bytes]:
    """Tudo o que vai no zip."""
    out = {**p.arquivos, "testar.py": _teste(d), "requirements.txt": "\n".join(l for l in (PARTE.sub("", l).rstrip() for l in travas(t).splitlines()) if l.strip() and not l.lstrip().startswith("#")) + "\n", ".env.example": _env(d), ".gitignore": ".env\n.venv/\n__pycache__/\n", "LICENCAS.md": _licencas(t)}
    out |= {f"dados/{n}": x for n, x in d.dados.items()}
    for pasta, (no, ficha, prompt) in d.modelos.items():
        with zipfile.ZipFile(io.BytesIO(pacote.montar(ficha, pesos(no, ficha["n"]), prompt))) as z:
            out |= {f"modelos/{pasta}/{n}": z.read(n) for n in z.namelist()}
    if desenho:
        out[volta.ARQUIVO] = desenho(out)
    out["LEIA-ME.md"] = _leia(d, t, out)
    return out


def zipar(arquivos: dict[str, str | bytes], pasta: str) -> bytes:
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
        for n, dado in sorted(arquivos.items()):
            z.writestr(f"{pasta}/{n}", dado)
    return s.getvalue()
