"""Temperatura, top-k e top-p, no motor e no programa exportado, e o espaço vetorial de antes do treino."""

import numpy as np
import pytest

from arqueia.exemplos import galeria
from arqueia.exportar import escrever as fora
from arqueia.familias.texto import dentro, espaco
from arqueia.familias.texto.amostragem import Amostragem, cortar, softmax, sortear
from arqueia.familias.texto.modelo import ModeloTexto
from test_texto import _treino, receita

Z = np.log(np.array([0.05, 0.5, 0.15, 0.3]))


def test_temperatura_muda_o_quanto_o_favorito_vence():
    np.testing.assert_allclose(softmax(Z), [0.05, 0.5, 0.15, 0.3])
    assert softmax(Z, 0.5)[1] > 0.5 > softmax(Z, 2)[1]
    assert softmax(Z, 0).tolist() == [0, 1, 0, 0]


@pytest.mark.parametrize(("k", "p", "ficam"), [
    (0, 1, [0, 1, 2, 3]), (1, 1, [1]), (3, 1, [1, 2, 3]), (99, 1, [0, 1, 2, 3]),
    (0, 0.5, [1]), (0, 0.51, [1, 3]), (0, 0.79, [1, 3]), (0, 0.81, [1, 2, 3]), (0, 0.01, [1]),
    (2, 0.6, [1]), (2, 0.63, [1, 3]),  # o top-p vem depois do top-k, sobre as chances já refeitas: 62,5% e 37,5%
])
def test_cortes(k, p, ficam):
    a = Amostragem(1.0, k, p)
    q = cortar(softmax(Z), a)
    assert np.nonzero(q)[0].tolist() == ficam and q.sum() == pytest.approx(1)
    np.testing.assert_allclose(cortar(np.stack([softmax(Z), softmax(Z[::-1])]), a)[1], q[::-1])  # vale para várias posições de uma vez
    r = np.random.default_rng(0)
    assert {sortear(Z, a, r) for _ in range(400)} == set(ficam)


def test_temperatura_zero_ignora_os_cortes_e_nao_sorteia():
    r = np.random.default_rng(0)
    assert {sortear(Z, Amostragem(0, 3, 0.9), r) for _ in range(50)} == {1}


@pytest.mark.parametrize("a", [Amostragem(0), Amostragem(0.7), Amostragem(1.3, 5), Amostragem(1.3, 0, 0.6), Amostragem(1.1, 12, 0.8)])
def test_programa_exportado_escreve_o_mesmo(a):
    ps = receita(d=16)
    m = ModeloTexto(ps, 30, 12, 3)
    for v in m.w.values():
        v *= 6  # pesos sorteados são quase iguais entre si, e aqui os cortes precisam pesar
    la = fora.continuar({"pecas": ps, "contexto": 12}, m.w, [4, 7, 9], 25, a.temperatura, semente=11, top_k=a.top_k, top_p=a.top_p)
    assert la == m.escrever([4, 7, 9], 25, a, 11)


def test_a_tela_mostra_quem_saiu_do_sorteio():
    m, nomes = ModeloTexto(receita(d=16), 30, 12, 3), [f"t{i}" for i in range(30)]
    a = Amostragem(0.8, 3, 1)
    r = dentro.olhar(m, [1, 2, 3], nomes, [], a)
    assert r["ficaram"] == [3, 3, 3]
    p = r["proximos"][-1]
    assert [q[1] > 0 for q in p] == [True] * 3 + [False] * 5 and all(q[3] > 0 for q in p)
    c = dentro.conta(m, [1, 2, 3], nomes, [], "fi", 2, 0, a)
    assert c["corta"] and c["ficaram"] == 3 and c["itens"][0][1] == p[0][1]
    assert not dentro.conta(m, [1, 2, 3], nomes, [], "fi", 2, 0, Amostragem(0, 3))["corta"]


def test_embeddings_iniciais_sao_os_verdadeiros():
    """O treino parte exatamente da tabela que a tela mostra como “antes do treino”."""
    m = ModeloTexto(receita(d=12, posicao="rotativa"), 40, 8, 5)
    np.testing.assert_array_equal(m.tabela_inicial(5), m.w["em.tabela"])
    treinado = _treino(60)[0]
    novo = ModeloTexto(treinado.pecas, treinado.vocab, treinado.contexto, 1)
    antes = treinado.tabela_inicial(1)
    np.testing.assert_array_equal(antes, novo.w["em.tabela"])
    assert np.abs(antes - treinado.w["em.tabela"]).max() > 1e-3


@pytest.mark.parametrize("ex", ["licao", "desenhos"])
def test_exemplos_mostram_o_antes_de_verdade(lab, ex):
    """Os exemplos vêm treinados. O antes é refeito pela semente, e tem de ser o deles: um sorteio qualquer não se parece com o treinado."""
    pid = galeria.abrir(lab, ex)
    cap = next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_texto")
    p = lab.modelos.pegar(pid, cap, "uso")
    t = p.rede.w[f"{p.rede.emb['id']}.tabela"].astype(float)

    def parecido(s):
        a = p.rede.tabela_inicial(s).astype(float)
        return float(((a * t).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(t, axis=1)).mean())

    assert parecido(p.semente) > 0.4 > abs(parecido(p.semente + 1)) + 0.2


def test_mapa_traz_antes_e_depois_nas_mesmas_direcoes():
    m = ModeloTexto(receita(d=12), 60, 8, 4)
    nomes = [f"p{i}" for i in range(60)]
    igual = espaco.mapa(m, nomes, 4)
    np.testing.assert_allclose(igual["inicio"], igual["pontos"], atol=1e-4)  # sem treino, o antes e o depois são o mesmo lugar
    v = espaco.perto(m, nomes, 7, 4)
    assert v["antes"]["vizinhos"] == v["vizinhos"]
    m.w["em.tabela"] = m.w["em.tabela"][::-1].copy()
    mudou, v = espaco.mapa(m, nomes, 4), espaco.perto(m, nomes, 7, 4)
    assert mudou["inicio"] != mudou["pontos"] and v["antes"]["vizinhos"] != v["vizinhos"] and mudou["tamanho"][0] == pytest.approx(mudou["tamanho"][1])
    assert 0 < sum(mudou["variacao_inicio"]) <= sum(mudou["variacao"]) + 1e-3
