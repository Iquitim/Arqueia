"""Dados abertos: cada base tem licença, vira o bloco certo e leva a citação junto."""

import io
import json
import zipfile
from datetime import date

import httpx
import pytest

from arqueia.abertos import baixar as bx
from arqueia.abertos.bases import BASES, LICENCAS
from arqueia.abertos.dados import VEM_DE, Dados, catalogo
from arqueia.dominio.blocos import BLOCOS
from arqueia.dominio.grafo import Grafo, No
from arqueia.erros import ErroArqueia
from arqueia.servico import abertos as sa
from test_abertos import cliente_de


def origem(r):
    u = r.url
    if u.host == "datasets-server.huggingface.co":
        ini, n = int(u.params["offset"]), int(u.params["length"])
        return httpx.Response(200, json={"num_rows_total": 250, "rows": [{"row_idx": i, "row": {"text": f"Texto {i} sobre a história de uma cidade à beira do rio, com muitas pontes e um mercado antigo. Fim.", "label": str(i % 3), "inputs": f"Pedido {i}", "targets": f"Resposta {i}"}} for i in range(ini, min(250, ini + n))]})
    if u.host == "api.bcb.gov.br":
        return httpx.Response(200, json=[{"data": f"01/{m:02d}/2025", "valor": f"{m}.5"} for m in range(1, 13)])
    if u.host == "archive.ics.uci.edu":
        b = next(b for b in BASES if b.casa == "uci" and f"/{b.onde}/" in str(u) and b.bloco == "tabela")
        cs = [a for a, _, _ in b.colunas]
        return httpx.Response(200, text="\n".join([",".join(cs), *[",".join(str(i + j) for j in range(len(cs))) for i in range(40)]]))
    return httpx.Response(404)


@pytest.fixture
def dados():
    return Dados(cliente_de(origem), lambda: date(2026, 1, 15))


def test_toda_base_tem_licenca_citacao_e_origem_conhecida():
    assert len({b.id for b in BASES}) == len(BASES) >= 20
    for b in BASES:
        assert b.licenca in LICENCAS and b.citar and b.pagina.startswith("https://") and b.casa in VEM_DE and b.bloco in BLOCOS, b.id
        assert not b.alvo or b.alvo in {n for _, n, _ in b.colunas}, b.id
        assert bx.casa_conhecida(f"https://{VEM_DE[b.casa]}/x"), b.id
    assert json.dumps(catalogo())


@pytest.mark.parametrize("qual", ["aya", "wikipedia", "sentimento", "iris", "vinho", "selic"])
def test_cada_tipo_vira_o_bloco_certo(lab, dados, qual):
    pid = lab.dep.criar("P")
    pid = pid if isinstance(pid, str) else pid["id"]
    r = sa.guardar(lab.dep, pid, dados.trazer(qual, 120))
    b = next(b for b in BASES if b.id == qual)
    f = r["params"]["fonte"]
    assert r["tipo"] == b.bloco and f["licenca"] == LICENCAS[b.licenca].nome and f["citar"] == b.citar and 0 < f["usou"] <= f["total"]
    assert set(r["params"]) <= set(BLOCOS[b.bloco].params)
    assert lab.dep.dado(pid, r["params"]["arquivo"])
    if b.bloco == "tabela":
        assert r["alvo"] == b.alvo and r["previa"]["nomes"][-1] == b.alvo


def test_a_previa_e_a_amostra_se_repetem(dados):
    p = dados.previa("aya")
    assert p["total"] == 250 and p["linhas"]
    a, b = dados.trazer("aya", 120), dados.trazer("aya", 120)
    assert a.usou == 120 and list(a.dado.linhas(0, 9)) == list(b.dado.linhas(0, 9))


def test_origem_fora_do_ar_ou_mudada_explica(monkeypatch):
    monkeypatch.setattr("arqueia.abertos.dados.time.sleep", lambda _: None)
    with pytest.raises(ErroArqueia, match="resposta 404"):
        Dados(cliente_de(lambda _: httpx.Response(404))).trazer("iris")
    with pytest.raises(ErroArqueia, match="ocupada"):
        Dados(cliente_de(lambda _: httpx.Response(503))).trazer("iris")
    with pytest.raises(ErroArqueia, match="formato que a Arqueia não esperava"):
        Dados(cliente_de(lambda _: httpx.Response(200, text="a,b\n1,2"))).trazer("iris")


def test_a_citacao_viaja_no_projeto_e_nao_pede_outro_treino(lab, dados):
    from arqueia.exemplos import galeria

    pid = galeria.abrir(lab, "central")
    g = lab.grafo(pid)
    cap = next(n for n in g.nos if n.tipo == "cap_tabela")
    antes = g.assinatura(cap.id)
    t = next(n for n in g.nos if n.tipo == "tabela" and any(f.de == n.id and f.para == cap.id for f in g.fios))
    t.params["fonte"] = {"nome": "Base", "licenca": "CC BY 4.0", "citar": "Alguém (2020)."}
    assert g.assinatura(cap.id) == antes
    lab.dep.gravar_grafo(pid, g)
    assert lab.grafo(pid).no(t.id).params["fonte"]["citar"] == "Alguém (2020)."


def test_projeto_antigo_sem_fonte_continua_abrindo():
    g = Grafo(nos=[No(id="t", tipo="tabela", params={"arquivo": None}), No(id="l", tipo="llm", params={"modelo": "qwen3:4b"})]).conferir_forma()
    assert g.no("t").params["fonte"] is None and g.no("l").params == {"modelo": "qwen3:4b", "ajuste": "", "pensar": False}


def test_o_zip_da_fala_nao_e_usado_como_caminho():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("../x", "x")
    with pytest.raises(ErroArqueia):
        Dados(cliente_de(lambda _: httpx.Response(200, content=b.getvalue()))).trazer("fala")
