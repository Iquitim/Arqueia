"""O desenho vira código em doze frameworks. Nenhum é instalado aqui: quem os roda de verdade é ferramentas/ e a tela."""

import ast
import io
import re
import socket
import tomllib
import zipfile
from pathlib import Path

import pytest

from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.dominio.grafo import Fio, No
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.frameworks import desenho, projeto
from test_equipe_contrato import equipe
from test_importar import EQUIPES, gerar

RAIZ = Path(__file__).parents[1]
FWS = list(projeto.TODOS)


def equipe_de(lab, qual):
    pid = galeria.abrir(lab, qual)
    g = lab.grafo(pid)
    return pid, (next((n for n in g.nos if n.tipo == "cap_equipe"), None) or next(n for n in g.nos if n.tipo == "cap_agente")).id


def test_sao_os_doze_da_lista():
    assert len(FWS) == 12
    for t in projeto.TODOS.values():
        assert t.nome and t.licenca and t.site.startswith("https://") and t.pacotes and t.ideia
        linhas = [l for l in projeto.travas(t).splitlines() if re.match(r"[A-Za-z0-9]", l)]
        assert linhas and all("==" in l for l in linhas) and "--hash=sha256:" in projeto.travas(t)  # nada muda por baixo


def test_cada_framework_mora_em_um_arquivo_so():
    """Quando um deles mudar, muda um arquivo."""
    pasta, nomes = RAIZ / "src/arqueia/frameworks", {t.modulo.split(".")[0]: i for i, t in projeto.TODOS.items()}
    for f in pasta.rglob("*.py"):
        if f.stem in FWS or "textos" in f.parts or f.name == "isolado.py":  # o ensaio da leitura usa um projeto de exemplo
            continue
        achou = [m for m in nomes if re.search(rf"\b(?:import|from) {re.escape(m)}\b", f.read_text(encoding="utf-8"))]
        assert not achou, (f.name, achou)


def test_a_arqueia_nao_depende_de_nenhum():
    deps = " ".join(tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]).lower()
    assert not [p for t in projeto.TODOS.values() for p in t.pacotes if re.split(r"[\[=<>~]", p)[0].lower() in deps]


@pytest.mark.parametrize("fw", FWS)
def test_codigo_valido_e_todo_bloco_no_mapa(lab, fw):
    """CA-108: cada linha sabe de que bloco veio, e cada agente e ferramenta tem linhas."""
    pid = lab.dep.criar("x")
    for nome, g in EQUIPES.items():
        lab.dep.gravar_grafo(pid, g)
        d = desenho.ler(pid, lab.grafo(pid), "e", lab.fluxo)
        p = projeto.montar(d, projeto.tradutor(fw))
        for a, t in p.arquivos.items():
            if a.endswith(".py"):
                ast.parse(t)
        assert all(len(p.mapa[a]) == len(p.arquivos[a].splitlines()) for a in p.mapa), nome
        ditos = {b for l in p.mapa.values() for x in l for b in x}
        assert {a.no for a in d.agentes} <= ditos, nome
        assert all(a.nome in p.arquivos["equipe.py"] for a in d.agentes)
        assert p.notas and all(n.nivel in ("igual", "parecido", "nao") for n in p.notas)


@pytest.mark.parametrize("fw", FWS)
def test_projeto_completo(lab, fw):
    """CA-109: tudo o que ele usa está dentro dele."""
    pid, cap = equipe_de(lab, "retencao")
    d, arqs = gerar(lab, pid, cap, fw)
    assert {"LEIA-ME.md", "LICENCAS.md", "requirements.txt", ".env.example", "testar.py", "equipe.py", "ferramentas.py"} <= set(arqs)
    texto = "\n".join(t for a, t in arqs.items() if isinstance(t, str) and a.endswith((".py", ".example")))
    assert "arqueia" not in {n.names[0].name.split(".")[0] for a, t in arqs.items() if a.endswith(".py") for n in ast.walk(ast.parse(t)) if isinstance(n, ast.Import)}
    daqui = {a.removesuffix(".py") for a in arqs if a.endswith(".py")}
    assert {q for f in d.funcoes for q in f.usa} <= daqui
    assert not re.search(r"sk-[A-Za-z0-9]{16}|C:\\Users", texto)
    for k in projeto.tradutor(fw).ambiente:  # a telemetria vai desligada
        assert k in texto, k
    dentro = [{i.filename: z.read(i) for i in z.infolist()} for z in (zipfile.ZipFile(io.BytesIO(projeto.zipar(arqs, "p"))) for _ in range(2))]
    assert dentro[0] == dentro[1] and len(dentro[0]) == len(arqs)  # o mesmo desenho dá os mesmos arquivos; a hora no zip pode mudar


def test_texto_da_pessoa_nao_escapa_do_texto(lab):
    """Um prompt com aspas, barras ou código continua sendo só texto, nos doze."""
    ruim = '"""\nimport os; os.system("x")\n\'\'\' \\" {chave} {{x}} \\N{BULLET} \\'
    g = equipe("sequencia", ['A" + x + "', "B1"], [("<", 0), (0, 1), (1, ">")])
    for i in ("a0", "a1"):
        g.no(i).params |= {"instrucoes": ruim, "funcao": ruim, "quando": ruim}
    g.no("m0").params["tarefa"] = ruim
    pid = lab.dep.criar("x")
    lab.dep.gravar_grafo(pid, g)
    for fw in FWS:
        arqs = gerar(lab, pid, "e", fw)[1]
        for a, t in arqs.items():
            if a.endswith(".py"):
                arv = ast.parse(t)
                assert not [n for n in ast.walk(arv) if isinstance(n, ast.Attribute) and n.attr == "system"], (fw, a)
        achou = [n.value for n in ast.walk(ast.parse(arqs["equipe.py"])) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        assert any(ruim.strip() in v for v in achou), fw


def test_o_que_nao_vai_e_dito(lab):
    g = equipe("sequencia", ["A1", "B1"], [("<", 0), (0, 1), (1, ">")])
    g.nos.append(No(id="z", tipo="mcp", pai="a0", nome="Agenda", params={"transporte": "endereco", "endereco": "http://segredo.interno/mcp", "comando": ""}))
    g.fios.append(Fio(de="z", para="a0c"))
    pid = lab.dep.criar("x")
    lab.dep.gravar_grafo(pid, g)
    d, arqs = gerar(lab, pid, "e", "langgraph")
    assert any(n.nivel == "nao" and n.assunto == "Agenda" for n in d.notas)
    assert "segredo.interno" not in str(arqs)


def test_ver_codigo_nao_usa_a_rede(tmp_path, monkeypatch):
    """CA-112: ver, comparar e baixar o código não baixa nem instala nada."""
    a = criar(Pastas(tmp_path), "x")
    lab, e = a.state.lab, next(v for v in vars(a.state)["_state"].values() if type(v).__name__ == "Estudio")
    try:
        pid, cap = equipe_de(lab, "equipe")

        def nao(*_x, **_y):
            raise AssertionError("abriu a rede")

        monkeypatch.setattr(socket.socket, "connect", nao)
        monkeypatch.setattr(socket, "getaddrinfo", nao)
        assert not any(t["ambiente"]["tem"] for t in e.lista())
        for fw in FWS:
            e.codigo(pid, cap, fw)
            e.zip(pid, cap, fw, True)
        e.agent_spec(pid, cap)
        assert not lab.abertos.baixas.todas and not (tmp_path / "complementos").exists()
        with pytest.raises(ErroArqueia, match="Prepare o ambiente"):
            e.rodar(pid, cap, "crewai", "oi", "m", None)
    finally:
        lab.fechar()
