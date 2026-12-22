"""Séries: nenhum método vê o futuro, a conta fecha e o ciclo é aprendido."""

from datetime import date, timedelta

import numpy as np
import pytest

from arqueia.dominio.blocos import BLOCOS, METODOS_SERIE
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.serie import modelo

r = np.random.default_rng(1)
N = 150
Y = 200 + 0.3 * np.arange(N) + np.tile([-20, -8, 2, 6, 12, 30, -22], N)[:N] + r.normal(0, 4, N)
DIAS = np.array([(date(2026, 1, 1) + timedelta(i)).isoformat() for i in range(N)])


def tab(y=Y, dias=DIAS):
    return Tabela(["dia", "qtd"], {"dia": "data", "qtd": "numero"}, {"dia": dias, "qtd": y.copy()})


def pecas(*tipos):
    ps = ["historico", *tipos, "prever"]
    return [{"id": f"p{i}", "tipo": t, "params": dict(BLOCOS[t].params), "de": [f"p{i - 1}"] if i else []} for i, t in enumerate(ps)]


@pytest.mark.parametrize("tipo", METODOS_SERIE)
def test_nao_ve_o_futuro_e_a_conta_fecha(tipo):
    ps = pecas("ciclo", tipo)
    res = modelo.treinar(tab(), {}, ps, {"horizonte": 5})
    y2 = Y.copy()
    y2[100:] += 500
    a, b = (modelo._rodar(ps, y, res.estados)["p3"]["prev"] for y in (Y, y2))
    np.testing.assert_allclose(a[:101], b[:101])
    c = modelo.conta(res.modelo, res.estados, "p2")
    k = c["conta"]
    pura = {
        "ultimo": lambda: k["ultimo"], "semana": lambda: k["valor"], "media": lambda: np.mean(k["valores"]), "suave": lambda: k["nivel"] + k["velocidade"] * k["erro"],
        "tendencia": lambda: k["nivel"] + k["direcao"], "autorreg": lambda: np.dot(k["w"], k["x"]) + k["b"], "floresta_serie": lambda: np.mean(k["votos"]), "provas": lambda: k["nivel"],
        "holtwinters": lambda: k["nivel"] + k["direcao"] + k["parte"], "arima": lambda: k["base"] + k["c"] + np.dot(k["w"], k["x"]) + np.dot(k["t"], k["erros"]), "boosting_serie": lambda: k["inicio"] + sum(k["somas"]), "lebre": lambda: k["sai"],
    }[tipo]()
    assert pura == pytest.approx(c["sai"], abs=1e-3) and c["sai"] + c["ciclo"] == pytest.approx(res.modelo["frente"][0], abs=1e-3)
    assert len(res.modelo["frente"]) == 5 and res.modelo["nomes_frente"][0] == "2026-05-31"


def test_ciclo_ajuda():
    com, sem = (modelo.treinar(tab(), {}, pecas(*q), {"horizonte": 7}).medidas for q in (("ciclo", "suave"), ("suave",)))
    assert com["erro"] < 0.5 * sem["erro"] and com["erro"] < com["basico"]


def test_datas_repetidas_somam_e_curta_explica():
    t = tab(np.concatenate([Y, Y]), np.concatenate([DIAS, DIAS]))
    y, nomes, av = modelo.extrair(t, {})
    assert len(y) == N and y[0] == pytest.approx(2 * Y[0]) and av
    with pytest.raises(ErroArqueia, match="24"):
        modelo.extrair(tab(Y[:10], DIAS[:10]), {})
