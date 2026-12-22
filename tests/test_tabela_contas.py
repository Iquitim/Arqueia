"""Fórmulas, condições e os blocos que trabalham a tabela."""

import numpy as np
import pytest

from arqueia.dominio import contas
from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import No
from arqueia.dominio.tabela import importar
from arqueia.erros import ErroArqueia
from arqueia.servico import decidir, tabelas

CSV = "nome;área;preço;qtd;dia\nAna;Sul;10;2;01/03/2026\nÉrica;Norte;4,5;4;15/03/2026\nBia;Sul;;1;02/04/2026\nCaio;Norte;8;0;\n"


@pytest.fixture
def t():
    return importar("x.csv", CSV.encode())


def no(tipo, **p):
    return No(id="n1", tipo=tipo, x=0, y=0, params={**BLOCOS[tipo].params, **p})


@pytest.mark.parametrize(("f", "quer"), [("{preço} * {qtd}", [20, 18, None, 0]), ("max({preço}; 9) + 1", [11, 10, None, 10]), ("-2^2 + (3 - 1) * 2", [0] * 4), ("{preço} / {qtd}", [5, 1.125, None, None]), ("raiz(9) + abs(-1,5)", [4.5] * 4), ("arredondar({preço})", [10, 4, None, 8])])
def test_contas(t, f, quer):
    v = contas.calcular(f, t)
    assert [None if np.isnan(x) else pytest.approx(float(x)) for x in np.broadcast_to(v, 4)] == quer


@pytest.mark.parametrize("f", ["", "__import__('os').system('x')", "{preço}.__class__", "open(1)", "{nada} + 1", "{nome} * 2", "1 +", "(" * 200 + "1" + ")" * 200, "1" * 501, "lambda: 1", "{preço", "1; 2", "min()"])
def test_formula_ruim_vira_mensagem(t, f):
    with pytest.raises(ErroArqueia) as e:
        contas.calcular(f, t)
    assert len(e.value.mensagem) > 10


@pytest.mark.parametrize(("c", "op", "v", "quer"), [("preço", ">=", "8", "1001"), ("preço", "=", "4,5", "0100"), ("preço", "vazio", "", "0010"), ("nome", "=", "erica", "0100"), ("nome", "contem", "A", "1111"), ("área", "!=", "sul", "0101"), ("dia", "<=", "15/03/2026", "1100")])
def test_condicoes(t, c, op, v, quer):
    assert "".join(str(int(x)) for x in contas.vale(t, {"coluna": c, "op": op, "valor": v})) == quer


@pytest.mark.parametrize("c", [{"coluna": None, "op": "=", "valor": "1"}, {"coluna": "x", "op": "=", "valor": "1"}, {"coluna": "preço", "op": ">=", "valor": "dez"}, {"coluna": "nome", "op": ">=", "valor": "a"}, {"coluna": "preço", "op": "=", "valor": ""}, {"coluna": "preço", "op": "eval", "valor": "1"}])
def test_condicao_ruim_vira_mensagem(t, c):
    with pytest.raises(ErroArqueia):
        contas.vale(t, c)


def test_filtrar_ordenar_e_resumir(t):
    s = tabelas.filtrar(no("filtrar", ordenar="preço"), [t])
    assert list(s.tabela.col["nome"]) == ["Ana", "Caio", "Érica", "Bia"]  # sem valor vai para o fim
    s = tabelas.filtrar(no("filtrar", condicoes=[{"coluna": "área", "op": "=", "valor": "Sul"}], ordenar="nome", ordem="menor", quantos=1), [t])
    assert list(s.tabela.col["nome"]) == ["Ana"] and s.corpo["passou"] == 2
    s = tabelas.resumir(no("resumir", grupo="área", conta="somar", coluna="preço"), [t])
    assert s.corpo["barras"] == [["Norte", 12.5], ["Sul", 10]]
    assert tabelas.filtrar(no("filtrar", condicoes=[{"coluna": "nome", "op": "=", "valor": "Zeca"}]), [t]).tabela.n == 0


def test_a_primeira_regra_decide(t):
    rs = [{"coluna": "preço", "op": ">=", "valor": "9", "resposta": "negociar"}, {"coluna": "área", "op": "=", "valor": "sul", "resposta": "visitar"}]
    s = decidir.regras(no("regras", regras=rs, senao="esperar"), [t])
    assert list(s.tabela.col["decisão"]) == ["negociar", "esperar", "visitar", "esperar"]
    with pytest.raises(ErroArqueia):
        decidir.regras(no("regras"), [t])


def test_quantos_por_linha_e_partes(t):
    s = decidir.dimensionar(no("dimensionar", recurso="caixas", cada=3, coluna="qtd"), [t])
    assert list(s.tabela.col["caixas"]) == [1, 2, 1, 0]
    s = decidir.distribuir(no("distribuir", tempo="qtd", pessoas=2, quem="Turma"), [t])
    assert s.corpo["maior"] == 4 and set(s.tabela.col["turma"]) <= {"Turma 1", "Turma 2"}
