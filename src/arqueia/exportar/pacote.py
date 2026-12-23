"""Monta o zip de um modelo para cada destino. Só entram números em formato aberto, textos e programas curtos (RF-1033)."""

from __future__ import annotations

import io
import json
import zipfile
from importlib.metadata import version
from importlib.resources import files
from typing import Any

import numpy as np

from arqueia.armazenamento.arquivos import empacotar
from arqueia.exportar import ficha as fc
from arqueia.familias.tabela.explicar import tipico

LEIA = """{nome}
{risco}

Modelo criado na Arqueia. {placar}. A ficha completa está em FICHA.md.

Conteúdo
{itens}
Como usar
{passos}
"""
JSON = ("modelo.json", "o desenho do modelo, como foi medido e o que ele espera receber")

Pesos = dict[str, np.ndarray]


def _fonte(pacote: str, nome: str) -> str:
    return (files(pacote) / nome).read_text(encoding="utf-8")


def corpo(ficha: dict[str, Any], prompt: str) -> str:
    c = {k: ficha[k] for k in ("familia", "nome", "modelo", "medidas", "leitura", "criado") if k in ficha}
    if ficha["familia"] == "texto":
        c["prompt"] = prompt
    if d := ficha["modelo"].get("decisoes"):  # as respostas da prova só servem para comparar versões, e são pedidos da pessoa
        c["modelo"] = {**ficha["modelo"], "decisoes": {k: v for k, v in d.items() if k != "prova"}}
    return json.dumps(c, ensure_ascii=False, indent=1)


def _zipar(ficha: dict[str, Any], itens: dict[str, tuple[str, str | bytes]], passos: list[str], conferido: str = "") -> bytes:
    """``itens``: nome do arquivo → (o que é, conteúdo)."""
    lista = "".join(f"  {n:<14}{diz}\n" for n, (diz, _) in itens.items())
    leia = LEIA.format(nome=ficha["nome"], risco="=" * len(ficha["nome"]), placar=ficha["leitura"]["placar"].capitalize(), itens=lista, passos="\n".join(f"  {i}. {p}" for i, p in enumerate(passos, 1)))
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("LEIA-ME.txt", leia)
        z.writestr("FICHA.md", fc.montar(ficha, conferido))
        for n, (_, dado) in itens.items():
            z.writestr(n, dado)
    return s.getvalue()


def _comando_texto(m: dict[str, Any]) -> str:
    if m["midia"]:
        return "python escrever.py 0"
    if m.get("decisoes"):
        return 'python escrever.py "seu pedido"'
    if m.get("instrucoes"):
        nome = str(next((i for i, _ in m["instrucoes"]["lista"]), "formal")).replace('"', "")
        return f'python escrever.py "comece aqui" "{nome}"'
    return 'python escrever.py "comece aqui"'


# ------------------------------------------------------------ Python
def montar(ficha: dict[str, Any], pesos: Pesos, prompt: str = "") -> bytes:
    """Para usar em Python, só com o NumPy."""
    pede, fam, m = "numpy", ficha["familia"], ficha["modelo"]
    prever = _fonte("arqueia.familias.tabela", "prever.py")
    if fam == "texto":
        progs, comando = {"escrever.py": _fonte("arqueia.exportar", "escrever.py")}, _comando_texto(m)
        usa = "from escrever import Modelo"
    elif fam == "tabela":
        progs, comando = {"prever.py": prever, "usar.py": _fonte("arqueia.exportar", "usar_tabela.py"), "exemplo.json": json.dumps([tipico(m["preparo"])], ensure_ascii=False, indent=1)}, "python usar.py casos.csv"
        usa = "from usar import responder"
    else:
        metodos = _fonte("arqueia.familias.serie", "metodos.py").replace("from arqueia.familias.tabela import prever as pv", "import prever as pv")
        progs, comando = {"prever.py": prever, "metodos.py": metodos, "usar.py": _fonte("arqueia.exportar", "usar_serie.py")}, "python usar.py 7"
        usa = "from usar import proximos"
        if any(p["tipo"] == "lebre" for p in m["pecas"]):
            progs["metodos.py"] = metodos.replace("from arqueia.familias.serie import adaptativa", "import adaptativa")
            progs["adaptativa.py"] = _fonte("arqueia.familias.serie", "adaptativa.py")
            pede = f"numpy lebre=={version('lebre')}"
    itens: dict[str, tuple[str, str | bytes]] = {
        JSON[0]: (JSON[1], corpo(ficha, prompt)),
        "pesos.npz": ("os números que ele aprendeu, em formato NumPy sem código", empacotar({k: v for k, v in pesos.items() if k not in ("erros", "antes")})),
        **{n: ("um caso de exemplo" if n.endswith(".json") else "programa em Python", t) for n, t in progs.items()},
    }
    return _zipar(ficha, itens, [f"Instale o Python e, no terminal, rode: pip install {pede}", f"Nesta pasta, rode: {comando}", f"Dentro de um programa seu, nesta pasta, comece com: {usa}"])


# ------------------------------------------------------------ em um programa (ONNX)
EXEMPLO_PY = '''"""Usa o modelo.onnx com o onnxruntime. Instale com: pip install onnxruntime"""

import numpy as np
import onnxruntime as ort

s = ort.InferenceSession("modelo.onnx")
# Uma linha por caso. Número vazio é np.nan, e texto vazio é "".
r = s.run(None, {{
{linhas}
}})
print(r)
'''
EXEMPLO_JS = '''// Usa o modelo.onnx fora do Python. Instale com: npm install onnxruntime-web
import * as ort from "onnxruntime-web";
import {{ readFileSync }} from "node:fs";

const s = await ort.InferenceSession.create(readFileSync("modelo.onnx"));
// Uma linha por caso. Número vazio é NaN, e texto vazio é "".
const r = await s.run({{
{linhas}
}});
for (const nome in r) console.log(nome, r[nome].data);
'''


def exemplos_onnx(preparo: list[dict[str, Any]]) -> tuple[str, str]:
    """O mesmo caso em Python e em JavaScript, com as colunas da pessoa."""
    caso, py, js = tipico(preparo), [], []
    for p in preparo:
        v, nome = caso[p["coluna"]], json.dumps(p["coluna"], ensure_ascii=False)
        dado = json.dumps(float(v) if p["tipo"] == "numero" else str(v), ensure_ascii=False)
        py.append(f"    {nome}: np.array([[{dado}]], {'np.float64' if p['tipo'] == 'numero' else 'object'}),")
        js.append(f"  {nome}: new ort.Tensor({'"float64", Float64Array.of(' + dado + ')' if p['tipo'] == 'numero' else '"string", [' + dado + ']'}, [1, 1]),")
    return EXEMPLO_PY.format(linhas="\n".join(py)), EXEMPLO_JS.format(linhas="\n".join(js))


def exemplo_site(preparo: list[dict[str, Any]]) -> str:
    """O exemplo de JavaScript, como ele fica dentro de uma página."""
    t = exemplos_onnx(preparo)[1]
    t = t.replace("// Usa o modelo.onnx fora do Python. Instale", "// Ponha o modelo.onnx junto dos arquivos do site. Instale").replace('import { readFileSync } from "node:fs";\n', "")
    return t.replace('readFileSync("modelo.onnx")', '"modelo.onnx"')


def onnx(ficha: dict[str, Any], dado: bytes, conferido: str, prompt: str = "") -> bytes:
    m = ficha["modelo"]
    itens: dict[str, tuple[str, str | bytes]] = {"modelo.onnx": ("o modelo inteiro, com o preparo das colunas" if ficha["familia"] == "tabela" else "as contas do modelo", dado)}
    if ficha["familia"] == "tabela":
        py, js = exemplos_onnx(m["preparo"])
        itens |= {"exemplo.py": ("como chamar em Python", py), "exemplo.mjs": ("como chamar em JavaScript", js)}
        passos = ["Escolha o ONNX Runtime da sua linguagem: há versões para C#, Java, JavaScript, C++, Python e outras.", "Abra modelo.onnx e mande cada coluna com o nome dela, como nos exemplos."]
    else:
        itens |= {JSON[0]: ("o dicionário de tokens e o desenho", corpo(ficha, prompt)), "escrever.py": ("como cortar o texto e pedir um token por vez", _fonte("arqueia.exportar", "escrever.py"))}
        passos = ["Instale o Python e, no terminal, rode: pip install numpy onnxruntime", f"Nesta pasta, rode: {_comando_texto(m)}", "Em outra linguagem, repita o que escrever.py faz: cortar o texto, trocar cada token pelo número dele e mandar os números a modelo.onnx."]
    return _zipar(ficha, itens, passos, conferido)


# ------------------------------------------------------------ no Ollama (GGUF)
def nome_ollama(nome: str) -> str:
    import re
    import unicodedata

    limpo = unicodedata.normalize("NFKD", nome.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", limpo).strip("-")[:60] or "modelo"


def _entre(t: str) -> str:
    return t.replace('"""', "'''")


def modelfile_slm(prompt: str) -> str:
    """O texto sai como entrou no treino: a instrução, se houver, e depois o começo. Uma linha nova encerra."""
    linhas = ["FROM ./modelo.gguf", 'TEMPLATE """{{ if .System }}Instrução: {{ .System }}. {{ end }}{{ .Prompt }}"""', "PARAMETER temperature 0.7", 'PARAMETER stop "\\n"', "PARAMETER repeat_penalty 1.0"]
    if prompt.strip():
        linhas.append(f'SYSTEM """{_entre(" ".join(prompt.split()).rstrip(". "))}"""')
    return "\n".join(linhas) + "\n"


def ollama(ficha: dict[str, Any], dado: bytes, conferido: str, prompt: str = "") -> bytes:
    n = nome_ollama(ficha["nome"])
    itens: dict[str, tuple[str, str | bytes]] = {"modelo.gguf": ("o modelo inteiro, com o tokenizador", dado), "Modelfile": ("a receita que o Ollama lê", modelfile_slm(prompt))}
    return _zipar(ficha, itens, ["Extraia o zip e abra o terminal nesta pasta.", f"Rode: ollama create {n} -f Modelfile", f"Rode: ollama run {n}", "No LM Studio ou no llama.cpp, abra direto o arquivo modelo.gguf."], conferido)
