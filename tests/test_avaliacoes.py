"""Avaliar as respostas do agente: guardar, rever, levar para o treino e provar com o que ficou reservado."""

import json

import pytest
from fastapi.testclient import TestClient

from arqueia.agente import troca
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import decidir as dc
from arqueia.servico import avaliacoes as av
from test_agente import central, falar, regras  # noqa: F401 (são preparações do pytest)
from test_decidir import decisor

ESTUDO = [p for p in (f"cadê a turma número {i}" for i in range(60)) if not av.da_prova(p)]
PROVA = [p for p in (f"cadê a turma número {i}" for i in range(60)) if av.da_prova(p)]


def avaliar(lab, pid, cap, i, **x):
    return lab.agente.avaliar(pid, lab.grafo(pid), cap, i, x or None)


def por(lab, pid, cap, pedido, **x):
    return lab.avaliacoes.por(pid, cap, {"pedido": pedido, "decidiu": "Rota do dia", "nucleo": "slm", **x})


def test_um_clique_avalia_e_outro_desfaz(lab, central):  # noqa: F811
    pid, cap = central
    i = falar(lab, pid, cap, "qual a ordem das visitas?")[0][-1]["i"]
    assert avaliar(lab, pid, cap, i, gostou=True)["gostou"] is True
    (a,) = lab.avaliacoes.lista(pid, cap)
    assert a["certo"] == a["decidiu"] == "Rota do dia" and a["nucleo"] == "slm" and a["resposta"]
    avaliar(lab, pid, cap, i, gostou=False, motivo="bloco", certo_bloco="Entregadores")
    (a,) = lab.avaliacoes.lista(pid, cap)  # avaliar de novo troca, não soma
    assert a["certo"] == "Entregadores" and not a["gostou"]
    lab.agente.conversas.clear()
    assert lab.agente.ver(pid, cap)["itens"][-1]["avaliou"]["certo_bloco"] == "Entregadores"
    assert avaliar(lab, pid, cap, i) is None and lab.avaliacoes.lista(pid, cap) == []
    with pytest.raises(ErroArqueia, match="não está mais ligado"):
        avaliar(lab, pid, cap, i, gostou=False, certo_bloco="Inventado")


def test_vale_tambem_sem_nucleo(lab, regras):  # noqa: F811
    pid, cap = regras
    i = falar(lab, pid, cap, "Mostre a Rota do dia")[0][-1]["i"]
    avaliar(lab, pid, cap, i, gostou=True)
    assert lab.avaliacoes.lista(pid, cap)[0]["nucleo"] == "regras" and lab.avaliacoes.lista(pid, cap)[0]["decidiu"] == "Rota do dia"
    with pytest.raises(ErroArqueia, match="não é um SLM"):
        lab.agente.levar(pid, lab.grafo(pid), cap, None)


def test_o_que_cada_avaliacao_ensina():
    base = {"decidiu": "A", "gostou": False}
    assert av.certo({**base, "gostou": True}) == "A" and av.certo(base) == ""
    assert av.certo({**base, "motivo": "bloco", "certo_bloco": "B"}) == "B" and av.certo({**base, "motivo": "bloco"}) == ""
    assert av.certo({**base, "motivo": "valor", "certo_valor": "12"}) == "A"  # o bloco estava certo


def test_reserva_depende_so_do_pedido():
    assert 5 <= len(PROVA) <= 20 and av.da_prova(PROVA[0].upper() + "?")


def test_reservado_nunca_e_estudado(lab, central):  # noqa: F811
    """CA-72, inclusive quando o mesmo pedido já estava entre os exemplos."""
    pid, cap = central
    n, _ = decisor(lab, pid)
    fonte = lab.grafo(pid).fonte(n.id)
    com = av.acrescentar(lab.modelos.tabela(pid, fonte), [(PROVA[1], "Entregadores", "molde Entregadores 1")])
    t = Tabela.de_dicts([dict(zip(dc.COLUNAS, l, strict=True)) for l in dc.linhas(com)], 200)
    for p in (*PROVA, *ESTUDO[:6]):
        por(lab, pid, cap, p, gostou=False, motivo="bloco", certo_bloco="Entregadores")
    por(lab, pid, cap, "me mostre o trajeto", gostou=True)
    novo, conta = lab.avaliacoes.levar(pid, cap, None, t)
    assert conta["prova"] == len(PROVA) + av.da_prova("me mostre o trajeto") and conta["estudo"] + conta["prova"] == len(PROVA) + 7
    c, _, partes = dc.corpus(dc.linhas(novo), "palavra", 900, 24)
    vistos = {dc.limpar(l[0]) for p in partes for l in p}
    assert not vistos & {dc.limpar(p) for p in PROVA} and {dc.limpar(p) for p in ESTUDO[:6]} <= vistos
    quantos = [l[0] for l in partes[0]]
    assert quantos.count(ESTUDO[0]) == dc.PESOS[dc.CORRECAO] == 6 and dc.PESOS[dc.ACERTO] == 3
    if not av.da_prova("me mostre o trajeto"):
        assert quantos.count("me mostre o trajeto") == 3


def test_levar_editar_e_levar_de_novo(lab, central):  # noqa: F811
    pid, cap = central
    n, _ = decisor(lab, pid)
    a = por(lab, pid, cap, ESTUDO[0], gostou=False, motivo="bloco", certo_bloco="Entregadores")
    sem = por(lab, pid, cap, ESTUDO[1], gostou=False)

    def linhas():
        return [l for l in dc.linhas(lab.modelos.tabela(pid, lab.grafo(pid).fonte(n.id))) if l[0] == ESTUDO[0]]

    assert linhas() == []
    r = lab.agente.levar(pid, lab.grafo(pid), cap, None)
    assert (r["estudo"], r["sem_bloco"]) == (1, 1) and linhas() == [(ESTUDO[0], "Entregadores", dc.CORRECAO)]
    assert [q["usado"] for q in lab.avaliacoes.lista(pid, cap)] == [True, False]
    with pytest.raises(ErroArqueia, match="Só o bloco certo"):
        lab.agente.levar(pid, lab.grafo(pid), cap, None)
    assert lab.avaliacoes.mudar(pid, cap, a["id"], {"certa_resposta": "x"})["usado"]
    assert not lab.avaliacoes.mudar(pid, cap, a["id"], {"certo_bloco": "Demanda da semana"})["usado"]
    lab.agente.levar(pid, lab.grafo(pid), cap, [a["id"]])
    assert linhas() == [(ESTUDO[0], "Demanda da semana", dc.CORRECAO)]  # troca, não repete
    fora = lab.avaliacoes.tirar(pid, cap, [a["id"], sem["id"]])
    assert lab.avaliacoes.lista(pid, cap) == [] and len(fora) == 2
    lab.avaliacoes.devolver(pid, cap, fora)
    assert [q["id"] for q in lab.avaliacoes.lista(pid, cap)] == [a["id"], sem["id"]]


def test_antes_e_depois_nos_reservados(lab, central):  # noqa: F811
    pid, cap = central
    n, _ = decisor(lab, pid)
    lab.dep.guardar_versao(pid, n.id, {k: v for k, v in lab.modelos.ficha(pid, n.id, 1).items() if k not in ("n", "criado", "sha256")}, lab.dep.pesos(pid, n.id, 1))
    assert lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)["prova"] == {"total": 0, "minimo": 10, "versoes": []}
    for p in PROVA:
        por(lab, pid, cap, p, gostou=False, motivo="bloco", certo_bloco="Entregadores")
    lab.dep.usar(pid, n.id, 2)
    q = lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)["prova"]
    assert q["total"] == len(PROVA) and [(v["n"], v["uso"]) for v in q["versoes"]] == [(1, False), (2, True)]
    assert q["versoes"][0]["certos"] == q["versoes"][1]["certos"]


def test_csv_nao_vira_formula(lab, central):  # noqa: F811
    pid, cap = central
    por(lab, pid, cap, "=SOMA(A1:A9)", gostou=False, certa_resposta="@x; com ponto e vírgula")
    t = lab.avaliacoes.csv(pid, cap)
    assert "'=SOMA" in t and '"\'@x; com' in t


def test_vao_no_arquivo_do_projeto_e_o_estragado_nao_derruba(lab, central):  # noqa: F811
    pid, cap = central
    por(lab, pid, cap, "oi", gostou=True)
    copia = lab.dep.importar(lab.dep.exportar(pid))
    assert lab.avaliacoes.lista(copia, cap)[0]["pedido"] == "oi" and lab.avaliacoes.quantas(copia) == 1
    f = lab.dep.pasta(copia) / "dados" / av.ARQUIVO
    f.write_text(json.dumps({cap: [{"pedido": 5}, 7, {"id": "a", "pedido": "x", "gostou": "sim"}]}), encoding="utf-8")
    assert lab.avaliacoes.lista(copia, cap) == []


def test_rotas(tmp_path):
    app = criar(Pastas(tmp_path), "k")
    h = {"origin": "http://127.0.0.1"}
    with TestClient(app, base_url="http://127.0.0.1", cookies={"arqueia": "k"}, headers=h) as c:
        pid = c.post("/api/projetos", json={"exemplo": "oficina"}).json()["id"]
        cap = next(n["id"] for n in c.get(f"/api/projetos/{pid}").json()["nos"] if n["tipo"] == "cap_agente")
        base = f"/api/projetos/{pid}/agente/{cap}"
        a = app.state.lab.avaliacoes.por(pid, cap, {"pedido": "oi", "gostou": True, "decidiu": "Conversar"})
        r = c.get(f"{base}/avaliacoes").json()
        assert r["itens"][0]["id"] == a["id"] and r["nucleo"] == "slm" and "Conversar" in r["opcoes"]
        assert c.patch(f"{base}/avaliacoes/{a['id']}", json={"gostou": False, "motivo": "resposta"}).json()["motivo"] == "resposta"
        assert c.patch(f"{base}/avaliacoes/{a['id']}", json={"motivo": "outro"}).status_code == 422
        assert "não gostei" in c.get(f"{base}/avaliacoes/csv").content.decode("utf-8-sig")
        fora = c.post(f"{base}/avaliacoes/excluir", json={"ids": [a["id"]]}).json()["itens"]
        assert c.post(f"{base}/avaliacoes/devolver", json={"itens": fora}).json()["ok"]
        assert c.get(f"/api/projetos/{pid}/arquivo").json()["avaliacoes"] == 1
        assert c.post(f"{base}/avaliar/99", json={"gostou": True}).status_code == 422
        for q in ("texto", "instrucao", "decisao", "imagem", "som", "video"):
            assert c.get(f"/api/modelos-de-dados/{q}").status_code == 200


def test_desfazer_no_canvas_devolve_a_avaliacao(lab, central):  # noqa: F811
    """Ctrl+Z tira a avaliação dos exemplos. Ela precisa voltar a poder ser levada."""
    pid, cap = central
    g = lab.grafo(pid)
    antes = dict(g.fonte(g.nucleo(cap).id).params)
    lab.avaliacoes.por(pid, cap, {"fala": "f9", "pedido": "me diz a rota aí", "resposta": "x", "decidiu": "Rota do dia", "nucleo": "slm", "gostou": True})
    r = lab.agente.levar(pid, lab.grafo(pid), cap, None)
    assert lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)["itens"][0]["usado"]
    lab.agente.mudar_no(pid, r["mudou"]["no"], antes)
    assert not lab.agente.ver_avaliacoes(pid, lab.grafo(pid), cap)["itens"][0]["usado"]
    assert lab.agente.levar(pid, lab.grafo(pid), cap, None)["mudou"]


# ---------------------------------------------------------------- trocar de versão
def _copia(lab, pid, cap, prova):
    """Outra versão com os mesmos pesos, mas com as respostas de prova que o teste quer."""
    f = json.loads(json.dumps(lab.modelos.ficha(pid, cap, 1)))
    f["modelo"]["decisoes"]["prova"] = prova
    return lab.dep.guardar_versao(pid, cap, {k: v for k, v in f.items() if k not in ("n", "criado", "sha256")}, lab.dep.pesos(pid, cap, 1))


def test_versao_nova_so_entra_se_nao_for_pior(lab, central):  # noqa: F811
    pid, cap = central
    n, m = decisor(lab, pid)
    g, uso = lab.grafo(pid), lambda: lab.dep.ler(pid)["usos"][n.id]
    casos = m.decisoes["prova"]
    assert len(casos) > 100 and lab.agente.ver_avaliacoes(pid, g, cap)["troca"] is None
    certos = [i for i, c in enumerate(casos) if c[1] == c[2]]
    pior = _copia(lab, pid, n.id, [[p, r, "Outra"] if i in certos[:3] else [p, r, d] for i, (p, r, d) in enumerate(casos)])
    r = troca.trocar(lab.modelos, lab.avaliacoes, pid, g, cap, pior)
    assert not r["usou"] and uso() == 1 and r["contra"]["acaso"] and [len(r["contra"][k]) for k in ("melhorou", "piorou")] == [0, 3]
    q = lab.agente.ver_avaliacoes(pid, g, cap)["troca"]
    assert (q["de"], q["para"], q["antes"] - q["depois"]) == (1, pior, 3)
    igual = _copia(lab, pid, n.id, casos)
    assert troca.trocar(lab.modelos, lab.avaliacoes, pid, g, cap, igual)["usou"] and uso() == igual
    sem = _copia(lab, pid, n.id, [])
    r = troca.trocar(lab.modelos, lab.avaliacoes, pid, g, cap, sem)
    assert not r["usou"] and r["contra"]["total"] == 0  # sem prova em comum, quem decide é a pessoa


def test_acaso_vem_do_teste_do_sinal():
    assert troca.sorteio(0, 0) == troca.sorteio(3, 3) == 1.0
    assert troca.sorteio(1, 9) == pytest.approx(22 / 1024) and troca.sorteio(5, 0) == pytest.approx(1 / 16)
