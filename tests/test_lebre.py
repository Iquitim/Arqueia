"""A LEBRE: é a do pacote publicado, só olha o passado, e funciona igual fora da Arqueia."""

import io
import subprocess
import sys
import zipfile

import numpy as np
import pytest
from lebre import Lebre

from arqueia.dominio.blocos import BLOCOS, FAMILIAS_DE_METODOS, METODOS_SERIE, METODOS_TABELA
from arqueia.exemplos import dados
from arqueia.exportar.pacote import montar
from arqueia.familias.serie import adaptativa, modelo
from arqueia.servico.modelos import achatar

LOJA = dados.loja(420)
FONTE = {"valor": "vendas", "data": "dia"}


def pecas(*tipos, **p):
    ps = ["historico", *tipos, "prever"]
    return [{"id": f"p{i}", "tipo": t, "params": {**BLOCOS[t].params, **(p if t == "lebre" else {})}, "de": [f"p{i - 1}"] if i else []} for i, t in enumerate(ps)]


@pytest.fixture(scope="module")
def feito():
    return modelo.treinar(LOJA, FONTE, pecas("lebre"), {"horizonte": 5})


def test_e_a_do_pacote(feito):
    y, xs = LOJA.col["vendas"], np.column_stack([LOJA.col[c] for c in ("procura", "anúncios", "dólar")])
    m, prev = Lebre(3, season=7), []
    for t in range(len(y)):
        f = m.predict(xs[max(0, t - 1)])  # a coluna entra com o valor do período anterior
        prev.append(f.value if np.isfinite(f.value) else y[max(0, t - 1)])
        m.observe(float(y[t]))
    np.testing.assert_allclose(feito.modelo["prev"], prev, rtol=1e-12)
    assert feito.modelo["frente"][0] == pytest.approx(m.predict(xs[-1]).value, rel=1e-12)
    c = modelo.conta(feito.modelo, feito.estados, "p1")
    assert c["lebre"]["colunas"] == ["procura", "anúncios", "dólar"] and c["sai"] == pytest.approx(feito.modelo["frente"][0], abs=1e-3)


def test_nao_ve_o_futuro_das_colunas():
    y, xs = LOJA.col["vendas"], LOJA.col["procura"][:, None].copy()
    a = adaptativa.correr(y, xs, 7).prev
    xs2 = xs.copy()
    xs2[200:] += 1e3
    b = adaptativa.correr(y, xs2, 7).prev
    np.testing.assert_array_equal(a[:201], b[:201])
    assert a[201:] != b[201:]


def test_continuar_da_no_mesmo_que_recomecar():
    y, xs = LOJA.col["vendas"], np.zeros((1, 1))
    adaptativa._guardadas.clear()
    adaptativa.correr(y[:300], xs, 7)
    seguido = adaptativa.correr(y, xs, 7)
    adaptativa._guardadas.clear()
    inteiro = adaptativa.correr(y, xs, 7)
    np.testing.assert_array_equal(seguido.prev, inteiro.prev)
    assert seguido.modelo.structure == inteiro.modelo.structure


def test_colunas_de_fora_e_buracos():
    t = dados.loja(60)
    t.col["procura"][[0, 1, 30]] = np.nan
    _, _, _, x = modelo._extrair(t, FONTE)
    v = x["valores"][:, 0]
    assert np.isfinite(v).all() and v[0] == v[2] and v[30] == v[29]
    nomes, xs = adaptativa.entradas(x, ["procura", "dólar"])
    assert nomes == ["anúncios"] and xs.shape == (60, 1)
    assert adaptativa.entradas(x, ["procura", "dólar", "anúncios"])[0] == []


def test_exportada_da_o_mesmo(feito, tmp_path):
    ficha = {"familia": "serie", "nome": "Vendas", "modelo": feito.modelo, "medidas": feito.medidas, "leitura": {"placar": "erra pouco"}}
    with zipfile.ZipFile(io.BytesIO(montar(ficha, {**achatar(feito.estados), "erros": feito.erros}))) as z:
        z.extractall(tmp_path)
    assert "lebre==" in (tmp_path / "LEIA-ME.txt").read_text(encoding="utf-8")
    # -P e a pasta de fora garantem que ele não usa nada da Arqueia.
    fora = "import sys, runpy; sys.modules['arqueia'] = None; sys.path.insert(0, '.'); sys.argv = ['usar.py', '5']; runpy.run_path('usar.py', run_name='__main__')"
    r = subprocess.run([sys.executable, "-c", fora], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    np.testing.assert_allclose([float(q) for q in r.stdout.split()], feito.modelo["frente"], atol=1e-3)


def test_toda_opcao_esta_na_lista():
    for fam, ms in (("tabela", METODOS_TABELA), ("serie", METODOS_SERIE)):
        assert sorted(t for _, l in FAMILIAS_DE_METODOS[fam] for t in l) == sorted(ms)
