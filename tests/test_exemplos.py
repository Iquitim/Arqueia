"""Todo exemplo abre, todos os blocos entregam resultado, e o que vai para fora prevê igual."""

import io
import json
import subprocess
import sys
import time
import zipfile
from datetime import date, timedelta

import numpy as np
import pytest

from arqueia.agente.ferramentas import montar as montar_ferramentas
from arqueia.dominio.grafo import Fio
from arqueia.exemplos import dados, galeria
from arqueia.exportar.pacote import montar
from arqueia.familias.tabela import prever as pv
from test_agente import falar


@pytest.mark.parametrize("qual", galeria.EXEMPLOS)
def test_exemplo_inteiro_funciona(lab, tmp_path, qual):
    pid = galeria.abrir(lab, qual)
    g = lab.grafo(pid)
    for c in g.nos:
        if c.bloco.familia:
            assert g.problemas(c.id) == [], c.rotulo
        if c.bloco.familia in ("texto", "tabela", "serie"):
            assert lab.dep.ler(pid)["usos"].get(c.id) == 1, f"{c.rotulo} sem modelo pronto"
            assert lab.modelos.versoes(pid, c.id)[0]["leitura"]["nivel"] >= (0 if qual == "previsoes" else 1), c.rotulo
    eventos = list(lab.fluxo.executar(pid, g))
    json.dumps(eventos, allow_nan=False)
    faltas = [e for e in eventos if "falta" in e]
    assert not faltas
    fim = {e["no"] for e in eventos if "linha" in e}
    assert fim == {n.id for n in g.nos if not n.pai}
    for c in g.nos:
        if c.bloco.familia in ("texto", "tabela", "serie"):
            exportado_roda_fora(lab, pid, c, tmp_path)
            break


def exportado_roda_fora(lab, pid, c, tmp_path):
    """Extrai o zip e usa em outro Python, sem a Arqueia no caminho."""
    m = lab.modelos.no_fluxo(pid, c.id)
    pasta = tmp_path / "fora"
    with zipfile.ZipFile(io.BytesIO(montar(m.ficha, lab.dep.pesos(pid, c.id, 1)))) as z:
        z.extractall(pasta)
    prog = pasta / ("escrever.py" if m.fam == "texto" else "usar.py")
    assert "arqueia" not in "".join(l for f in pasta.glob("*.py") for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(("import ", "from ")))
    args = {"texto": ["0"] if m.fam == "texto" and m.midia else ["Era uma vez"], "tabela": [], "serie": ["3"]}[m.fam]
    r = subprocess.run([sys.executable, "-X", "utf8", str(prog), *args], capture_output=True, text=True, encoding="utf-8", cwd=tmp_path, timeout=60)
    assert r.returncode == 0 and r.stdout.strip(), r.stderr
    if m.fam == "serie":
        np.testing.assert_allclose([float(x) for x in r.stdout.split()], m.modelo["frente"][:3], atol=1e-3)
    if m.fam == "tabela":
        casos = json.loads((pasta / "exemplo.json").read_text(encoding="utf-8"))
        assert r.stdout.split()[0] == str(pv.prever(m.modelo, m.estados, casos)[0][0])


def test_escrita_exportada_e_identica(lab, tmp_path):
    from arqueia.exportar import escrever as fora
    from arqueia.familias.texto.modelo import ModeloTexto

    r = np.random.default_rng(0)
    for pos, norma, ativ in (("aprendida", "antes", "gelu"), ("rotativa", "depois", "swiglu"), ("sem", "sem", "relu")):
        tipos = [("tokenizador", {}), ("embedding", {"d": 16, "posicao": pos}), ("atencao", {"cabecas": 2, "atalho": True, "norma": norma}), ("densa", {"expansao": 2, "ativacao": ativ, "atalho": False, "norma": norma}), ("vizinhanca", {"janela": 3, "atalho": True, "norma": norma}), ("norma", {}), ("proxima", {"divide": pos != "sem"})]
        ps = [{"id": f"p{i}", "tipo": t, "params": a, "de": [f"p{i - 1}"] if i else []} for i, (t, a) in enumerate(tipos)]
        m = ModeloTexto(ps, 30, 12, 3)
        ids = r.integers(1, 30, 9)
        np.testing.assert_allclose(fora.notas({"pecas": ps}, m.w, ids), m.ida(ids[None])[0], atol=2e-5)


def test_central_decide_de_verdade(lab):
    pid = galeria.abrir(lab, "central")
    g = lab.grafo(pid)
    s = {g.no(e["no"]).rotulo: e for e in lab.fluxo.executar(pid, g) if "linha" in e}
    esc = s["Entregar primeiro"]["corpo"]
    assert esc["otima"] and esc["usado"] <= 240 and esc["valor"] >= esc["simples"]
    assert s["Rota do dia"]["tabela"]["n"] == len(esc["quais"])
    a = s["Avisar clientes"]
    assert a["corpo"]["conferidos"] >= 0.9 * a["tabela"]["n"] > 0


def test_testar_metodos_poe_todos_na_mesma_prova(lab):
    pid = galeria.abrir(lab, "preco")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.nome == "Regressão")
    r = lab.modelos.testar_metodos(pid, g, cap)
    assert len(r) == 7 and sum(q["meu"] for q in r) == 1
    assert "Bayes só responde" in next(q["falta"] for q in r if q["tipo"] == "bayes")
    assert all("contra" in q for q in r if "erro" in q and not q["meu"])


def test_datas_dos_exemplos_partem_de_hoje(monkeypatch):
    fixas = dados.movimento()
    assert fixas.col["dia"][-1] == "2026-12-20"
    for i in range(365):
        agora = date(2027, 1, 1) + timedelta(i)
        monkeypatch.setenv("ARQUEIA_HOJE", agora.isoformat())
        for t, antes in ((dados.movimento(), fixas), (dados.loja(400), None)):
            fim = date.fromisoformat(str(t.col["dia"][-1]))
            assert 0 < (agora + timedelta(1) - fim).days <= 7
            if antes:
                assert (fim - date(2026, 12, 20)).days % 7 == 0 and (t.col["pedidos"] == antes.col["pedidos"]).all()


@pytest.mark.parametrize("agora", ["2027-01-03", "2027-01-04", "2027-03-01", "2027-07-15", "2027-12-31"])
def test_amanha_existe_em_qualquer_dia(lab, monkeypatch, agora):
    """CA-92: a data e o número conferem com a linha da tabela."""
    monkeypatch.setenv("ARQUEIA_HOJE", agora)
    pid = galeria.abrir(lab, "central")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.tipo == "cap_agente")
    itens, _ = falar(lab, pid, cap, "quantos entregadores preciso amanhã?")
    amanha = (date.fromisoformat(agora) + timedelta(1)).isoformat()
    t = next(f.dado for f in montar_ferramentas(pid, g, cap, lab.fluxo, lambda *_: None)[0] if f.rotulo == "Entregadores")
    pessoas = t.col["pessoas"][t.col["período"].tolist().index(amanha)]
    assert itens[-1]["fonte"] == "Entregadores" and f"pessoas: {pessoas:g} (período: {amanha}" in itens[-1]["texto"], itens[-1]["texto"]
    antes = lab.modelos.tabela(pid, next(n for n in g.nos if n.tipo == "serie")).col["dia"][-1]
    monkeypatch.setenv("ARQUEIA_HOJE", "2029-01-01")
    lab.modelos.tabelas.d.clear()
    assert lab.modelos.tabela(pid, next(n for n in lab.grafo(pid).nos if n.tipo == "serie")).col["dia"][-1] == antes  # projeto criado não muda


# ---------------------------------------------------------------- equipes prontas
def equipe_de(lab, qual):
    pid = galeria.abrir(lab, qual)
    g = lab.grafo(pid)
    return pid, g, next(n.id for n in g.nos if n.tipo == "cap_equipe")


def quem(lab, pid, cap, item):
    return [p["nome"] for p in lab.agente.linha(pid, cap).corrida(item["equipe"]["r"])]


@pytest.mark.parametrize(("qual", "pedido", "trabalham", "diz"), [
    ("equipe", "quem atende o Norte?", ["Coordenador", "Pessoas"], "Carla"), ("equipe", "qual a rota de hoje?", ["Coordenador", "Entregas"], "ordem"), ("equipe", "qual a capital da França?", ["Coordenador"], "Não sei"),
    ("manha", "bom dia, como está o dia?", ["Previsão", "Escala", "Tarefas"], "Tarefas"),
    ("retencao", "qual o risco com reclamações 4 e meses 2?", ["Análise", "Oferta"], "oferta"), ("retencao", "qual o risco com reclamações 0 e meses 40?", ["Análise", "Acompanhamento"], "acompanhar"),
])
def test_equipe_pronta_segue_o_caminho_certo(lab, qual, pedido, trabalham, diz):
    pid, g, e = equipe_de(lab, qual)
    assert not [a for a in lab.modelos.situacao(pid, g)[e]["equipe"]["avisos"] if a["grave"]]
    fim = falar(lab, pid, e, pedido)[0][-1]
    assert quem(lab, pid, e, fim) == trabalham and diz in fim["texto"], fim["texto"]


def test_sequencia_so_com_slm(lab):
    """CA-95: cada um com a sua parte, e a resposta traz as duas."""
    pid, g, e = equipe_de(lab, "equipe")
    por = {g.agente_de(p).rotulo: p for p in g.filhos(e) if p.tipo == "membro"}
    pontas = {p.tipo: p.id for p in g.filhos(e) if p.tipo != "membro"}
    a, b = por["Entregas"], por["Pessoas"]
    a.params["tarefa"], b.params["tarefa"] = "qual a rota de hoje?", "quem atende o Norte?"
    dentro = {p.id for p in g.filhos(e)}
    g.nos = [n for n in g.nos if n is not por["Coordenador"]]
    g.fios = [f for f in g.fios if f.de not in dentro] + [Fio(de=pontas["chegada"], para=a.id), Fio(de=a.id, para=b.id), Fio(de=b.id, para=pontas["entrega"])]
    g.no(e).params["forma"] = "sequencia"
    lab.dep.gravar_grafo(pid, g)
    fim = falar(lab, pid, e, "resumo")[0][-1]
    assert quem(lab, pid, e, fim) == ["Entregas", "Pessoas"] and "ordem" in fim["texto"] and "Carla" in fim["texto"]


def test_a_prova_pronta_mostra_onde_a_equipe_ganha_e_onde_nao_compensa(lab):
    """CA-98, só com SLM: ela ganha de um agente que só conhece um assunto, e não acerta mais do que ele no assunto dele."""
    pid, g, e = equipe_de(lab, "equipe")
    sozinho = next(n.id for n in g.nos if n.rotulo == "Entregas" and n.tipo == "cap_agente")
    casos = [(q["pedido"], q["esperado"]) for q in g.no(e).params["prova"]]

    def provar(cs):
        lab.agente.provas.comecar(pid, g, e, cs, sozinho)
        fim = time.monotonic() + 30
        while (v := lab.agente.provas.ver(pid, g, e))["anda"] and time.monotonic() < fim:
            time.sleep(0.01)
        assert not v["erro"], v["erro"]
        return v["ultima"]

    tudo, dele = provar(casos), provar([c for c in casos if c[1] in ("ordem", "chance de sim")])
    assert tudo["equipe"]["certos"] == len(casos) and tudo["so"]["certos"] == 2 and tudo["veredito"]["quem"] == "equipe"
    assert dele["equipe"]["certos"] == dele["so"]["certos"] == 2 and dele["veredito"]["quem"] == "empate"
