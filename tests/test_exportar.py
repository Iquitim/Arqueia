"""Os pacotes de Usar fora, rodados como a pessoa rodaria: em outra pasta e em outro processo (RF-1015, 1016, 1031 a 1033)."""

import io
import json
import os
import subprocess
import sys
import zipfile

import pytest

from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.familias.tabela import prever as pv
from arqueia.servico import levar


def ficha(lab, qual, tipo, nome=None):
    pid = galeria.abrir(lab, qual)
    n = next(q for q in lab.grafo(pid).nos if q.tipo == tipo and not q.pai and nome in (None, q.nome))
    v = lab.dep.ler(pid)["usos"][n.id]
    return pid, n.id, lab.modelos.ficha(pid, n.id, v), lab.dep.pesos(pid, n.id, v)


def abrir(dado, onde):
    with zipfile.ZipFile(io.BytesIO(dado)) as z:
        assert not [n for n in z.namelist() if n.endswith((".pkl", ".pt", ".joblib"))]  # RF-1033
        z.extractall(onde)
    return onde


def rodar(onde, codigo):
    """Sem enxergar o código da Arqueia: o pacote tem que se bastar."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"PYTHONUTF8": "1"}
    (onde / "teste_de_uso.py").write_text("import sys\nsys.modules['arqueia'] = None\n" + codigo, encoding="utf-8")
    r = subprocess.run([sys.executable, "teste_de_uso.py"], cwd=onde, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout


@pytest.mark.parametrize("formato", ["python", "onnx"])
def test_tabela_responde_igual_fora(lab, tmp_path, formato):
    pid, no, f, w = ficha(lab, "metodos", "cap_tabela", "Floresta")
    p = abrir(levar.montar(f, w, "", formato, tmp_path), tmp_path / "p")
    m = lab.modelos.no_fluxo(pid, no)
    if formato == "python":
        casos = [{q["coluna"]: q["meio"] if q["tipo"] == "numero" else q["valores"][i % len(q["valores"])] for q in m.modelo["preparo"]} for i in range(5)]
        s = rodar(p, f"import json\nfrom usar import responder\nprint(json.dumps(responder({casos!r})))")
        assert [r["resposta"] for r in json.loads(s)] == list(pv.prever(m.modelo, m.estados, casos)[0])
    else:
        ex = levar.destinos(f)["programa"]["trechos"]
        assert set(ex) == {"Python", "JavaScript"} and rodar(p, ex["Python"]).strip()


@pytest.mark.parametrize("qual,tipo", [("licao", "cap_texto"), ("clientes", "cap_texto"), ("desenhos", "cap_texto"), ("previsoes", "cap_serie"), ("preco", "cap_tabela")])
def test_o_trecho_da_tela_roda(lab, tmp_path, qual, tipo):
    """O que a tela manda copiar é exatamente o que roda aqui."""
    _, _, f, w = ficha(lab, qual, tipo)
    p = abrir(levar.montar(f, w, "", "python", tmp_path), tmp_path / "p")
    assert rodar(p, levar.destinos(f)["python"]["trechos"]["Python"]).strip()


def test_a_ficha_diz_o_que_e_como_foi_medido_e_os_limites(lab, tmp_path):
    _, _, f, w = ficha(lab, "metodos", "cap_tabela", "Vizinhos")
    p = abrir(levar.montar(f, w, "", "onnx", tmp_path), tmp_path / "p")
    t, leia = (p / "FICHA.md").read_text(encoding="utf-8"), (p / "LEIA-ME.txt").read_text(encoding="utf-8")
    assert f["leitura"]["placar"].lower() in t.lower() and "## Limites" in t and "iguais" in t and "FICHA.md" in leia
    d = levar.destinos(f)
    assert d["aviso"] and d["aviso"].split(".")[0] in t  # vizinhos leva as linhas do treino (RF-1032)
    assert not levar.destinos(ficha(lab, "preco", "cap_tabela", "Regressão")[2])["aviso"]


def test_destino_que_nao_serve_diz_por_que(lab, tmp_path):
    _, _, f, w = ficha(lab, "previsoes", "cap_serie")
    d = levar.destinos(f)
    assert not d["programa"]["serve"] and d["programa"]["porque"] and not d["ollama"]["serve"] and d["python"]["serve"]
    for formato, diz in (("onnx", "serviço local"), ("ollama", "escrevem textos"), ("pickle", "não conhece")):
        with pytest.raises(ErroArqueia, match=diz):
            levar.montar(f, w, "", formato, tmp_path)
    d = levar.destinos(ficha(lab, "licao", "cap_texto")[2])
    assert d["programa"]["serve"] and (d["ollama"]["serve"] or (d["ollama"]["porque"] and d["ollama"]["conserto"]))
