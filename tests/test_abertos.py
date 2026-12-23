"""Modelos abertos: downloads que se conferem, selos que batem com a conta e nada na rede sem um clique."""

import hashlib
import socket
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from arqueia.abertos import baixar as bx
from arqueia.abertos import fichas, maquina, relatorio
from arqueia.abertos.maquina import Placa
from arqueia.abertos.modelos import ABERTO, Abertos
from arqueia.api.app import criar
from arqueia.config import Pastas
from arqueia.dominio.grafo import Fio, No
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria

GB = 2**30
DADO = bytes(range(256)) * 12_000
SOMA = hashlib.sha256(DADO).hexdigest()
URL = "https://huggingface.co/x/y.gguf"


def cliente_de(f):
    """O cliente de verdade, com as mesmas travas, e uma internet de mentira por baixo."""

    def abrir():
        c = bx.cliente()
        c._transport, c._mounts = httpx.MockTransport(f), {}
        return c

    return abrir


def servir(r, ate=None, dado=DADO):
    ini = int(r.headers["range"].split("=")[1].split("-")[0]) if "range" in r.headers else 0
    fim = min(len(dado), ini + ate) if ate else len(dado)
    return httpx.Response(206 if ini else 200, content=dado[ini:fim], headers={"content-range": f"bytes {ini}-{fim - 1}/{len(dado)}"} if ini else {})


def baixa(tmp_path, sha=SOMA):
    return bx.Baixa("x", "X", [bx.Arquivo(URL, tmp_path / "y.gguf", len(DADO), sha)])


def esperar(b, *estados):
    for _ in range(400):
        if b.estado in estados:
            return
        time.sleep(0.02)
    raise AssertionError(f"ficou em {b.estado}: {b.motivo}")


# ---------------------------------------------------------------- downloads
def test_download_cortado_continua_de_onde_parou(tmp_path):
    pedidos = []

    def f(r):
        pedidos.append(r.headers.get("range"))
        return servir(r, 1_000_000)

    b = baixa(tmp_path)
    b.rodar(cliente_de(f))
    assert b.estado == "concluído" and (tmp_path / "y.gguf").read_bytes() == DADO
    assert pedidos == [None, "bytes=1000000-", "bytes=2000000-", "bytes=3000000-"]


def test_um_byte_trocado_e_recusado(tmp_path):
    torto = bytearray(DADO)
    torto[-1] ^= 1
    b = baixa(tmp_path)
    b.rodar(cliente_de(lambda r: servir(r, dado=bytes(torto))))
    assert b.estado == "falhou" and "não é igual ao original" in b.motivo and not list(tmp_path.iterdir())


def test_a_internet_cai_e_depois_o_download_continua(tmp_path, monkeypatch):
    monkeypatch.setattr(bx, "ESPERA", 0)
    fora = [False]

    def f(r):
        if fora[0]:
            raise httpx.ConnectError("sem internet")
        fora[0] = True
        return servir(r, 500_000)

    b = baixa(tmp_path)
    b.rodar(cliente_de(f))
    assert b.estado == "falhou" and "use Continuar" in b.motivo and (tmp_path / "y.gguf.parte").stat().st_size == 500_000
    b = baixa(tmp_path)
    b.rodar(cliente_de(servir))
    assert b.estado == "concluído" and (tmp_path / "y.gguf").read_bytes() == DADO


@pytest.mark.parametrize("url", ["http://huggingface.co/x", "https://huggingface.co.malvado.com/x", "https://malvado.com/huggingface.co", "https://eu@huggingface.co/x", "file:///c:/x"])
def test_so_as_casas_conhecidas(url):
    assert not bx.casa_conhecida(url)
    with pytest.raises(ErroArqueia, match="lista de origens"):
        bx.Baixas().comecar(bx.Baixa("x", "X", [bx.Arquivo(url, None, 1, "")]))


def test_redirecionamento_para_fora_e_recusado(tmp_path):
    b = baixa(tmp_path)
    b.rodar(cliente_de(lambda r: httpx.Response(302, headers={"location": "https://malvado.com/y.gguf"})))
    assert b.estado == "falhou" and "malvado.com" in b.motivo


# ---------------------------------------------------------------- o catálogo e o computador
def test_o_catalogo_esta_completo_e_so_tem_licencas_livres():
    arqs = fichas.arquivos()
    assert set(arqs) == set(fichas.FICHAS) == set(fichas.medidas())
    for q in arqs.values():
        assert q["licenca"] in fichas.LICENCAS
        assert len(q["rev"]) == 40 and all(len(a["sha256"]) == 64 and a["tamanho"] > 0 and a["nome"].endswith(".gguf") for a in q["arquivos"])
        assert all(not a["nome"].endswith((".bin", ".pt", ".pkl", ".py")) for a in q.get("original", {}).get("arquivos", []))  # nada que execute código ao abrir


def maq(memoria, placa=0, nome="NVIDIA GeForce RTX 5070"):
    return maquina.Maquina("CPU", 8, memoria * GB, memoria * GB // 2, [maquina.Placa("Vulkan0", nome, placa * GB, placa * GB, True)] if placa else [], 500 * GB)


def niveis(ab, monkeypatch, m):
    monkeypatch.setattr(ab, "maquina", lambda _=False: m)
    return {q["id"]: q["arquivos"][0]["selo"] for q in ab.ver()["modelos"]}


def test_o_selo_muda_com_o_computador_e_o_motivo_bate(lab, monkeypatch):
    ab = lab.abertos
    a8, a16, a64, p12 = (niveis(ab, monkeypatch, m) for m in (maq(8), maq(16), maq(64), maq(32, 12)))
    assert a8["granite-4-350m"]["nivel"] == "bem" and a8["gemma4-12b"]["nivel"] == a8["qwen38-27b"]["nivel"] == "nao"
    assert a16["qwen38-27b"]["nivel"] == "nao" and a64["qwen38-27b"]["nivel"] == "devagar"
    assert p12["ministral3-8b"]["nivel"] == "bem" and p12["ministral3-8b"]["onde"] == "placa" and a64["ministral3-8b"]["onde"] == "processador"
    assert p12["qwen38-27b"]["onde"] == "dividido"
    s = p12["ministral3-8b"]
    assert bx.gb(s["pede"]) in s["motivo"] and "12,0 GB" in s["motivo"] and s["estimativa"]


def test_depois_de_medido_vale_a_velocidade_de_verdade(lab, monkeypatch):
    ab = lab.abertos
    ref = f"{ABERTO}ministral3-8b/{fichas.arquivos()['ministral3-8b']['arquivos'][0]['nome']}"
    ab.pref.d["medidos"][ref] = 3.0
    s = niveis(ab, monkeypatch, maq(32, 12))["ministral3-8b"]
    assert s["nivel"] == "devagar" and not s["estimativa"] and "3 tokens por segundo" in s["motivo"]


def test_o_selo_do_treino_escolhe_a_tecnica():
    p = (9700 << 20, 5100 << 20, 3_400_000_000)
    assert [(s["tecnica"], s["onde"]) for s in (maquina.selo_treino(maq(32, 12), *p), maquina.selo_treino(maq(32, 8), *p), maquina.selo_treino(maq(64), *p), maquina.selo_treino(maq(64, 16, "AMD Radeon RX 7800"), *p))] == [("lora", "placa"), ("qlora", "placa"), ("lora", "processador"), ("lora", "processador")]
    assert maquina.selo_treino(maq(8), *p)["nivel"] == "nao"


def test_com_o_catalogo_aberto_nada_sai_do_computador(tmp_path, monkeypatch):
    app = criar(Pastas(tmp_path), "s")
    c = TestClient(app, base_url="http://127.0.0.1:4777", headers={"origin": "http://127.0.0.1:4777"})
    c.get("/entrar?c=s", follow_redirects=False)
    foi, liga = [], socket.socket.connect

    def conectar(self, onde):
        foi.append(onde[0] if isinstance(onde, tuple) else onde)
        return liga(self, onde)

    monkeypatch.setattr(socket.socket, "connect", conectar)
    monkeypatch.setattr(socket, "getaddrinfo", lambda h, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", a[0] if a else 0))] if h in ("127.0.0.1", "localhost") else pytest.fail(f"procurou {h}"))
    for r in ("modelos", "dados", "baixas", "llm?ref=aberto:qwen35-4b/x", "treino"):
        assert c.get(f"/api/abertos/{r}").status_code == 200, r
    assert set(foi) <= {"127.0.0.1", "localhost", "::1"}  # só o Ollama deste computador
    app.state.lab.fechar()


# ---------------------------------------------------------------- arquivos da pessoa e pasta
def test_gguf_proprio_entra_na_lista_e_nunca_e_apagado(lab, tmp_path):
    ruim, bom = tmp_path / "ruim.gguf", tmp_path / "Meu modelo.gguf"
    ruim.write_bytes(b"PK\x03\x04 nada")
    bom.write_bytes(b"GGUF" + b"\0" * 100)
    with pytest.raises(ErroArqueia, match="não é um modelo GGUF"):
        lab.abertos.trazer(ruim)
    ref = lab.abertos.trazer(bom)
    assert lab.abertos.nome(ref) == "Meu modelo" and lab.abertos.caminho(ref) == bom
    lab.abertos.apagar(ref)
    assert bom.is_file() and not lab.abertos.ver()["proprios"]
    with pytest.raises(ErroArqueia, match="Traga o arquivo de novo"):
        lab.abertos.caminho(ref)


def test_mudar_a_pasta_leva_os_modelos(lab, tmp_path):
    ab = lab.abertos
    (ab.pasta / "granite-4-350m").mkdir(parents=True)
    a = fichas.arquivos()["granite-4-350m"]["arquivos"][0]["nome"]
    (ab.pasta / "granite-4-350m" / a).write_bytes(b"GGUF")
    with pytest.raises(ErroArqueia, match="fora da pasta atual"):
        ab.mudar_pasta(ab.pasta)
    nova = tmp_path / "outro"
    ab.mudar_pasta(nova)
    esperar(ab.baixas.todas["mudar-pasta"], "concluído", "falhou")
    assert ab.pasta == nova / "Modelos da Arqueia" and ab.caminho(f"{ABERTO}granite-4-350m/{a}").is_file()
    assert Abertos(lab.pastas).pasta == ab.pasta  # a escolha continua ao reabrir


def test_referencia_nao_escapa_da_pasta(lab):
    for ref in ("aberto:granite-4-350m/../../x", "aberto:../x/y.gguf", "aberto:nada/y.gguf"):
        with pytest.raises(ErroArqueia, match="não está no catálogo"):
            lab.abertos.caminho(ref)


# ---------------------------------------------------------------- no agente
@pytest.fixture
def com_llm(lab, monkeypatch):
    pid = galeria.abrir(lab, "central")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.tipo == "cap_agente")
    nucleo = g.nucleo(cap).id
    ref = f"{ABERTO}ministral3-3b/{fichas.arquivos()['ministral3-3b']['arquivos'][0]['nome']}"
    g.fios = [f for f in g.fios if f.de != nucleo] + [Fio(de="llm", para=cap)]
    g.nos.append(No(id="llm", tipo="llm", params={"modelo": ref, "ajuste": "", "pensar": False}))
    lab.dep.gravar_grafo(pid, g)
    return pid, cap


def fala(lab, pid, cap, texto):
    lab.agente.falar(pid, lab.grafo(pid), cap, texto)
    for _ in range(500):
        c = lab.agente.ver(pid, cap)
        if c["estado"] == "livre":
            return c["itens"]
        time.sleep(0.02)
    raise AssertionError("não terminou")


def test_o_agente_conversa_com_um_modelo_aberto(lab, com_llm, monkeypatch):
    pid, cap = com_llm
    vezes = []

    def conversar(_ref, falas, ferramentas=None, **_):
        vezes.append((list(falas), ferramentas))
        base = {"cancelado": False, "uso": {"prompt_tokens": 100, "completion_tokens": 5}, "ritmo": 50.0, "pensou": "", "cortou": False, "avisos": []}
        if falas[-1]["role"] == "tool":
            return {**base, "texto": "Prevejo: " + falas[-1]["content"], "chamadas": [], "pensou": "Já sei."}
        nome = next(t["function"]["name"] for t in ferramentas if "demanda" in t["function"]["name"])
        return {**base, "texto": "", "chamadas": [{"id": "c1", "type": "function", "function": {"name": nome, "arguments": '{"periodos": 1}'}}]}

    monkeypatch.setattr(lab.abertos, "conversar", conversar)
    itens = fala(lab, pid, cap, "E amanhã?")
    assert itens[-1]["texto"].startswith("Prevejo: ") and itens[-1]["pensou"] == "Já sei." and itens[-1]["tokens"] == {"leu": 200, "escreveu": 10, "de": "llm"}
    assert vezes[1][0][-1]["tool_call_id"] == "c1"


def test_sem_o_arquivo_a_conversa_explica_o_que_fazer(lab, com_llm):
    itens = fala(lab, *com_llm, "Oi")
    assert "Ministral 3 3B ainda não foi baixado" in str(itens[-1])


def test_durante_o_fine_tuning_a_conversa_espera(lab, com_llm, monkeypatch):
    monkeypatch.setattr(lab.abertos, "ocupado", lambda: True)
    with pytest.raises(ErroArqueia, match="fine-tuning em andamento"):
        lab.abertos.conversar("aberto:x/y", [])


def test_fica_onde_for_mais_rapido(lab, monkeypatch, tmp_path):
    """O modelo pequeno pode ser mais rápido no processador. Mede uma vez, guarda e não mede de novo."""
    f = tmp_path / "m.gguf"
    f.write_bytes(b"GGUF" + bytes(100))
    ref, feitos = lab.abertos.trazer(f), []
    monkeypatch.setattr(lab.abertos, "_placas", [Placa("Vulkan0", "NVIDIA GeForce RTX 5070", 12 * 2**30, 11 * 2**30, True)])
    ritmo = {"Vulkan0": 90.0, None: 180.0}

    def conversar(q, *_a, **_x):
        feitos.append(q.placa)
        return {"cancelado": False, "texto": "um", "chamadas": [], "uso": {"completion_tokens": 40}, "ritmo": ritmo[q.placa], "pensou": "", "cortou": False}

    monkeypatch.setattr(lab.abertos.motor, "conversar", conversar)
    lab.abertos.conversar(ref, [])
    lab.abertos.conversar(ref, [])
    assert feitos == ["Vulkan0", None, None, None] and lab.abertos.pref.d["onde"][ref] == "processador"
    ritmo["Vulkan0"] = 300.0
    assert lab.abertos.testar(ref)["onde"] == "NVIDIA GeForce RTX 5070" and lab.abertos.pedido(ref).placa == "Vulkan0"
    monkeypatch.setattr(lab.abertos, "_placas", [])
    assert lab.abertos.pedido(ref).placa is None  # a placa saiu do computador


def test_relatorio_nao_conta_nada_da_pessoa(lab, tmp_path):
    f = tmp_path / "contrato do silva.gguf"
    f.write_bytes(b"GGUF" + bytes(100))
    lab.abertos.pref.d["medidos"][lab.abertos.trazer(f)] = 41.0
    lab.abertos.pref.d["medidos"]["aberto:granite-4-350m/x.gguf"] = 180.0
    lab.dep.criar("Projeto secreto")
    t = relatorio.escrever(lab.abertos)
    assert "arquivo GGUF próprio: 41 tokens" in t and "granite-4-350m/x.gguf: 180" in t and t.rstrip().endswith("O que aconteceu:")
    assert not [q for q in ("contrato", "secreto", str(tmp_path), Path.home().name) if q.lower() in t.lower()]
