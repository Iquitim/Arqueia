"""A porta do servidor: só entra quem tem a chave, neste endereço e desta origem."""

import json

import pytest
from fastapi.testclient import TestClient

from arqueia.api.app import criar
from arqueia.config import Pastas

BASE = "http://127.0.0.1:4777"


@pytest.fixture
def app(tmp_path):
    a = criar(Pastas(tmp_path), "segredo")
    yield a
    a.state.lab.fechar()


@pytest.fixture
def c(app):
    c = TestClient(app, base_url=BASE, headers={"origin": BASE})
    assert c.get("/entrar?c=segredo", follow_redirects=False).status_code == 303
    return c


def test_sem_chave_de_outro_lugar_ou_com_outro_nome_nao_entra(app, c):
    n = TestClient(app, base_url=BASE)
    assert n.get("/api/projetos").status_code == 403
    assert n.get("/").status_code == 403
    assert n.get("/entrar?c=errada").status_code == 403
    assert c.get("/api/projetos").status_code == 200
    assert c.get("/api/projetos", headers={"host": "malvado.com"}).status_code == 403
    assert c.post("/api/projetos", json={}, headers={"origin": "http://malvado.com"}).status_code == 403
    assert c.get("/api/projetos", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    sem = TestClient(app, base_url=BASE, cookies={"arqueia": "segredo"})
    assert sem.post("/api/projetos", json={}).status_code == 403


def test_cabecalhos_de_protecao(c):
    r = c.get("/api/saude")
    assert "script-src 'self'" in r.headers["content-security-policy"] and "unsafe-eval" not in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cache-control"] == "no-store"
    assert "httponly" in c.get("/entrar?c=segredo", follow_redirects=False).headers["set-cookie"].lower()


def test_do_csv_ao_modelo_explicado(c):
    pid = c.post("/api/projetos", json={"nome": "Meu"}).json()["id"]
    linhas = "\n".join(f"{i % 50};{'azul' if i % 3 else 'verde'};{(i % 50) * 2 + (5 if i % 3 else 0)}" for i in range(300))
    r = c.post(f"/api/projetos/{pid}/dados?tipo=tabela", files={"arquivos": ("dados.csv", f"tamanho;cor;preço\n{linhas}".encode())}).json()
    assert r["previa"]["resumo"]["linhas"] == 300
    nos = [{"id": "t", "tipo": "tabela", "params": {"arquivo": r["arquivo"]}}, {"id": "c", "tipo": "cap_tabela", "params": {"alvo": "preço"}}, *({"id": i, "tipo": t, "pai": "c"} for i, t in (("a", "colunas"), ("b", "arvore"), ("d", "decisao")))]
    g = {"nos": nos, "fios": [{"de": "t", "para": "c"}, {"de": "a", "para": "b"}, {"de": "b", "para": "d"}]}
    s = c.put(f"/api/projetos/{pid}/grafo", json=g).json()
    assert s["c"]["problemas"] == [] and s["c"]["salva"] is None
    m = f"/api/projetos/{pid}/modelos/c"
    assert c.post(f"{m}/calcular").json()["leitura"]["nivel"] == 2

    def ver(**x):
        return c.post(f"{m}/ver", json=x)

    assert ver(qual="rascunho", o="desenho", peca="b").json()["arvore"]["esq"]
    assert c.post(f"{m}/salvar").json() == {"n": 1} == c.post(f"{m}/salvar").json()
    caso = ver(o="caso", caso={"tamanho": 40, "cor": "azul"}).json()
    conta = ver(o="conta", peca="b", caso={"tamanho": 40, "cor": "azul"}).json()
    assert abs(conta["sai"][0] - caso["resposta"]) < 1e-3
    assert len(ver(o="mapa", x="tamanho", y="cor").json()["z"]) == 72
    assert c.post(f"{m}/testar").status_code == 200
    z = c.get(f"{m}/versoes/1/levar/python")
    assert z.status_code == 200 and "attachment" in z.headers["content-disposition"]
    assert ver(o="desenho", peca="nada").status_code == 422
    assert ver(qual="9", o="caso").status_code == 404


def test_transformer_por_dentro_pela_api(c):
    pid = c.post("/api/projetos", json={"exemplo": "licao"}).json()["id"]
    p = c.get(f"/api/projetos/{pid}").json()
    cap = next(n["id"] for n in p["nos"] if n["tipo"] == "cap_texto")
    m = f"/api/projetos/{pid}/modelos/{cap}/ver"
    o = c.post(m, json={"o": "olhar", "texto": "Era uma vez o gato, que perdeu"}).json()
    assert len(o["pedacos"]) == 8 and abs(sum(o["faixas"][1]["atencao"][0][3]) - 1) < 0.01
    for f in o["faixas"]:
        r = c.post(m, json={"o": "conta", "peca": f["id"], "texto": "Era uma vez o gato", "pos": 2})
        assert r.status_code == 200, r.text
    assert c.post(m, json={"o": "escrever", "texto": "Era uma vez", "semente": 1}).json()["texto"]
    corte = c.post(m, json={"o": "olhar", "texto": "Era uma vez", "temperatura": 1, "top_k": 2}).json()
    assert corte["ficaram"] == [2, 2, 2]
    for ruim in ({"temperatura": -1}, {"top_k": -1}, {"top_p": 0}, {"top_p": 1.1}):
        assert c.post(m, json={"o": "escrever", "texto": "Era", **ruim}).status_code == 422
    e = c.post(m, json={"o": "espaco"}).json()
    assert len(e["inicio"]) == len(e["pontos"]) and e["tamanho"][1] > 2 * e["tamanho"][0]
    assert c.get(f"/api/projetos/{pid}/modelos/{cap}/custo").json()["parametros"] > 10_000


def test_executar_transmite_bloco_a_bloco_e_baixa_csv(c):
    pid = c.post("/api/projetos", json={"exemplo": "oficina"}).json()["id"]
    es = [json.loads(l) for l in c.post(f"/api/projetos/{pid}/executar").text.splitlines()]
    assert es[0]["comecou"] and not any("falta" in e for e in es)
    no = next(e["no"] for e in es if e.get("corpo", {}).get("tipo") == "rota")
    r = c.get(f"/api/projetos/{pid}/saida/{no}")
    assert r.text.startswith("\ufefftarefa;")
    z = c.get(f"/api/projetos/{pid}/pacote").content
    assert c.post("/api/projetos/importar", files={"arquivo": ("x.arqueia", z)}).status_code == 200


def test_erros_chegam_com_mensagem_em_portugues(c):
    assert c.get("/api/projetos/naoexiste1").json()["mensagem"] == "Este projeto não existe mais."
    pid = c.post("/api/projetos", json={}).json()["id"]
    r = c.post(f"/api/projetos/{pid}/dados?tipo=tabela", files={"arquivos": ("foto.png", b"123")})
    assert r.status_code == 422 and "CSV" in r.json()["mensagem"]
    assert c.put(f"/api/projetos/{pid}/grafo", json={"nos": [{"id": "../x", "tipo": "tabela"}]}).status_code == 422


def test_janela_de_dados_e_tema(app, c):
    from arqueia.config import tema_guardado

    pid = c.post("/api/projetos", json={"nome": "x"}).json()["id"]
    r = c.post(f"/api/projetos/{pid}/dados?tipo=tabela", files=[("arquivos", ("a.csv", b"nome;qtd\nAna;1\nBia;2\n", "text/csv"))]).json()
    base = f"/api/projetos/{pid}/dados/{r['arquivo']}"
    assert c.get(f"{base}/linhas?ordem=qtd&desce=true").json()["linhas"] == [["Bia", 2], ["Ana", 1]]
    r2 = c.post(f"{base}/conferir", json={"valores": [["1.234,5", "numero"], ["abc", "numero"], ["25/12/2026", "data"]]}).json()
    assert r2[0] == [1234.5, None] and "não é um número" in r2[1][1] and r2[2][0] == "2026-12-25"
    ruim = c.post(f"{base}/salvar?tipo=tabela&so_conferir=true", json={"colunas": [{"de": "nome", "nome": "nome", "tipo": "numero"}]})
    assert ruim.status_code == 422 and "2 valores de nome" in ruim.json()["mensagem"]
    n = c.post(f"{base}/salvar?tipo=tabela", json={"celulas": [[0, 1, "5"]]}).json()
    assert n["arquivo"] != r["arquivo"] and n["previa"]["linhas"][0] == ["Ana", 5]
    assert c.put("/api/tema/escuro").json() == {"ok": True} and tema_guardado(app.state.lab.pastas) == "escuro"
    assert c.put("/api/tema/rosa").status_code == 422
