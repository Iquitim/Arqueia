"""O agente diz “não sei” ao que está fora do assunto, e os Decisores prontos acertam os pedidos escritos à mão (CA-88 a CA-90)."""

import csv
from pathlib import Path

import pytest

from arqueia.agente import exemplos, fora
from arqueia.agente.ferramentas import montar
from arqueia.exemplos import galeria
from arqueia.familias.texto import assunto
from arqueia.familias.texto import decidir as dc
from test_agente import central, falar  # noqa: F401 (central é uma preparação do pytest)

PEDIDOS = Path(__file__).parent / "referencia" / "pedidos"


def test_as_tres_situacoes():
    s = assunto.situacao
    assert s("Rota", 0.9, 1, 1, 0.6) == assunto.SEI
    assert s("Rota", 0.5, 1, 1, 0.6) == s("Rota", 0.9, 1, 0.4, 0.6) == s("Rota", 0.9, 0.2, 1, 0.6) == s(assunto.FORA, 0.4, 1, 1, 0.6) == assunto.DUVIDA
    assert s(assunto.FORA, 0.9, 1, 1, 0.6) == s("Rota", 0.99, 1, 0, 0.6) == assunto.NAO_SEI
    assert s("Memória: guardar", 0.9, 0, 0, 0.6, ["Memória: guardar"]) == assunto.SEI  # anota-se qualquer coisa


def test_palavras_conhecidas():
    voc = assunto.raizes(["qual pedido vai atrasar", "Rota do dia"])
    assert assunto.conhece("os pedidos atrasados", voc) == (1.0, [])
    assert assunto.conhece("qual a receita do pedido", voc) == (0.5, ["receita"])
    assert assunto.conhece("e se for 40", voc)[0] == 1.0


def test_dado_que_o_projeto_tem_nao_vira_fora_do_assunto():
    assert "telefone" in fora.valores([], [])["dado"] and "telefone" not in fora.valores(["Telefones"], [])["dado"]


def _ler(nome):
    return list(csv.DictReader((PEDIDOS / nome).open(encoding="utf-8"), delimiter=";"))


@pytest.mark.parametrize("qual", ["central", "clientes", "oficina"])
def test_decisores_prontos(lab, qual):
    pid = galeria.abrir(lab, qual)
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.tipo == "cap_agente")
    m = lab.modelos.no_fluxo(pid, g.nucleo(cap).id)
    fs, _ = montar(pid, g, cap, lab.fluxo, lambda *_: None)
    voc = dc.conhecidas(m.dic, m.decisoes) | exemplos.palavras_do_projeto(fs)
    livres = [dc.CONVERSAR, *(exemplos.rotulo(f) for f in fs if f.tipo == "guardar")]

    def ve(p):
        r = dc.chances(m.redes, m.dic, m.decisoes, p)
        o, c = r["opcoes"][0]
        return o, assunto.situacao(o, c, r["sabe"], assunto.conhece(p, voc)[0], 0.6, livres)

    estudados = {dc.limpar(l[0]) for l in dc.linhas(lab.modelos.tabela(pid, g.fonte(g.nucleo(cap).id)))}
    gente = _ler(f"{qual}.csv")
    assert not [l["pedido"] for l in gente if l["central"] == "sim" and ve(l["pedido"]) != (l["usar"], assunto.SEI)]
    assert len(gente) >= 40 and sum(ve(l["pedido"])[0] == l["usar"] for l in gente) >= 0.9 * len(gente)
    for nome in ("fora.csv", "fora-cega.csv"):
        ps = [l["pedido"] for l in _ler(nome)]
        assert len(ps) == 60 and not {dc.limpar(p) for p in ps} & estudados
        assert sum(ve(p)[1] == assunto.SEI and ve(p)[0] not in dc.SEM_BLOCO for p in ps) <= 6


def test_diz_que_nao_sabe_e_a_pessoa_pode_ensinar(lab, central):  # noqa: F811
    pid, cap = central
    itens, _ = falar(lab, pid, cap, "qual a receita de bolo de cenoura?")
    d = next(i for i in itens if i["quem"] == "decisao")
    assert d["situacao"] == assunto.NAO_SEI and not d["duvida"]
    fim = itens[-1]
    assert "Não sei responder" in fim["texto"] and "fonte" not in fim and fim["decidiu"] == dc.FORA
    assert "Rota do dia" in fim["opcoes"] and dc.FORA in lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)["opcoes"]
    itens, _ = falar(lab, pid, cap, "oi, tudo bem?")
    assert next(i for i in itens if i["quem"] == "decisao")["situacao"] == assunto.SEI and itens[-1]["decidiu"] == dc.CONVERSAR


def test_palavras_acrescentadas_pela_pessoa(lab, central):  # noqa: F811
    pid, cap = central
    pedido = "o trajeto do furgão xpto zanzibar"
    antes = next(i for i in falar(lab, pid, cap, pedido)[0] if i["quem"] == "decisao")
    assert antes["situacao"] != assunto.SEI and "xpto" in antes["desconhecidas"]
    g = lab.grafo(pid)
    next(n for n in g.nos if n.tipo == "condutor").params["assunto"] = "furgão, xpto, zanzibar"
    lab.dep.gravar_grafo(pid, g)
    assert "xpto" not in next(i for i in falar(lab, pid, cap, pedido)[0] if i["quem"] == "decisao")["desconhecidas"]
