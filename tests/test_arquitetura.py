"""As regras de modularização valem para sempre: tamanho dos arquivos e direção das importações."""

import re
from pathlib import Path

RAIZ = Path(__file__).parents[1]
FONTE = RAIZ / "src/arqueia"
# Cada camada só pode conhecer as que estão à sua direita.
PODE = {
    "dominio": {"dominio"},
    "familias": {"familias", "dominio"},
    "armazenamento": {"armazenamento", "dominio"},
    "decisao": {"decisao", "dominio"},
    "execucao": {"execucao", "familias", "armazenamento", "dominio"},
    "exportar": {"exportar", "familias", "armazenamento", "dominio"},
    "abertos": {"abertos", "familias", "armazenamento", "dominio", "config"},
    "equipe": {"equipe", "armazenamento", "dominio"},
    "servico": {"servico", "exportar", "equipe", "abertos", "agente", "execucao", "decisao", "familias", "armazenamento", "dominio", "config"},
    "servir": {"servir", "servico", "exportar", "agente", "familias", "armazenamento", "dominio"},
    "agente": {"agente", "equipe", "servico", "familias", "armazenamento", "dominio"},
    "frameworks": {"frameworks", "servico", "equipe", "agente", "exportar", "abertos", "familias", "armazenamento", "dominio"},
    "exemplos": {"exemplos", "servico", "familias", "armazenamento", "dominio"},
}


def arquivos():
    for pasta, exts in ((FONTE, (".py", ".js", ".css", ".html")), (RAIZ / "tests", (".py",)), (RAIZ / "ferramentas", (".py",)), (RAIZ / "empacotar", (".py", ".iss", ".spec"))):
        yield from (f for f in pasta.rglob("*") if f.suffix in exts)


def test_nenhum_arquivo_passa_de_800_linhas():
    grandes = {str(f.relative_to(RAIZ)): n for f in arquivos() if (n := len(f.read_text(encoding="utf-8").splitlines())) > 800}
    assert not grandes


def test_importacoes_respeitam_as_camadas():
    ruins = []
    for f in FONTE.rglob("*.py"):
        camada = f.relative_to(FONTE).parts[0]
        for m in re.findall(r"^\s*(?:from|import) arqueia\.(\w+)", f.read_text(encoding="utf-8"), re.M):
            if camada in PODE and m not in PODE[camada] | {"erros"}:
                ruins.append(f"{f.name} importa {m}")
    assert not ruins


def test_nada_de_pickle_nem_eval():
    for f in FONTE.rglob("*.py"):
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"\bimport pickle|\bpickle\.load|\beval\(|\bexec\(|allow_pickle=True|shell=True", t), f.name
