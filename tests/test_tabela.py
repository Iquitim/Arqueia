"""Tabelas: leitura, métodos no formato próprio e contas que refazem a previsão."""

import numpy as np
import pytest
from sklearn import ensemble, naive_bayes, tree

from arqueia.dominio.tabela import Tabela, importar, ler_numero
from arqueia.erros import ErroArqueia
from arqueia.familias.tabela import explicar, metodos, modelo
from arqueia.familias.tabela import prever as pv

r = np.random.default_rng(3)
N = 500
KM, IT, REG = r.uniform(0, 100, N), r.integers(1, 13, N).astype(float), r.choice(["Sul", "Norte", "Leste"], N)
SIM = (KM + 4 * IT + 10 * (REG == "Norte") + r.normal(0, 8, N)) > 80
CL3 = np.where(KM < 30, "perto", np.where(KM < 70, "médio", "longe"))
FRETE = 5 + 0.4 * KM + 2 * IT + 6 * (REG == "Norte") + r.normal(0, 1, N)


def tab(alvo):
    y = {"sim": np.where(SIM, "sim", "não"), "tres": CL3, "frete": FRETE}[alvo]
    return Tabela(["pedido", "km", "itens", "região", "alvo"], {"pedido": "numero", "km": "numero", "itens": "numero", "região": "tipo", "alvo": "numero" if alvo == "frete" else "tipo"}, {"pedido": np.arange(N) + 1.0, "km": KM.copy(), "itens": IT.copy(), "região": REG.copy(), "alvo": y})


def pecas(tipo, **kw):
    from arqueia.dominio.blocos import BLOCOS

    ps = [("c", "colunas"), ("e", "escala"), ("m", tipo), ("d", "decisao")]
    return [{"id": i, "tipo": t, "params": {**BLOCOS[t].params, **(kw if i == "m" else {})}, "de": [ps[k - 1][0]] if k else []} for k, (i, t) in enumerate(ps)]


@pytest.mark.parametrize("tipo", list(metodos.ENSINAR))
@pytest.mark.parametrize("alvo", ["sim", "tres", "frete"])
def test_metodo_aprende_e_a_conta_fecha(tipo, alvo):
    if tipo == "bayes" and alvo == "frete":
        with pytest.raises(ErroArqueia):
            modelo.treinar(tab(alvo), pecas(tipo), {})
        return
    res = modelo.treinar(tab(alvo), pecas(tipo), {})
    m = res.medidas
    assert (m["erro"] < 0.7 * m["basico"]) if alvo == "frete" else (m["acerto"] > m["basico"] + 5)
    assert any("pedido" in a for a in m["avisos"])
    caso = {"km": 72, "itens": 9, "região": "Norte"}
    c = explicar.conta(res.modelo, res.estados, caso, "m")
    s = explicar.prever_caso(res.modelo, res.estados, caso)
    alvo_m = s["chances"] or [s["resposta"]]
    np.testing.assert_allclose(c["sai"], alvo_m, atol=1e-3, rtol=1e-3)

    def sig(z):
        return 1 / (1 + np.exp(-z))

    if tipo in ("arvore", "floresta"):
        np.testing.assert_allclose(np.mean(c["votos"], 0), alvo_m, atol=1e-3)
    elif tipo in ("linear", "boosting", "rede"):
        z = np.array({"linear": c.get("z"), "boosting": (c.get("soma") or [0])[-1], "rede": (c.get("camadas") or [0])[-1]}[tipo])
        if tipo == "linear":
            d = explicar.desenho(res.modelo, res.estados, "m")
            np.testing.assert_allclose(np.array(c["parcelas"]).sum(0) + d["b"], z, atol=1e-2)
        conta = z * c.get("desvio_y", 1) + c.get("media_y", 0) if alvo == "frete" else [1 - sig(z[0]), sig(z[0])] if len(z) == 1 else np.exp(z) / np.exp(z).sum()
        np.testing.assert_allclose(conta, alvo_m, atol=2e-2)
    elif tipo == "vizinhos":
        assert len(c["perto"]) == 9 and c["perto"][0]["distancia"] <= c["raio"]
        if alvo != "frete":
            assert np.mean([v["resposta"] == res.modelo["classes"][0] for v in c["perto"]]) == pytest.approx(alvo_m[0], abs=1e-3)
    elif tipo == "bayes":
        n = np.array(c["notas"])
        np.testing.assert_allclose(np.array(c["prior"]) + np.array(c["partes"]).sum(1), n, atol=1e-2)
    assert explicar.desenho(res.modelo, res.estados, "m")["tipo"] == tipo
    assert len(explicar.mapa(res.modelo, res.estados, "km", "região", caso)["z"]) == 36 * 3


def test_formato_proprio_igual_ao_scikit_learn():
    x = np.column_stack([KM, IT])
    y = SIM.astype(int)
    t3 = np.unique(CL3, return_inverse=True)[1]
    p = {"prof": 4, "folha": 5, "arvores": 9, "rodadas": 20, "passo": 10}
    casos = [
        ("arvore", tree.DecisionTreeClassifier(max_depth=4, min_samples_leaf=5, random_state=7), y),
        ("floresta", ensemble.RandomForestClassifier(9, max_depth=4, min_samples_leaf=2, random_state=7), t3),
        ("boosting", ensemble.GradientBoostingClassifier(n_estimators=20, max_depth=4, random_state=7), y),
        ("boosting", ensemble.GradientBoostingClassifier(n_estimators=20, max_depth=4, random_state=7), t3),
        ("bayes", naive_bayes.GaussianNB(var_smoothing=1e-4), t3),
    ]
    for tipo, ref, alvo in casos:
        e = metodos.ENSINAR[tipo](p, x, alvo, True)
        np.testing.assert_allclose(pv.metodo(tipo, e, x, "classificar", alvo.max() + 1), ref.fit(x, alvo).predict_proba(x), atol=1e-6)


def test_tabela_brasileira():
    t = importar("v.csv", "Produto;Preço;Dia;Vendeu\nPão;1.234,50;01/02/2026;sim\nCafé;R$ 7,00;02/02/2026;não\nBolo;;03/02/2026;sim\n".encode("cp1252"))
    assert t.tipos == {"Produto": "tipo", "Preço": "numero", "Dia": "data", "Vendeu": "tipo"}
    assert t.col["Preço"][0] == 1234.5 and np.isnan(t.col["Preço"][2]) and t.col["Dia"][0] == "2026-02-01"
    assert ler_numero("12%") == pytest.approx(0.12) and ler_numero("1.000.000") == 1e6 and ler_numero("abc") is None
    assert "1234,5" in t.para_csv()


def test_disco(tmp_path):
    t = tab("sim")
    t.gravar(tmp_path / "t.npz")
    u = Tabela.ler(tmp_path / "t.npz")
    assert u.tipos == t.tipos and u.linha(3) == t.linha(3)


def test_erros_explicam():
    with pytest.raises(ErroArqueia, match="20"):
        modelo.treinar(tab("sim").pegar(np.arange(10)), pecas("arvore"), {})
    with pytest.raises(ErroArqueia, match="não tem mais"):
        modelo.treinar(tab("sim"), pecas("arvore"), {"alvo": "x"})
