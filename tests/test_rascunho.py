"""Personalizar o Transformer: o rascunho é conferido sem mexer em nada, e duas versões são comparadas lado a lado."""

import copy

import pytest

from arqueia.dominio.grafo import Fio, No
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.modelo import ModeloTexto


@pytest.fixture
def slm(lab):
    pid = galeria.abrir(lab, "licao")
    g = lab.grafo(pid)
    return pid, g, next(n.id for n in g.nos if n.tipo == "cap_texto")


def pecas(g, cap):
    return copy.deepcopy(g.filhos(cap)), [f for f in g.fios if f.de in {n.id for n in g.filhos(cap)}]


def em_fila(tipos):
    """[(tipo, ajustes)] ligados em sequência."""
    nos = [No(id=f"r{i}", tipo=t, params=p) for i, (t, p) in enumerate(tipos)]
    return nos, [Fio(de=a.id, para=b.id) for a, b in zip(nos, nos[1:], strict=False)]


def test_rascunho_igual_ao_canvas_e_nada_gravado(lab, slm):
    pid, g, cap = slm
    antes = lab.dep.ler(pid)
    r = lab.modelos.rascunhar(pid, g, cap, *pecas(g, cap))
    assert r["igual"] and r["salva"] == 1 and r["diferencas"] == [] and r["custo"] == r["antes"]
    nos, fios = pecas(g, cap)
    next(n for n in nos if n.tipo == "atencao").params["cabecas"] = 2
    r = lab.modelos.rascunhar(pid, g, cap, nos, fios)
    assert not r["igual"] and r["salva"] is None and r["diferencas"] == ["Atenção: cabeças 4 → 2"]
    assert lab.dep.ler(pid) == antes and len(lab.dep.numeros(pid, cap)) == 1


def test_mais_camadas_pesam_mais(lab, slm):
    pid, g, cap = slm
    tk, em, fim = ("tokenizador", {"contexto": 48}), ("embedding", {"d": 64, "posicao": "rotativa"}), [("norma", {}), ("proxima", {})]
    segundos = [lab.modelos.rascunhar(pid, g, cap, *em_fila([tk, em, *[("atencao", {}), ("densa", {})] * n, *fim]))["custo"]["segundos"] for n in (1, 2, 4, 8)]
    assert segundos == sorted(segundos) and segundos[3] > 4 * segundos[0]


def test_problema_vem_com_conserto(lab, slm):
    pid, g, cap = slm
    nos, fios = pecas(g, cap)
    a = next(n for n in nos if n.tipo == "atencao")
    a.params["cabecas"] = 5
    r = lab.modelos.rascunhar(pid, g, cap, nos, fios)
    assert r["custo"] is None and r["problemas"][0]["no"] == a.id
    a.params.update(r["problemas"][0]["conserto"])
    assert not lab.modelos.rascunhar(pid, g, cap, nos, fios)["problemas"]


def test_rascunho_torto_e_recusado(lab, slm):
    pid, g, cap = slm
    fonte = g.fonte(cap).id
    for nos, diz in (([No(id="x", tipo="embedding", params={"d": 10**9})], "aceita de 8 a 512"), ([No(id="x", tipo="floresta")], "não é uma peça de SLM"), ([No(id=fonte, tipo="norma")], "fora do modelo")):
        with pytest.raises(ErroArqueia, match=diz):
            lab.modelos.rascunhar(pid, g, cap, nos, [])


# Os pontos de partida da tela, com as mesmas peças e ajustes.
PARTIDAS = {
    "classico": [("embedding", {"posicao": "aprendida"}), *[("atencao", {"norma": "depois"}), ("densa", {"norma": "depois", "ativacao": "relu"})] * 2],
    "atual": [("embedding", {"posicao": "rotativa"}), *[("atencao", {"norma": "antes"}), ("densa", {"norma": "antes", "ativacao": "swiglu"})] * 2, ("norma", {})],
    "sem_atencao": [("embedding", {"posicao": "sem"}), *[("vizinhanca", {"janela": 4}), ("densa", {})] * 2, ("norma", {})],
}


@pytest.mark.parametrize("qual", PARTIDAS)
def test_pontos_de_partida_treinam(lab, slm, qual):
    pid, g, cap = slm
    nos, fios = em_fila([("tokenizador", {"contexto": 24}), *PARTIDAS[qual], ("proxima", {})])
    r = lab.modelos.rascunhar(pid, g, cap, nos, fios)
    assert not r["problemas"] and r["custo"]["parametros"] > 1000
    c = tr.corpus_de_texto(lab.modelos.texto(pid, g.fonte(cap)), "palavra", 300, 24)
    m = ModeloTexto([{"id": n.id, "tipo": n.tipo, "params": {**n.bloco.params, **n.params}, "de": [nos[i - 1].id] if i else []} for i, n in enumerate(nos)], c.vocab, 24, 1)
    e = tr.Estado()
    for _ in tr.treinar(m, c, 60, 8, 0.005, 1, e):
        pass
    assert e.melhor_erro < 0.6 * e.curva_prova[0][1]


def test_comparar_duas_versoes(lab, slm):
    pid, g, cap = slm
    f = {k: v for k, v in lab.modelos.ficha(pid, cap, 1).items() if k not in ("n", "criado", "sha256")}
    f = copy.deepcopy(f)
    f["params"]["agenda"], f["assinatura"] = "linear", "outra"
    next(n for n in f["desenho"]["nos"] if n["tipo"] == "densa")["params"]["ativacao"] = "relu"
    lab.dep.guardar_versao(pid, cap, f, lab.dep.pesos(pid, cap, 1))
    r = lab.modelos.comparar(pid, cap, 1, 2)
    assert [q["nome"] for q in r["receita"] if q["mudou"]] == ["Agenda da taxa (learning rate schedule)"] and r["desenho"] == ["Feed-forward: função de ativação GELU → ReLU"]
    assert r["mesma_prova"] and r["contra"]["quem"] == "empate" and r["a"]["n"] == 1 and len(r["b"]["curva_prova"]) > 5
