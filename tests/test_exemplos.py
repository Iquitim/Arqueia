"""Todo exemplo abre, todos os blocos entregam resultado, e o que vai para fora prevê igual."""

import io
import json
import subprocess
import sys
import zipfile

import numpy as np
import pytest

from arqueia.exemplos import galeria
from arqueia.exportar.pacote import montar
from arqueia.familias.tabela import prever as pv


@pytest.mark.parametrize("qual", galeria.EXEMPLOS)
def test_exemplo_inteiro_funciona(lab, tmp_path, qual):
    pid = galeria.abrir(lab, qual)
    g = lab.grafo(pid)
    for c in g.nos:
        if c.bloco.familia:
            assert g.problemas(c.id) == [], c.rotulo
        if c.bloco.familia in ("texto", "tabela", "serie"):
            assert lab.dep.ler(pid)["usos"].get(c.id) == 1, f"{c.rotulo} sem modelo pronto"
            assert lab.modelos.versoes(pid, c.id)[0]["leitura"]["nivel"] >= (0 if qual == "previsoes" else 1), c.rotulo
    eventos = list(lab.fluxo.executar(pid, g))
    json.dumps(eventos, allow_nan=False)
    faltas = [e for e in eventos if "falta" in e]
    assert not faltas
    fim = {e["no"] for e in eventos if "linha" in e}
    assert fim == {n.id for n in g.nos if not n.pai}
    for c in g.nos:
        if c.bloco.familia in ("texto", "tabela", "serie"):
            exportado_roda_fora(lab, pid, c, tmp_path)
            break


def exportado_roda_fora(lab, pid, c, tmp_path):
    """Extrai o zip e usa em outro Python, sem a Arqueia no caminho."""
    m = lab.modelos.no_fluxo(pid, c.id)
    pasta = tmp_path / "fora"
    with zipfile.ZipFile(io.BytesIO(montar(m.ficha, lab.dep.pesos(pid, c.id, 1)))) as z:
        z.extractall(pasta)
    prog = pasta / ("escrever.py" if m.fam == "texto" else "usar.py")
    assert "arqueia" not in "".join(l for f in pasta.glob("*.py") for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(("import ", "from ")))
    args = {"texto": ["0"] if m.fam == "texto" and m.midia else ["Era uma vez"], "tabela": [], "serie": ["3"]}[m.fam]
    r = subprocess.run([sys.executable, "-X", "utf8", str(prog), *args], capture_output=True, text=True, encoding="utf-8", cwd=tmp_path, timeout=60)
    assert r.returncode == 0 and r.stdout.strip(), r.stderr
    if m.fam == "serie":
        np.testing.assert_allclose([float(x) for x in r.stdout.split()], m.modelo["frente"][:3], atol=1e-3)
    if m.fam == "tabela":
        casos = json.loads((pasta / "exemplo.json").read_text(encoding="utf-8"))
        assert r.stdout.split()[0] == str(pv.prever(m.modelo, m.estados, casos)[0][0])


def test_escrita_exportada_e_identica(lab, tmp_path):
    from arqueia.exportar import escrever as fora
    from arqueia.familias.texto.modelo import ModeloTexto

    r = np.random.default_rng(0)
    for pos, norma, ativ in (("aprendida", "antes", "gelu"), ("rotativa", "depois", "swiglu"), ("sem", "sem", "relu")):
        tipos = [("tokenizador", {}), ("embedding", {"d": 16, "posicao": pos}), ("atencao", {"cabecas": 2, "atalho": True, "norma": norma}), ("densa", {"expansao": 2, "ativacao": ativ, "atalho": False, "norma": norma}), ("vizinhanca", {"janela": 3, "atalho": True, "norma": norma}), ("norma", {}), ("proxima", {"divide": pos != "sem"})]
        ps = [{"id": f"p{i}", "tipo": t, "params": a, "de": [f"p{i - 1}"] if i else []} for i, (t, a) in enumerate(tipos)]
        m = ModeloTexto(ps, 30, 12, 3)
        ids = r.integers(1, 30, 9)
        np.testing.assert_allclose(fora.notas({"pecas": ps}, m.w, ids), m.ida(ids[None])[0], atol=2e-5)


def test_central_decide_de_verdade(lab):
    pid = galeria.abrir(lab, "central")
    g = lab.grafo(pid)
    s = {g.no(e["no"]).rotulo: e for e in lab.fluxo.executar(pid, g) if "linha" in e}
    esc = s["Entregar primeiro"]["corpo"]
    assert esc["otima"] and esc["usado"] <= 240 and esc["valor"] >= esc["simples"]
    assert s["Rota do dia"]["tabela"]["n"] == len(esc["quais"])
    a = s["Avisar clientes"]
    assert a["corpo"]["conferidos"] >= 0.9 * a["tabela"]["n"] > 0


def test_testar_metodos_poe_todos_na_mesma_prova(lab):
    pid = galeria.abrir(lab, "preco")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.nome == "Regressão")
    r = lab.modelos.testar_metodos(pid, g, cap)
    assert len(r) == 7 and sum(q["meu"] for q in r) == 1
    assert "Bayes só responde" in next(q["falta"] for q in r if q["tipo"] == "bayes")
    assert all("contra" in q for q in r if "erro" in q and not q["meu"])
