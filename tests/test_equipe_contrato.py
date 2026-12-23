"""O contrato da equipe: lido do canvas, conferido, e sem mudar nada para quem tem um agente só."""

import pytest

from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.equipe import contrato
from arqueia.equipe.contrato import FIM, INICIO, Contrato
from arqueia.equipe.verificar import estimar, verificar
from arqueia.exemplos import galeria


def no(i, tipo, pai=None, **p):
    return No(id=i, tipo=tipo, pai=pai, nome=p.pop("nome", None), params={**BLOCOS[tipo].params, **p})


def agente(i, nome, llm=True, **p):
    nos = [no(i, "cap_agente", nome=nome, **p), no(f"{i}p", "pedido", i), no(f"{i}c", "condutor", i), no(f"{i}r", "resposta", i)]
    fios = [Fio(de=f"{i}p", para=f"{i}c"), Fio(de=f"{i}c", para=f"{i}r")]
    if llm:
        nos.append(no(f"{i}l", "llm", modelo="m"))
        fios.append(Fio(de=f"{i}l", para=i))
    return nos, fios


def equipe(forma, nomes, fios, llm=True, fichas=None, **p):
    """``fios``: pares de iniciais, com ``>`` para a resposta e ``<`` para o pedido."""
    nos, fs = [no("e", "cap_equipe", forma=forma, nome="Equipe", **p), no("in", "chegada", "e"), no("out", "entrega", "e")], []
    for i, nome in enumerate(nomes):
        a, f = agente(f"a{i}", nome, llm, **(fichas or [{"funcao": f"faz {nome}"}] * len(nomes))[i])
        nos += [*a, no(f"m{i}", "membro", "e", agente=f"a{i}")]
        fs += [*f, Fio(de=f"a{i}", para="e")]
    ponta = {"<": "in", ">": "out"}
    for de, para, *x in fios:
        fs.append(Fio(de=ponta.get(de, f"m{de}"), para=ponta.get(para, f"m{para}"), **(x[0] if x else {})))
    return Grafo(nos=nos, fios=fs).conferir_forma()


def test_um_agente_so_nao_vira_equipe(lab):
    """CA-100: os exemplos da 0.2.2 continuam sendo um agente só."""
    for qual in ("central", "clientes", "oficina"):
        g = lab.grafo(galeria.abrir(lab, qual))
        ag = next(n for n in g.nos if n.tipo == "cap_agente")
        assert contrato.ler(g, ag.id) is None
        assert not g.colegas(ag.id)


def test_supervisor_le_quem_consulta_quem():
    g = equipe("supervisor", ["Chefe", "Rota", "Estoque"], [("<", 0), (0, ">"), (1, 0), (2, 0)])
    k = contrato.ler(g, "e")
    assert {(r.de, r.para) for r in k.relacoes if r.tipo == "consulta"} == {("m0", "m1"), ("m0", "m2")}
    assert {(r.de, r.para) for r in k.relacoes if r.tipo == "depois"} == {(INICIO, "m0"), ("m0", FIM)}
    assert g.colegas("a0") == {"Rota": "a1", "Estoque": "a2"} and not g.colegas("a1")
    assert set(g.opcoes("a0")) >= {"Rota", "Estoque"}


@pytest.mark.parametrize(("rel", "de", "para", "forma", "tipo"), [
    (None, "a1", "a0", "supervisor", "consulta"), ("depois", "a1", "a0", "sequencia", "depois"), ("passa", "a0", "a1", "passagem", "passa"),
])
def test_agentes_ligados_direto(rel, de, para, forma, tipo):
    (n0, f0), (n1, f1) = agente("a0", "Chefe"), agente("a1", "Rota")
    g = Grafo(nos=[*n0, *n1], fios=[*f0, *f1, Fio(de=de, para=para, rel=rel)]).conferir_forma()
    k = contrato.ler(g, "a0")
    assert k.forma == forma and {m.nome for m in k.membros} == {"Chefe", "Rota"}
    assert tipo in {r.tipo for r in k.relacoes}
    assert contrato.ler(g, "a1") is None  # quem é chamado, sozinho, continua sendo um agente só


def test_contrato_recusa_o_que_nao_existe():
    with pytest.raises(ValueError, match="não está na equipe"):
        Contrato(id="e", nome="E", forma="grafo", membros=[], relacoes=[{"de": "x", "para": "y", "tipo": "depois"}])
    with pytest.raises(ValueError):
        Fio(de="a", para="b", se={"op": "eval", "valor": "1"})


def textos(g, **faltas):
    return [a["texto"] for a in verificar(contrato.ler(g, "e"), faltas)]


def test_aponta_cada_problema():
    """RF-921, um por um."""
    ok = equipe("supervisor", ["Chefe", "Rota"], [("<", 0), (0, ">"), (1, 0)])
    assert not textos(ok)
    assert any("não diz para que serve" in t for t in textos(equipe("supervisor", ["Chefe", "Rota"], [("<", 0), (0, ">"), (1, 0)], fichas=[{}, {}])))
    assert any("Ninguém chama Rota" in t for t in textos(equipe("supervisor", ["Chefe", "Rota"], [("<", 0), (0, ">")])))
    assert any("mesma função" in t for t in textos(equipe("supervisor", ["Chefe", "A", "B"], [("<", 0), (0, ">"), (1, 0), (2, 0)], fichas=[{"funcao": "chefia"}, {"funcao": "Vê a rota."}, {"funcao": "vê a rota"}])))
    volta = equipe("grafo", ["Redator", "Revisor"], [("<", 0), (0, 1), (1, 0, {"se": {"op": "contem", "valor": "refazer"}}), (1, ">", {"se": {"op": "senao"}})])
    a = next(a for a in verificar(contrato.ler(volta, "e")) if "não tem limite" in a["texto"])
    assert a["conserto"]["fio"] == {"de": "m1", "para": "m0", "voltas": 3} and not a["grave"]
    assert any("devolve texto, e B espera números" in t for t in textos(equipe("sequencia", ["A", "B"], [("<", 0), (0, 1), (1, ">")], fichas=[{"funcao": "a", "devolve": "texto"}, {"funcao": "b", "recebe": "numeros"}])))
    assert textos(ok, m1="Escolha o modelo.") == ["Escolha o modelo."]


def test_so_o_que_impede_bloqueia():
    for g, grave in ((equipe("supervisor", [], []), True), (equipe("supervisor", ["A", "B"], []), True), (equipe("supervisor", ["A", "B"], [("<", 0), (0, ">")]), False)):
        assert any(a["grave"] for a in verificar(contrato.ler(g, "e"))) is grave


def test_estimativa_de_chamadas():
    seq = estimar(contrato.ler(equipe("sequencia", ["A", "B"], [("<", 0), (0, 1), (1, ">")]), "e"))
    sup = estimar(contrato.ler(equipe("supervisor", ["C", "A", "B"], [("<", 0), (0, ">"), (1, 0), (2, 0)]), "e"))
    assert seq["comum"] == 2 and sup["comum"] == 4 and sup["maximo"] >= sup["comum"]
    assert estimar(contrato.ler(equipe("sequencia", ["A", "B"], [("<", 0), (0, 1), (1, ">")], llm=False), "e")) == {"comum": 0, "maximo": 0, "agentes": 2}
