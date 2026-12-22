"""A janela de dados: mostra tudo, recusa o que não serve e nunca muda o dado guardado."""

import numpy as np
import pytest

from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.exemplos import dados as ex
from arqueia.familias.midia import pedacos as md
from arqueia.servico import dados, entrada


def tab():
    return Tabela(["nome", "qtd", "dia"], {"nome": "tipo", "qtd": "numero", "dia": "data"}, {"nome": np.array(["Ana", "bia", "Caio", ""]), "qtd": np.array([3.0, np.nan, 1.5, 1234567.25]), "dia": np.array(["2026-01-02", "", "2025-12-31", "2026-01-01"])})


def cols(t, **mais):
    return [{"de": c, "nome": c, "tipo": t.tipos[c], **mais.get(c, {})} for c in t.nomes]


def test_ordem_busca_e_paginas():
    t = tab()
    assert dados.linhas(t, 0, 2)["quais"] == [0, 1]
    assert dados.linhas(t, 0, 9, "qtd")["quais"] == [2, 0, 3, 1] and dados.linhas(t, 0, 9, "qtd", True)["quais"] == [3, 0, 2, 1]
    assert dados.linhas(t, 0, 9, busca="BIA")["quais"] == [1] and dados.linhas(t, 0, 9, busca="1,5")["quais"] == [2]
    assert dados.linhas(t, 0, 9, busca="31/12/2025")["quais"] == [2] and dados.linhas(t, 0, 9, busca="nada")["total"] == 0


def test_celulas_linhas_e_colunas():
    t = tab()
    longo = "um nome bem mais comprido que os outros"
    m = {"colunas": [*cols(t, qtd={"nome": "quantidade"})[:2], {"de": None, "nome": "obs", "tipo": "tipo"}], "celulas": [[0, 0, longo], [1, 1, "2.500,75"], [4, 1, "7"], [4, 2, "nova"]], "apagar": [2], "novas": 1}
    n = dados.mudar_tabela(t, m)
    assert n.nomes == ["nome", "quantidade", "obs"] and n.n == 4
    assert n.col["nome"].tolist() == [longo, "bia", "", ""]  # nada cortado, e a linha apagada saiu
    np.testing.assert_array_equal(n.col["quantidade"], [3, 2500.75, 1234567.25, 7])
    assert n.col["obs"].tolist() == ["", "", "", "nova"]
    assert t.col["nome"][0] == "Ana" and t.n == 4


@pytest.mark.parametrize(("m", "diz"), [
    ({"celulas": [[0, 1, "três"]]}, "não é um número"), ({"celulas": [[0, 2, "31/02/2026"]]}, "não é uma data"), ({"celulas": [[0, 0, "x" * 201]]}, "200"), ({"celulas": [[9, 0, "a"]]}, "não existe"),
    ({"apagar": [0, 1, 2, 3]}, "ao menos uma linha"), ({"colunas": [{"de": "nome", "nome": "a", "tipo": "tipo"}, {"de": "qtd", "nome": " a ", "tipo": "numero"}]}, "duas colunas"),
    ({"colunas": [{"de": "nome", "nome": "nome", "tipo": "numero"}]}, "3 valores"), ({"colunas": [{"de": "qtd", "nome": " ", "tipo": "numero"}]}, "precisa de um nome"), ({"celulas": [[0, 1, "inf"]]}, "não é um número"),
])
def test_recusa_com_motivo(m, diz):
    with pytest.raises(ErroArqueia, match=diz):
        dados.mudar_tabela(tab(), m)


def test_troca_de_tipo_vai_e_volta():
    t = tab()
    texto = dados.mudar_tabela(t, {"colunas": cols(t, qtd={"tipo": "tipo"})})
    assert texto.col["qtd"].tolist() == ["3", "", "1,5", "1234567,25"]
    np.testing.assert_array_equal(dados.mudar_tabela(texto, {"colunas": cols(texto, qtd={"tipo": "numero"})}).col["qtd"], t.col["qtd"])
    # A célula corrigida junto com a troca não atrapalha.
    um = dados.mudar_tabela(t, {"colunas": cols(t, nome={"tipo": "numero"}), "celulas": [[0, 0, "1"], [1, 0, "2"]], "apagar": [2]})
    np.testing.assert_array_equal(um.col["nome"], [1, 2, np.nan])


def test_texto_por_partes_se_junta_igual():
    t = "".join(f"linha {i} com algumas palavras\n" for i in range(20_000))
    ps = [dados.parte_do_texto(t, i) for i in range(len(dados.cortes(t)))]
    assert len(ps) > 2 and "".join(p["texto"] for p in ps) == t and all(p["texto"].endswith("\n") for p in ps)
    assert ps[1]["linha"] == ps[0]["texto"].count("\n") + 1
    assert dados.mudar_texto(t, {}) == t and dados.mudar_texto(t, {1: "trocada\n"}) == ps[0]["texto"] + "trocada\n" + "".join(p["texto"] for p in ps[2:])
    assert sum(dados.parte_do_texto(t, 0, "Linha 19999 ")["achados"]) == 1
    inteira = "a" * 450_000  # sem quebra de linha, corta no limite
    assert "".join(dados.parte_do_texto(inteira, i)["texto"] for i in range(3)) == inteira
    with pytest.raises(ErroArqueia, match="500"):
        dados.mudar_texto("a" * 600, {0: "pouco"})


def test_midia_muda_tipo_apaga_e_pinta():
    desc, seq = md.importar(ex.desenhos(40))
    k = len(desc["livro"])
    antes = seq.copy()
    d2, s2 = dados.mudar_midia(desc, seq, {"rotulos": {0: "novo tipo"}, "apagar": [1, 2], "pintar": {3: [0] * desc["tamanho"]}})
    assert len(s2) == len(seq) - 2 == d2["exemplos"] and d2["rotulos"][s2[0, 0] - k] == "novo tipo"
    assert (s2[1, 1:] == 0).all() and d2["rotulos"][s2[1, 0] - k] == desc["rotulos"][seq[3, 0] - k]
    np.testing.assert_array_equal(seq, antes)
    v = dados.midias(d2, s2, 0, 60, "novo tipo")
    assert v["total"] == 1 and v["itens"][0]["i"] == 0 and len(v["cores"]) == k
    for m, diz in (({"apagar": list(range(25))}, "ao menos 20"), ({"pintar": {0: [0]}}, "tamanho"), ({"pintar": {0: [k] * desc["tamanho"]}}, "tamanho"), ({"rotulos": {0: " "}}, "tipo")):
        with pytest.raises(ErroArqueia, match=diz):
            dados.mudar_midia(desc, seq, m)


def test_salvar_cria_outro_e_o_antigo_fica(lab):
    pid = lab.dep.criar("x")
    velho = entrada.guardar_tabela(lab.dep, pid, tab())
    novo = dados.salvar(lab.dep, pid, "tabela", velho, {"celulas": [[0, 1, 99]]})
    assert novo != velho and Tabela.ler(lab.dep.dado(pid, velho)).col["qtd"][0] == 3 and Tabela.ler(lab.dep.dado(pid, novo)).col["qtd"][0] == 99
    assert dados.salvar(lab.dep, pid, "tabela", novo, {"celulas": [[0, 1, 3]]}) == velho  # voltar ao mesmo conteúdo é o mesmo dado
