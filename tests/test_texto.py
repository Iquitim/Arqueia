"""Peças de texto: gradiente conferido por diferença numérica, aprendizado e retomada."""

import numpy as np
import pytest

from arqueia.familias.texto import camadas, treino
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.pedacos import Dicionario


def receita(d=8, posicao="aprendida", norma="antes", ativacao="gelu", divide=True, extra=()):
    ps = [("tk", "tokenizador", {}), ("em", "embedding", {"d": d, "posicao": posicao}), ("at", "atencao", {"cabecas": 2, "atalho": True, "norma": norma}),
          ("de", "densa", {"expansao": 2, "ativacao": ativacao, "atalho": True, "norma": norma}), *extra, ("no", "norma", {}), ("fi", "proxima", {"divide": divide})]
    return [{"id": i, "tipo": t, "params": p, "de": [ps[k - 1][0]] if k else []} for k, (i, t, p) in enumerate(ps)]


@pytest.mark.parametrize("kw", [
    {}, {"posicao": "rotativa"}, {"posicao": "sem", "norma": "depois"}, {"norma": "sem", "ativacao": "relu"}, {"ativacao": "swiglu", "divide": False},
    {"extra": (("vz", "vizinhanca", {"janela": 3, "atalho": True, "norma": "antes"}),)}, {"extra": (("vz", "vizinhanca", {"janela": 2, "atalho": False, "norma": "sem"}),)},
])
def test_gradiente(kw, monkeypatch):
    for mod in (camadas,):
        monkeypatch.setattr(mod, "F", np.float64)
    m = ModeloTexto(receita(**kw), 11, 6)
    for k in m.w:
        m.w[k] = m.w[k].astype(np.float64)
    r = np.random.default_rng(0)
    x, y = r.integers(0, 11, (2, 6)), r.integers(0, 11, (2, 6))
    y[0, 0] = -1
    m.aprender(x, y)
    g = {k: v.copy() for k, v in m.g.items()}
    assert set(g) == set(m.w)
    for k, w in m.w.items():
        i = tuple(r.integers(0, s) for s in w.shape)
        antes = w[i]
        w[i] = antes + 1e-5
        a = m.aprender(x, y)
        w[i] = antes - 1e-5
        b = m.aprender(x, y)
        w[i] = antes
        assert g[k][i] == pytest.approx((a - b) / 2e-5, abs=2e-6, rel=1e-2), k


def test_somar_gradiente():
    ps = receita()
    ps[3]["de"] = ["em"]
    ps.insert(4, {"id": "so", "tipo": "somar", "params": {}, "de": ["at", "de"]})
    ps[5]["de"] = ["so"]
    m = ModeloTexto(ps, 7, 5)
    x = np.arange(10).reshape(2, 5) % 7
    m.aprender(x, x)
    g, w = m.g["em.tabela"].copy(), m.w["em.tabela"]
    w[1, 2] += 1e-2
    a = m.aprender(x, x)
    w[1, 2] -= 2e-2
    b = m.aprender(x, x)
    assert g[1, 2] == pytest.approx((a - b) / 2e-2, rel=0.05)


@pytest.mark.parametrize("modo", ["letra", "palavra", "parte"])
def test_ida_e_volta_do_texto(modo):
    t = "Olá, mundo! O queijo chega hoje.\nO queijo vai atrasar. Olá, Ana."
    d = Dicionario.aprender(t, modo, 200)
    assert d.juntar(d.codificar(t)) == t
    assert Dicionario.ler(d.guardar()).codificar(t) == d.codificar(t)
    assert 0 in d.codificar("zebra ẞ")


def test_linhas_iguais_nao_vazam():
    t = "\n".join(f"frase número {i % 60} do teste" for i in range(600))
    a, b, c = (set(p.strip().split("\n")) for p in treino.dividir_texto(t))
    assert not a & b and not a & c and not b & c and b and c


def _treino(passos, para_em=None, estado=None, m=None):
    t = "\n".join(f"{n} tem um {a}. O {a} de {n} gosta de {c}." for n in ("Ana", "Bia", "Caio", "Davi", "Eva") for a, c in (("gato", "leite"), ("coelho", "cenoura"), ("rato", "queijo"), ("macaco", "banana")) for _ in range(4))
    c = treino.corpus_de_texto(t, "palavra", 100, 12)
    m = m or ModeloTexto(receita(16), c.vocab, 12)
    e = estado or treino.Estado()
    for _tipo, _ in treino.treinar(m, c, passos, 8, 0.01, 1, e, parar=lambda: para_em is not None and e.passo >= para_em):
        pass
    return m, c, e


def test_aprende_e_supera_o_basico():
    m, c, e = _treino(200)
    q = treino.medir(m, c.ajuste)
    assert q.acerto > treino.referencia(c, 12)[1] and e.curva_estudo[-1][1] < 0.8 < e.curva_estudo[0][1]


def test_continuar_da_o_mesmo_resultado():
    inteiro, _, _ = _treino(60)
    m, _, e = _treino(60, para_em=25)
    assert e.passo == 25
    m2, _, _ = _treino(60, estado=e, m=m)
    for k in inteiro.w:
        np.testing.assert_allclose(inteiro.w[k], m2.w[k], atol=1e-6)


def test_dividir_o_lote_nao_muda_a_conta():
    m = ModeloTexto(receita(16), 50, 12)
    x = np.random.default_rng(0).integers(0, 50, (10, 13))
    y = x[:, 1:].copy()
    y[0, :5] = -1
    e1 = m.aprender(x[:, :-1], y)
    g = {k: v.copy() for k, v in m.g.items()}
    eq = treino.Equipe(m, 10, 4)
    eq.reps, eq.fila = [m, m.replica(), m.replica()], treino.ThreadPoolExecutor(3)
    assert eq.aprender(x[:, :-1], y) == pytest.approx(e1, rel=1e-5)
    for k in g:
        np.testing.assert_allclose(m.g[k], g[k], atol=1e-6)
    eq.fechar()


def test_espaco_vizinhos_e_projecao():
    from arqueia.familias.texto import espaco

    m = ModeloTexto(receita(d=12), 60, 8)
    tab = m.w["em.tabela"].astype(float)
    nomes = [f"p{i}" for i in range(60)]
    v = espaco.perto(m, nomes, 7)["vizinhos"]
    cos = [tab[j] @ tab[7] / np.linalg.norm(tab[j]) / np.linalg.norm(tab[7]) for j in range(60)]
    assert [j for j, *_ in v] == [j for j in np.argsort(cos)[::-1] if j != 7][: len(v)]
    q = espaco.mapa(m, nomes)
    pontos, total = np.array(q["pontos"]), ((tab - tab.mean(0)) ** 2).sum()
    assert (pontos**2).sum() / total == pytest.approx(sum(q["variacao"]), abs=1e-3)
    # Nenhuma outra vista em três direções guarda mais variação que esta.
    for s in range(20):
        base, _ = np.linalg.qr(np.random.default_rng(s).normal(size=(12, 3)))
        assert (((tab - tab.mean(0)) @ base) ** 2).sum() / total <= sum(q["variacao"]) + 1e-9
    f = espaco.frase(m, [1, 2, 3, 1], nomes, [])
    assert [a["id"] for a in f["alturas"]] == ["em", "at", "de", "no"] and all(len(a["pontos"]) == 4 and len(a["pontos"][0]) == 3 for a in f["alturas"])
    assert f["alturas"][0]["parecidos"][0][0] != 0
