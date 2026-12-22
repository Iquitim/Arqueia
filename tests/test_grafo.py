"""O grafo recusa o que não faz sentido, e a assinatura só muda quando o modelo muda."""

import pytest

from arqueia.dominio.blocos import BLOCOS, FAMILIAS
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.erros import ErroArqueia


def capsula(fam="tabela", pecas=None):
    f = FAMILIAS[fam]
    ps = pecas or f.receita
    nos = [No(id="f", tipo=f.fontes[0], params={"arquivo": "a"}), No(id="c", tipo=f.capsula)]
    nos += [No(id=f"p{i}", tipo=t, pai="c") for i, t in enumerate(ps)]
    fios = [Fio(de="f", para="c"), *(Fio(de=f"p{i}", para=f"p{i + 1}") for i in range(len(ps) - 1))]
    return Grafo(nos=nos, fios=fios).conferir_forma()


@pytest.mark.parametrize("fam", ["texto", "tabela", "serie"])
def test_receita_de_fabrica_nao_tem_problema(fam):
    assert capsula(fam).problemas("c") == []


def test_todo_bloco_tem_explicacao_e_ajustes_validos():
    for b in BLOCOS.values():
        assert b.como.endswith("."), b.tipo
        for c in b.campos:
            assert c.k in b.params, (b.tipo, c.k)


def test_mover_nao_muda_a_assinatura_e_ajustar_muda():
    g = capsula()
    a = g.assinatura("c")
    g.no("p1").x, g.no("p1").nome = 99, "Outro nome"
    assert g.assinatura("c") == a
    g.no("p1").params["prof"] = 2
    assert g.assinatura("c") != a


def test_volta_e_solto_e_sem_dados():
    g = capsula()
    g.fios.append(Fio(de="p1", para="p1"))
    assert "volta" in g.problemas("c")[0]["texto"]
    g = capsula()
    g.nos.append(No(id="s", tipo="arvore", pai="c"))
    assert "s" not in g.usados("c")
    g.no("f").params["arquivo"] = None
    assert "sem dados" in g.problemas("c")[0]["texto"]


def test_recusa_projeto_torto():
    with pytest.raises(ErroArqueia):
        Grafo(nos=[No(id="a", tipo="inventado")]).conferir_forma()
    with pytest.raises(ErroArqueia):
        Grafo(nos=[No(id="a", tipo="arvore", pai="b"), No(id="b", tipo="tabela")]).conferir_forma()


def test_cabecas_que_nao_dividem_tem_sugestao():
    g = capsula("texto")
    g.no("p2").params["cabecas"] = 5
    assert "Use 4" in g.problemas("c")[0]["texto"]
