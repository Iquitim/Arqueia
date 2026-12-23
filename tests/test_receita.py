"""A receita do treino: a recomendada dá os pesos da 0.2.1, e cada técnica muda o treino, pausa e continua."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from arqueia.dominio import receita as dr
from arqueia.dominio.blocos import BLOCOS
from arqueia.exemplos import galeria
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.modelo import ModeloTexto
from arqueia.familias.texto.receita import Receita
from arqueia.servico.modelos import _campos
from test_texto import receita as pecas

REF = Path(__file__).with_name("referencia")
MUDAM = {"otimizador": "sgd", "agenda": "linear", "aquece": 40, "decai": 10, "corte": 0.1, "omite": 30, "suaviza": 10}


@pytest.fixture(scope="module")
def corpus():
    return tr.corpus_de_texto("\n".join(f"o número {i} vem antes do número {i + 1}." for i in range(900)), "palavra", 200, 12)


def estudar(c, passos=40, params=None, para=None, e=None, w=None):
    params = params or {}
    if params.get("omite"):
        c = replace(c, omite=params["omite"] / 100)
    m, e = ModeloTexto(pecas(d=16), c.vocab, 12, 1, w), e or tr.Estado()
    for _ in tr.treinar(m, c, passos, 8, 0.005, 1, e, lambda: para is not None and e.passo >= para, receita=Receita.de(params)):
        pass
    return m, e


def test_recomendada_da_os_pesos_da_versao_anterior(corpus):
    m, e = estudar(corpus)
    ref = np.load(REF / "pesos-0.2.1.npz")
    assert set(ref.files) == set(m.w) and e.passo == 40
    for k in ref.files:
        np.testing.assert_array_equal(m.w[k], ref[k], k)


def test_assinaturas_da_galeria_nao_mudaram(lab, monkeypatch):
    ref = json.loads((REF / "assinaturas-0.2.1.json").read_text())
    for ex, caps in ref.items():
        monkeypatch.setenv("ARQUEIA_HOJE", "2026-06-10" if ex == "lebre" else "2026-12-22")  # os dias em que as datas não andam
        g = lab.grafo(galeria.abrir(lab, ex))
        # Os Decisores mudaram de propósito na 0.2.3: os exemplos de decisão são outros.
        fica = {i: a for i, a in caps.items() if g.familia(i) != "texto" or g.fonte(i).tipo != "decisoes"}
        assert {i: g.assinatura(i) for i in fica} == fica, ex


@pytest.mark.parametrize("k", MUDAM)
def test_cada_tecnica_muda_o_treino_e_continua_de_onde_parou(corpus, k):
    p = {k: MUDAM[k]}
    base, (m, e) = estudar(corpus)[0], estudar(corpus, params=p)
    assert any(not np.array_equal(base.w[q], m.w[q]) for q in m.w) and np.isfinite(e.curva_estudo[-1][1])
    meio, em = estudar(corpus, params=p, para=17)
    fim, ef = estudar(corpus, params=p, e=em, w={q: v.copy() for q, v in meio.w.items()})
    assert ef.curva_estudo == e.curva_estudo
    for q in m.w:
        np.testing.assert_array_equal(fim.w[q], m.w[q])


def test_agenda_constante_e_sem_aquecimento():
    r = Receita(agenda="constante", aquece=0)
    assert {r.taxa(p, 100, 0.01) for p in range(100)} == {0.01}
    linear = Receita(agenda="linear")
    q = [linear.taxa(p, 200, 1.0) for p in range(10, 201)]
    assert q[0] == 1 and q[-1] == pytest.approx(0.05) and np.allclose(np.diff(q), q[1] - q[0])


def test_parada_antecipada_olha_a_curva():
    r = Receita(paciencia=2)
    assert not r.cansou([[0, 3, 0], [5, 2, 0], [10, 2.5, 0]], 5) and r.cansou([[0, 3, 0], [5, 2, 0], [10, 2.5, 0], [15, 2.6, 0]], 5)
    assert not Receita().cansou([[p, 9, 0] for p in range(1, 99)], 0)


def test_gradiente_com_suavizacao(corpus):
    """O erro devolvido é o comum. O gradiente segue o erro suavizado, conferido por diferença numérica."""
    m = ModeloTexto(pecas(), 11, 6)
    r = np.random.default_rng(0)
    x, y = r.integers(0, 11, (2, 6)), r.integers(4, 11, (2, 6))
    y[0, 0] = -1

    def erro():
        z = m.ida(x).astype(np.float64)
        lp = z - np.log(np.exp(z).sum(-1, keepdims=True))
        vale = y >= 0
        certo = np.take_along_axis(lp, np.maximum(y, 0)[..., None], -1)[..., 0]
        return -((0.8 * certo + 0.2 * lp[..., 4:].mean(-1)) * vale).sum() / vale.sum()

    m.aprender(x, y, 0.2, 4)
    g = {k: v.copy() for k, v in m.g.items()}
    for k in ("fi.vies", "em.tabela", "de.a"):
        i = np.unravel_index(np.abs(g[k]).argmax(), g[k].shape)
        a = m.w[k][i]
        m.w[k][i] = a + 1e-2
        mais = erro()
        m.w[k][i] = a - 1e-2
        assert g[k][i] == pytest.approx((mais - erro()) / 2e-2, rel=0.03)
        m.w[k][i] = a


def test_ajuste_no_padrao_nao_muda_a_assinatura(lab):
    g = lab.grafo(galeria.abrir(lab, "licao"))
    cap = next(n for n in g.nos if n.tipo == "cap_texto")
    antes = g.assinatura(cap.id)
    cap.params["prompt"] = "formal"  # vale na hora de usar: não pede treino
    assert g.assinatura(cap.id) == antes
    for t in dr.TECNICAS:
        era = cap.params[t.k]
        cap.params[t.k] = t.opcoes[-1][0] if t.opcoes else t.max
        assert g.assinatura(cap.id) != antes, t.k
        cap.params[t.k] = era
    assert g.assinatura(cap.id) == antes


def test_valor_fora_do_limite_e_recusado(lab):
    g = lab.grafo(galeria.abrir(lab, "licao"))
    cap = next(n for n in g.nos if n.tipo == "cap_texto")
    for k, v in (("otimizador", "adam3"), ("taxa", 5000), ("omite", -1), ("corte", "x"), ("decai", True)):
        era, cap.params[k] = cap.params[k], v
        assert any("não aceita" in p["texto"] for p in g.problemas(cap.id)), k
        cap.params[k] = era
    assert not g.problemas(cap.id)


def test_registro_e_catalogo_dizem_o_mesmo():
    p = BLOCOS["cap_texto"].params
    assert all(p[t.k] == t.padrao for t in dr.TECNICAS) and not dr.conferir(p)
    assert {c.k for c in BLOCOS["cap_texto"].campos if c.onde == "receita"} == set(dr.POR_CHAVE)


def test_a_versao_diz_o_que_mudou_na_receita():
    velha = {"passos": 1500, "lote": 16, "taxa": 5, "semente": 1}  # ficha da 0.2.1
    assert _campos("cap_texto", velha, dict(BLOCOS["cap_texto"].params)) == []
    assert _campos("cap_texto", velha, {**velha, "otimizador": "sgd"}) == ["SLM: otimizador AdamW → SGD com momento"]
