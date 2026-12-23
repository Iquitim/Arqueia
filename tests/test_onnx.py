"""Os arquivos ONNX respondem igual ao modelo da Arqueia (spec 010: RF-1011, 1012, 1017 e CA-101)."""

import json
from pathlib import Path

import numpy as np
import pytest

from arqueia.erros import ErroArqueia
from arqueia.exportar import conferir, onnx_tabela, onnx_texto
from arqueia.familias.tabela import metodos, modelo
from arqueia.familias.tabela import prever as pv
from arqueia.familias.texto import modelo as mt
from test_tabela import pecas, tab

TREINADOS = Path(__file__).parents[1] / "src/arqueia/exemplos/treinados"


@pytest.mark.parametrize("tipo", list(metodos.ENSINAR))
@pytest.mark.parametrize("alvo", ["sim", "tres", "frete"])
def test_os_sete_metodos_respondem_igual_em_mil_casos(tipo, alvo):
    if tipo == "bayes" and alvo == "frete":
        pytest.skip("Bayes não estima números")
    res = modelo.treinar(tab(alvo), pecas(tipo), {})
    dado = onnx_tabela.montar(res.modelo, res.estados, {"nome": "teste"})
    casos = conferir.casos_sorteados(res.modelo["preparo"])
    assert any(None in c.values() for c in casos) and any(conferir.NUNCA_VISTA in c.values() for c in casos)
    r = conferir.tabela(dado, res.modelo, res.estados)
    assert r["iguais"] == r["casos"] == 1000 and r["maior_diferenca"] < 1e-9


def test_vizinhos_empatados_ficam_com_a_linha_que_vem_antes():
    x = np.array([[0.1, 0.2], [0.3, 0.2], [0.2, 0.1], [0.2, 0.3], [5.0, 5.0]])
    e = {"x": x, "y": np.arange(5.0), "k": 2}
    assert pv.mais_perto(e, np.array([[0.2, 0.2]])).tolist() == [[0, 1]]


def test_votacao_entre_metodos_e_coluna_com_nome_de_saida():
    t = tab("sim")
    for de, para in (("km", "resposta"), ("itens", "v1")):
        t.col[para], t.tipos[para] = t.col.pop(de), t.tipos.pop(de)
        t.nomes[t.nomes.index(de)] = para
    p = pecas("arvore")
    p[2:] = [p[2], {**pecas("linear")[2], "id": "n"}, {"id": "v", "tipo": "votacao", "params": {}, "de": ["m", "n"]}, {**p[3], "de": ["v"]}]
    res = modelo.treinar(t, p, {})
    dado = onnx_tabela.montar(res.modelo, res.estados, {})
    assert onnx_tabela.saidas(res.modelo)[0] == "resposta_do_modelo"
    assert conferir.tabela(dado, res.modelo, res.estados)["iguais"] == 1000


def test_arquivo_que_responde_diferente_nao_e_entregue():
    res = modelo.treinar(tab("frete"), pecas("linear"), {})
    dado = onnx_tabela.montar(res.modelo, res.estados, {})
    res.estados["m"]["b"] = res.estados["m"]["b"] + 0.01
    with pytest.raises(ErroArqueia, match="não o entregou"):
        conferir.tabela(dado, res.modelo, res.estados)


@pytest.mark.parametrize("nome", [f.stem for f in sorted(TREINADOS.glob("*.npz")) if not f.stem.startswith("decisoes") and not f.stem.endswith("-dados")])
def test_slms_prontos_escolhem_o_mesmo_token(nome):
    with np.load(TREINADOS / f"{nome}.npz") as z:
        m, w = json.loads(str(z["ficha"]))["modelo"], mt.separar({k: z[k].astype(np.float32) for k in z.files if k.startswith("w")})
    r = conferir.texto(onnx_texto.montar(m, w, {}), m, w, 12)
    assert r["iguais"] == r["casos"]


@pytest.mark.parametrize("posicao", ["rotativa", "aprendida"])
@pytest.mark.parametrize("ativacao", ["gelu", "relu", "swiglu"])
def test_pecas_livres_inclusive_vizinhanca(posicao, ativacao):
    b = {"atalho": True, "norma": "antes"}
    ps = [
        {"id": "e", "tipo": "embedding", "params": {"d": 16, "posicao": posicao}, "de": []},
        {"id": "v", "tipo": "vizinhanca", "params": {**b, "janela": 4}, "de": ["e"]},
        {"id": "a", "tipo": "atencao", "params": {**b, "cabecas": 2, "norma": "depois"}, "de": ["v"]},
        {"id": "f", "tipo": "densa", "params": {**b, "atalho": False, "expansao": 2, "ativacao": ativacao}, "de": ["a"]},
        {"id": "s", "tipo": "somar", "params": {}, "de": ["f", "v"]},
        {"id": "n", "tipo": "norma", "params": {}, "de": ["s"]},
        {"id": "p", "tipo": "proxima", "params": {"divide": False}, "de": ["n"]},
    ]
    rede = mt.ModeloTexto(ps, 30, 12)
    m = {"pecas": ps, "vocab": 30, "contexto": 12}
    r = conferir.texto(onnx_texto.montar(m, [rede.w], {}), m, [rede.w])
    assert r["iguais"] == r["casos"]
