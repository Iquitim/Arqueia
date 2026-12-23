"""O serviço local: quem entra, o que atende e o que nunca faz sozinho (spec 010, parte C)."""

import json
import socket
import threading
import time

import httpx
import pytest

from arqueia.agente import rede
from arqueia.dominio.grafo import Fio
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.familias.tabela import prever as pv
from arqueia.servir import ofertas as of
from arqueia.servir import porta
from arqueia.servir.porta import Servico
from arqueia.servir.registro import POR_MINUTO


@pytest.fixture
def s(lab, tmp_path):
    x = Servico(lab, tmp_path)
    yield x
    x.desligar()


def escolher(s, qual, *tipos):
    pid = galeria.abrir(s.lab, qual)
    l = [o for o in s.ofertas.do_projeto(pid) if not tipos or o.tipo in tipos]
    s.escolher([{"pid": o.pid, "no": o.no} for o in l])
    return pid, l


def cliente(s, **x):
    return httpx.Client(base_url=s.base, headers={"authorization": f"Bearer {s.chaves.chave}", "user-agent": "teste/1"}, timeout=60, trust_env=False, **x)


def ouvindo():
    n = set()
    for p in porta.PORTAS:
        with socket.socket() as q:
            q.settimeout(0.2)
            if q.connect_ex(("127.0.0.1", p)) == 0:
                n.add(p)
    return n


def test_desligado_nao_abre_porta(s, monkeypatch):
    with socket.create_server(("127.0.0.1", 0)) as q:  # uma porta só deste teste: os outros correm ao mesmo tempo e usam as de sempre
        livre = q.getsockname()[1]
    monkeypatch.setattr(porta, "PORTAS", (livre,))
    antes = ouvindo()
    escolher(s, "metodos")
    s.ver()
    assert not s.ligado and ouvindo() == antes
    s.ligar()
    assert s.porta in ouvindo()
    s.desligar()
    assert ouvindo() == antes


def test_sem_nada_escolhido_nao_liga(s):
    with pytest.raises(ErroArqueia, match="Escolha ao menos um"):
        s.ligar()


def test_a_porta_recusa_estranhos(s):
    escolher(s, "metodos")
    s.ligar()
    ch = {"authorization": f"Bearer {s.chaves.chave}"}

    def codigo(**h):
        return httpx.get(f"{s.base}/modelos", headers=h, trust_env=False).status_code

    assert codigo() == 401 and codigo(authorization="Bearer errada") == 401
    assert codigo(**ch) == 200 and codigo(**{"x-api-key": s.chaves.chave}) == 200
    assert codigo(**ch, origin="http://127.0.0.1:3000") == 403 and codigo(**ch, origin="null") == 403  # CA-105: nem com a chave
    assert codigo(**ch, host="maldoso.com") == 403 and codigo(**ch, **{"sec-fetch-site": "cross-site"}) == 403
    antiga = s.chaves.chave
    s.chaves.trocar()
    assert codigo(**ch) == 401 and antiga != s.chaves.chave
    s.pausado = True
    assert codigo(authorization=f"Bearer {s.chaves.chave}") == 503
    s.pausado = False
    r = s.registro.ver()
    assert any(not i["certo"] and "chave" in i["porque"] for i in r) and s.chaves.chave not in str(r) and antiga not in str(r)
    with cliente(s) as c:
        assert c.post("/modelos/x", content=b"x" * (5 << 20)).status_code == 413
        vai = [c.get("/modelos").status_code for _ in range(POR_MINUTO + 1)]
    assert vai[0] == 200 and vai[-1] == 429


def test_tabela_responde_igual_ao_modelo(s):
    _, l = escolher(s, "metodos", "tabela")
    s.ligar()
    o = s.oferece()[0]
    m = s.lab.modelos.no_fluxo(o.pid, o.no)
    caso = {p["coluna"]: p["meio"] if p["tipo"] == "numero" else p["valores"][-1] for p in m.modelo["preparo"]}
    certo, chances = pv.prever(m.modelo, m.estados, [caso, {}])
    with cliente(s) as c:
        r = c.post(f"/modelos/{o.nome}", json=caso).json()
        assert r["resposta"] == certo[0] and list(r["chances"].values()) == pytest.approx(chances[0], abs=1e-5)
        assert [x["resposta"] for x in c.post(f"/modelos/{o.nome}", json=[caso, {}]).json()] == list(certo)
        ruim = c.post(f"/modelos/{o.nome}", json={"inventada": 1})
        assert ruim.status_code == 422 and "inventada" in ruim.json()["mensagem"]
        numero = next(p["coluna"] for p in m.modelo["preparo"] if p["tipo"] == "numero")
        assert "precisa ser um número" in c.post(f"/modelos/{o.nome}", json={numero: "abc"}).json()["mensagem"]
        assert c.post("/modelos/nada", json={}).status_code == 404
        d = c.get("/openapi.json").json()
    assert d["openapi"] == "3.1.0" and set(caso) == set(d["paths"][f"/modelos/{o.nome}"]["post"]["requestBody"]["content"]["application/json"]["schema"]["oneOf"][0]["properties"])
    assert len({x.nome for x in s.oferece()}) == len(l)


@pytest.mark.parametrize("qual", ["licao", "previsoes", "desenhos", "clientes"])
def test_outros_modelos_atendem(s, qual):
    escolher(s, qual)
    pede = {"slm": {"texto": "Era uma vez"}, "decide": {"pedido": "qual vai atrasar"}, "serie": {"quantos": 3}, "tabela": {}, "agente": {"pedido": "oi"}}
    for o in s.oferece():
        if o.impede or o.tipo == "llm":
            continue
        a = pede[o.tipo] if o.tipo in pede else {"tipo": o.esquema["properties"]["tipo"]["enum"][0], "semente": 1}
        assert s.ofertas.usar(o, a, "teste", s.visitas), o.titulo


def test_formato_da_openai(s):
    escolher(s, "licao")
    s.ligar()
    nome = next(o.nome for o in s.oferece() if o.tipo == "slm")
    with cliente(s) as c:
        assert nome in [m["id"] for m in c.get("/v1/models").json()["data"]]
        p = {"model": nome, "messages": [{"role": "user", "content": [{"type": "text", "text": "Era uma vez"}]}], "temperature": 0, "max_tokens": 12}
        r = c.post("/v1/chat/completions", json=p).json()
        assert r["choices"][0]["message"]["content"] and r["usage"]["completion_tokens"] <= 12
        t = c.post("/v1/chat/completions", json={**p, "stream": True}).text
        assert t.endswith("data: [DONE]\n\n") and json.loads(t.split("\n\n")[0][6:])["choices"][0]["delta"]["content"] == r["choices"][0]["message"]["content"]
        assert "error" in c.post("/v1/chat/completions", json={**p, "messages": []}).json()
        assert c.post("/v1/chat/completions", json={**p, "model": "gpt"}).status_code == 404


def test_mcp_com_o_nosso_cliente(s, monkeypatch):
    escolher(s, "metodos", "tabela")
    s.ligar()
    m = rede.McpEndereco(f"{s.base}/mcp")
    m.http.headers["authorization"] = f"Bearer {s.chaves.chave}"
    m.abrir()
    ts = m.ferramentas()
    assert {t["nome"] for t in ts} == {o.nome for o in s.oferece()}
    assert "resposta" in m.chamar(ts[0]["nome"], {})
    with pytest.raises(ErroArqueia, match="Não conheço"):
        m.chamar(ts[0]["nome"], {"nada": 1})
    m.fechar()
    assert any(i["por"] == "MCP" and i["o_que"] == ts[0]["nome"] and i["certo"] for i in s.registro.ver())


def test_a2a_com_o_nosso_cliente_e_sem_tocar_na_conversa(s):
    pid, l = escolher(s, "equipe", "equipe")
    s.ligar()
    a = rede.A2a(f"{s.base}/a2a/{l[0].nome}")
    a.http.headers["authorization"] = f"Bearer {s.chaves.chave}"
    assert a.cartao()["nome"] == l[0].titulo and a.v1
    if s.lab.agente.sugestoes(pid, s.lab.grafo(pid), l[0].no):
        assert a.perguntar("oi")
    a.fechar()
    assert s.lab.agente.ver(pid, l[0].no)["itens"] == []


class Fora:
    """Um agente A2A de mentira, para ver se a permissão é pedida."""

    def __init__(self, *_):
        self.http = None

    def perguntar(self, t):
        return f"de fora: {t}"

    def fechar(self): ...


def com_ferramenta_de_fora(s, monkeypatch):
    from arqueia.dominio.blocos import BLOCOS
    from arqueia.dominio.grafo import No

    pid = galeria.abrir(s.lab, "manha")
    g = s.lab.grafo(pid)
    ag = next(n for n in g.nos if n.tipo == "cap_agente")
    g.fios = [f for f in g.fios if not (f.para == ag.id and g.no(f.de).tipo in ("cap_texto", "llm"))]
    cond = next(n for n in g.filhos(ag.id) if n.tipo == "condutor")
    g.nos.append(No(id="xfora", tipo="a2a", nome="Transportadora", pai=ag.id, params={**BLOCOS["a2a"].params, "endereco": "https://exemplo.test/a2a"}))
    g.fios.append(Fio(de="xfora", para=cond.id))
    s.lab.dep.gravar_grafo(pid, g)
    monkeypatch.setattr(rede, "A2a", Fora)
    f = s.lab.agente.a2a("xfora", "Transportadora", "https://exemplo.test/a2a", [])
    monkeypatch.setattr("arqueia.agente.regras.escolher", lambda t, fs: (next(q for q in fs if q.fora), {"pergunta": t}))
    k = s.lab.agente.apr.chave("usar", pid, "xfora", f.fora, "")
    s.lab.agente.apr.por(k)  # a pessoa já liberou para sempre, na conversa dela
    return pid, ag.id


@pytest.mark.parametrize("sim", [True, False])
def test_quem_vem_de_fora_nunca_usa_sozinho_o_que_pede_permissao(s, monkeypatch, sim):
    pid, ag = com_ferramenta_de_fora(s, monkeypatch)
    o = next(q for q in s.ofertas.do_projeto(pid) if q.no == ag)
    assert not o.impede, o.impede
    out = {}

    def vai():
        try:
            out["r"] = s.ofertas.usar(o, {"pedido": "quanto custa?"}, "programa", s.visitas)["resposta"]
        except ErroArqueia as e:
            out["r"] = e.mensagem

    t = threading.Thread(target=vai)
    t.start()
    fim = time.monotonic() + 10
    while not s.visitas.pedidos() and time.monotonic() < fim:
        time.sleep(0.02)
    p = s.visitas.pedidos()[0]
    assert p["quem"] == "programa" and p["para"] == "https://exemplo.test/a2a" and "r" not in out
    s.visitas.decidir(p["conversa"], p["id"], sim)
    t.join(10)
    assert ("de fora: quanto custa?" in out["r"]) is sim
    assert s.lab.agente.ver(pid, ag)["itens"] == []


def test_sem_resposta_a_permissao_vale_nao(s, monkeypatch):
    monkeypatch.setattr("arqueia.agente.voz.Visita.ESPERA", 0.1)
    pid, ag = com_ferramenta_de_fora(s, monkeypatch)
    o = next(q for q in s.ofertas.do_projeto(pid) if q.no == ag)
    with pytest.raises(ErroArqueia, match="permissão"):
        s.ofertas.usar(o, {"pedido": "quanto custa?"}, "programa", s.visitas)


def test_o_que_sumiu_do_projeto_sai_do_servico(s):
    pid, l = escolher(s, "metodos")
    s.escolher([*s.chaves.escolhas, {"pid": "naoexiste", "no": "x"}, {"pid": pid, "no": "nada"}])
    assert len(s.oferece()) == len(l)
    assert of.Ofertas._nomear([of.Oferta("", "", "", "Árvore", "tabela", ""), of.Oferta("", "", "", "arvore", "tabela", "")])[1].nome == "arvore-2"
