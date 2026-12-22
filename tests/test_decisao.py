"""Pesquisa operacional conferida por força bruta em casos pequenos."""

from itertools import permutations, product

import numpy as np
import pytest

from arqueia.decisao import otimizar as ot


@pytest.mark.parametrize("s", range(12))
def test_contra_forca_bruta(s):
    r = np.random.default_rng(s)
    v, c = r.uniform(0, 1, 10), r.integers(1, 30, 10).astype(float)
    sol = ot.escolher(v, c, 60)
    certo = max(sum(v[i] for i in range(10) if q[i]) for q in product((0, 1), repeat=10) if sum(c[i] for i in range(10) if q[i]) <= 60)
    assert sol.otima and sol.valor == pytest.approx(certo) and c[sol.quais].sum() <= 60 and sol.simples <= sol.valor + 1e-9
    t = r.integers(1, 20, 7).astype(float)
    dono, alta, rod, otima = ot.distribuir(t, 3)
    assert otima and alta == min(np.bincount(q, weights=t, minlength=3).max() for q in product(range(3), repeat=7)) and alta <= rod
    d = ot.distancias(r.uniform(0, 10, 7), r.uniform(0, 10, 7), False)
    o, dist, simples, otima = ot.rota(d)
    assert otima and sorted(o) == list(range(7)) and o[0] == 0
    assert dist == pytest.approx(min(ot._volta(d, [0, *p]) for p in permutations(range(1, 7))))


def test_rota_grande_e_graus():
    r = np.random.default_rng(1)
    d = ot.distancias(r.uniform(0, 10, 150), r.uniform(0, 10, 150), False)
    o, dist, simples, otima = ot.rota(d)
    assert sorted(o) == list(range(150)) and dist < simples / 3 and not otima
    sp_rio = ot.distancias(np.array([-46.63, -43.17]), np.array([-23.55, -22.91]), True)[0, 1]
    assert 350 < sp_rio < 370


def test_nada_cabe():
    assert ot.escolher(np.array([1.0]), np.array([10.0]), 5).quais == []


@pytest.mark.parametrize("s", range(10))
def test_limites_meta_e_pares_contra_forca_bruta(s):
    r = np.random.default_rng(100 + s)
    n, v, c, g = 9, r.integers(1, 20, 9).astype(float), r.integers(1, 30, 9).astype(float), r.integers(0, 3, 9).astype(str)
    todos = [np.nonzero(q)[0] for q in product((0, 1), repeat=n)]
    regra = [i for i in todos if len(i) <= 4 and all((g[i] == k).sum() <= 2 for k in set(g))]
    sol = ot.escolher(v, c, 60, 4, g, 2)
    assert any(set(sol.quais) == set(i) for i in regra) and sol.valor == pytest.approx(max(v[i].sum() for i in regra if c[i].sum() <= 60))
    bons = [i for i in regra if v[i].sum() >= 30]
    cob = ot.cobrir(v, c, 30, 4, g, 2)
    if not bons:
        assert cob is None
    else:
        assert cob.custo == pytest.approx(min(c[i].sum() for i in bons)) and v[cob.quais].sum() >= 30 and (cob.simples is None or cob.simples >= cob.custo - 1e-9)
    nota = r.uniform(0, 10, (5, 5))
    a, b = np.repeat(np.arange(5), 5).astype(str), np.tile(np.arange(5), 5).astype(str)
    for maior in (True, False):
        somas = [sum(nota[i, p[i]] for i in range(5)) for p in permutations(range(5))]
        p = ot.pares(a, b, nota.ravel(), maior)
        assert len(p.quais) == 5 and p.valor == pytest.approx(max(somas) if maior else min(somas))


def test_meta_impossivel():
    assert ot.cobrir(np.array([1.0, 2.0]), np.array([1.0, 1.0]), 10) is None
