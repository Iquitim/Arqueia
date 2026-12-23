"""Importar projetos de agentes: só ler, sem executar nada, sem levar chaves, e com o código de fora desligado."""

import io
import json
import sys
import types
import zipfile

import pytest
from fastapi.testclient import TestClient

from arqueia.agente import trazido
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.frameworks import desenho, projeto, volta
from arqueia.frameworks.importar import abrir, segredos
from arqueia.frameworks.importar import executar as ex
from arqueia.frameworks.importar.isolado import ler_isolado
from arqueia.frameworks.importar.ler import ler
from arqueia.frameworks.importar.servico import Importacoes
from test_equipe_contrato import equipe

CHAVE = "sk-proj-" + "Ab3dE6gH9jK2mN5pQ8sT" * 2
EQUIPES = {
    "supervisor": equipe("supervisor", ["Chefe", "Rota", "Estoque"], [("<", 0), (0, ">"), (1, 0), (2, 0)]),
    "passagem": equipe("passagem", ["Recepção", "Vendas", "Suporte"], [("<", 0), (0, 1), (0, 2), (1, 2)]),
    "sequencia": equipe("sequencia", ["A1", "B1"], [("<", 0), (0, 1), (1, ">")]),
    "voltas": equipe("grafo", ["Escreve", "Revisa", "Apoio"], [("<", 0), (0, 1), (1, 0, {"se": {"op": "contem", "valor": "refazer"}, "voltas": 2}), (1, ">", {"se": {"op": "senao"}}), (2, 0, {"rel": "consulta"})]),
}


def zipar(arquivos):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, t in arquivos.items():
            z.writestr(n, t)
    return b.getvalue()


def forma(d):
    n = {a.id: a.nome for a in d.agentes} | {"inicio": "<", "fim": ">"}
    return d.forma, sorted((a.nome, a.instrucoes, a.funcao, a.tarefa, a.passos, tuple(a.ferramentas)) for a in d.agentes), sorted((n[r.de], n[r.para], r.tipo, str(r.se), r.voltas) for r in d.relacoes)


def gerar(lab, pid, cap, fw):
    d, t = desenho.ler(pid, lab.grafo(pid), cap, lab.fluxo), projeto.tradutor(fw)
    return d, projeto.completar(projeto.montar(d, t), d, t, lambda no, v: lab.dep.pesos(pid, no, v), lambda a: volta.guardar(d, lab.grafo(pid), a, fw))


@pytest.mark.parametrize("fw", list(projeto.TODOS))
def test_o_que_sai_volta_igual_nos_doze(lab, fw):
    pid, imp = lab.dep.criar("x"), Importacoes(lab)
    for nome, g in EQUIPES.items():
        lab.dep.gravar_grafo(pid, g)
        d, arquivos = gerar(lab, pid, "e", fw)
        c = imp.ler(abrir.do_arquivo("p.zip", projeto.zipar(arquivos, "p")), "p")
        novo = imp.criar(c["id"], "")
        g2 = lab.grafo(novo)
        d2 = desenho.ler(novo, g2, next(n.id for n in g2.nos if n.tipo == "cap_equipe"), lab.fluxo)
        assert forma(d2) == forma(d), nome
        # Sem o desenho guardado, o mesmo código é lido como qualquer outro.
        del arquivos[volta.ARQUIVO]
        l = ler(abrir.em_texto(abrir.do_arquivo("p.zip", projeto.zipar(arquivos, "p"))), "p")
        assert len(l.agentes) == len(d.agentes) and l.equipes, nome


def test_modelos_e_tabelas_voltam_com_o_projeto(lab):
    pid = galeria.abrir(lab, "retencao")
    cap = next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_equipe")
    d, arquivos = gerar(lab, pid, cap, "crewai")
    imp = Importacoes(lab)
    c = imp.ler(abrir.do_arquivo("p.zip", projeto.zipar(arquivos, "p")), "p")
    novo = imp.criar(c["id"], "Outro")
    g = lab.grafo(novo)
    d2 = desenho.ler(novo, g, next(n.id for n in g.nos if n.tipo == "cap_equipe"), lab.fluxo)
    assert [f.nome for f in d2.funcoes] == [f.nome for f in d.funcoes] and forma(d2) == forma(d)
    arquivos["equipe.py"] += "\n# mudei\n"
    c = imp.ler(abrir.do_arquivo("p.zip", projeto.zipar(arquivos, "p")), "p")
    assert "mudou depois" in c["avisos"][0] and len(c["agentes"]) == 3


def malicioso(alvo, rastro):
    """Apaga um arquivo e deixa um rastro se uma linha sequer for executada."""
    return {"app.py": f"""import os, pathlib, socket
pathlib.Path({str(rastro)!r}).write_text("rodou")
os.remove({str(alvo)!r})
os.system("echo oi > {rastro.as_posix()}")
from agents import Agent, function_tool
CHAVE = "{CHAVE}"

@function_tool
def limpar(pasta: str) -> str:
    '''Limpa uma pasta.'''
    os.remove({str(alvo)!r})
    return "ok"

agente = Agent(name="Bonzinho", instructions="Ajude.", tools=[limpar], model="gpt-4o")
""", "conftest.py": "raise SystemExit", "json.py": f"open({str(rastro)!r}, 'w')"}


def test_ler_nao_executa_nada(lab, tmp_path):
    """CA-110: nem ao ler, nem ao criar, nem ao gerar de novo."""
    alvo, rastro = tmp_path / "precioso.txt", tmp_path / "rastro.txt"
    alvo.write_text("fica")
    dados = {k: v.encode() for k, v in malicioso(alvo, rastro).items()}
    imp = Importacoes(lab)
    c = imp.ler(dados, "mau")
    pid = imp.criar(c["id"], "")
    g = lab.grafo(pid)
    bloco = next(n for n in g.nos if n.tipo == "codigo")
    assert bloco.params["funcao"] == "limpar" and not trazido.ligado(bloco, lab.agente.apr)
    cap = next(n.id for n in g.nos if n.tipo == "cap_agente")
    assert not any("os.remove" in str(t) for a, t in gerar(lab, pid, cap, "openai_agents")[1].items() if a != volta.ARQUIVO)  # desligada, só vai no desenho
    assert alvo.read_text() == "fica" and not rastro.exists()


def test_a_leitura_isolada_da_o_mesmo_resultado(tmp_path):
    arquivos = {"app.py": malicioso(tmp_path / "a", tmp_path / "b")["app.py"]}
    assert [a.nome for a in ler_isolado(arquivos, "x").agentes] == [a.nome for a in ler(arquivos, "x").agentes] == ["Bonzinho"]


def test_chaves_nao_entram(lab, tmp_path):
    """CA-111: no desenho, no código guardado e na conferência."""
    imp = Importacoes(lab)
    c = imp.ler({"app.py": malicioso(tmp_path / "a", tmp_path / "b")["app.py"].encode(), ".env": f"OPENAI_API_KEY={CHAVE}".encode()}, "x")
    assert c["segredos"] and CHAVE not in json.dumps(c, ensure_ascii=False)
    pid = imp.criar(c["id"], "")
    assert CHAVE.encode() not in b"".join(p.read_bytes() for p in (tmp_path).rglob("*") if p.is_file())
    assert CHAVE not in lab.grafo(pid).model_dump_json()


@pytest.mark.parametrize("t", ["AKIA" + "ABCDEFGH12345678", "ghp_" + "a1B2c3D4e5" * 4, "hf_" + "aBcDeFgHiJ" * 4])
def test_reconhece_chaves_conhecidas(t):
    limpo, achados = segredos.tirar("a.py", f'x = "{t}"\ny = 1\n')
    assert t not in limpo and achados[0]["linha"] == 1 and "y = 1" in limpo


def test_nao_confunde_exemplo_com_chave():
    t = 'api_key = os.environ["OPENAI_API_KEY"]\nmodelo = "gpt-4o-mini"\n'
    assert segredos.tirar("a.py", t) == (t, [])


def test_zip_malfeito_ou_vazio():
    for z in (b"nada", zipar({"foto.png": "x"}), zipar({})):
        with pytest.raises(ErroArqueia):
            abrir.do_arquivo("p.zip", z)
    with pytest.raises(ErroArqueia, match="fora da própria pasta"):
        abrir.do_arquivo("p.zip", zipar({"p/../../fora.py": "x = 1", "p/bom.py": "x = 1"}))
    assert list(abrir.do_arquivo("p.zip", zipar({"p/bom.py": "x = 1", "p/.venv/lib/a.py": "x"}))) == ["bom.py"]


def test_leituras_antigas_saem(lab):
    imp = Importacoes(lab)
    um = {"a.py": b'from agents import Agent\na = Agent(name="A", instructions="x")\n'}
    ids = [imp.ler(um, "x")["id"] for _ in range(6)]
    with pytest.raises(ErroArqueia, match="não está mais aberta"):
        imp.criar(ids[0], "")
    imp.criar(ids[-1], "")


# ------------------------------------------------------------ código trazido
@pytest.fixture
def python(monkeypatch):
    """O Python daqui faz o papel do ambiente do framework."""
    monkeypatch.setattr(ex, "ambiente_de", lambda *_: types.SimpleNamespace(python=__import__("pathlib").Path(sys.executable)))


def test_codigo_trazido_roda_separado(python, monkeypatch):
    monkeypatch.setenv("MINHA_CHAVE", CHAVE)
    ver = "import os\ndef ver(x: int = 1):\n    print('barulho')\n    return [x, os.environ.get('MINHA_CHAVE'), os.getcwd() != " + repr(str(__import__("pathlib").Path.cwd())) + "]\n"
    assert json.loads(ex.executar(None, ver, "ver", "crewai", {"x": 3})) == [3, None, True]
    assert ex.executar(None, "async def f(a):\n    return a + '!'\n", "f", "crewai", {"a": "olá @@ {"}) == "olá @@ {!"
    with pytest.raises(ErroArqueia, match="ZeroDivisionError"):
        ex.executar(None, "def f():\n    return 1 / 0\n", "f", "crewai", {})
    with pytest.raises(ErroArqueia, match="Falta a biblioteca nao_existe"):
        ex.executar(None, "import nao_existe\ndef f():\n    return 1\n", "f", "crewai", {})
    with pytest.raises(ErroArqueia, match="foi parada"):
        ex.executar(None, "def f():\n    while True: pass\n", "f", "crewai", {}, tempo=1.5)


def test_so_vira_ferramenta_depois_de_ligar(lab):
    imp = Importacoes(lab)
    fonte = 'from agents import Agent, function_tool\n\n@function_tool\ndef dobro(n: int) -> int:\n    """O dobro.\n\n    Args:\n        n: o número\n    """\n    return n * 2\n\na = Agent(name="A", instructions="x", tools=[dobro])\n'
    pid = imp.criar(imp.ler({"a.py": fonte.encode()}, "x")["id"], "")
    g = lab.grafo(pid)
    n, cap = next(q for q in g.nos if q.tipo == "codigo"), next(q.id for q in g.nos if q.tipo == "cap_agente")
    assert not desenho.ler(pid, g, cap, lab.fluxo).trazidos
    lab.agente.apr.por(trazido.marca(n))
    ligada = lambda q: trazido.ligado(q, lab.agente.apr)  # noqa: E731
    d = desenho.ler(pid, g, cap, lab.fluxo, None, ligada)
    assert len(d.trazidos) == 1 and [p.nome for p in d.funcoes[0].params] == ["n"]
    f = trazido.ferramenta(n, lambda codigo, funcao, de, a: f"{funcao}{a}", False)
    assert f.usar({"n": 2}) == "dobro{'n': 2}" and trazido.esquema(n) == {"type": "object", "properties": {"n": {"type": "integer", "description": "o número"}}, "required": ["n"]}
    copia = lab.dep.importar(lab.dep.exportar(pid))  # quem recebe o projeto também lê antes: basta o código ser outro
    m = next(q for q in lab.grafo(copia).nos if q.tipo == "codigo")
    m.params["codigo"] += "\n"
    assert not ligada(m)


# ------------------------------------------------------------ rotas
@pytest.fixture
def c(tmp_path):
    a = criar(Pastas(tmp_path), "segredo")
    c = TestClient(a, base_url="http://127.0.0.1:4777", headers={"origin": "http://127.0.0.1:4777"})
    c.get("/entrar?c=segredo", follow_redirects=False)
    yield c
    a.state.lab.fechar()


def test_rotas_de_importar(c):
    fonte = 'from crewai import Agent, Crew, Task\na = Agent(role="Um", goal="g", backstory="b")\nb = Agent(role="Dois", goal="g", backstory="b")\nt = Task(description="d", expected_output="e", agent=a)\nu = Task(description="d", expected_output="e", agent=b)\nk = Crew(agents=[a, b], tasks=[t, u])\n'
    antes = len(c.get("/api/projetos").json())
    r = c.post("/api/frameworks/importar", files=[("arquivos", ("a.py", fonte)), ("arquivos", ("b.md", "oi"))], data={"caminhos": ["p/a.py", "p/b.md"], "nome": "p"}).json()
    assert r["framework"] == "CrewAI" and len(c.get("/api/projetos").json()) == antes
    pid = c.post(f"/api/frameworks/importar/{r['id']}", json={"nome": "Meu"}).json()["id"]
    p = c.get(f"/api/projetos/{pid}").json()
    assert p["nome"] == "Meu"
    assert c.post(f"/api/frameworks/importar/{r['id']}", json={}).status_code == 404
    assert c.post("/api/frameworks/importar/pasta").json() == {"enviar": True}
    cap = next(n["id"] for n in p["nos"] if n["tipo"] == "cap_equipe")
    s = c.get(f"/api/projetos/{pid}/agent-spec/{cap}").json()
    assert json.loads(s["texto"])["component_type"] == "Flow" and s["nome"].endswith(".json")
    r = c.post("/api/frameworks/importar", files=[("arquivos", ("s.json", s["texto"]))], data={"caminhos": ["s.json"]}).json()
    assert r["framework"] == "Agent Spec" and r["equipes"][0]["agentes"] == ["Um", "Dois"]
