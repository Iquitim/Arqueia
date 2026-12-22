"""Projetos e pacotes: nada se perde, nada escapa da pasta e peso alterado não é usado."""

import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from arqueia.armazenamento import arquivos as aq
from arqueia.armazenamento.projetos import Deposito
from arqueia.dominio.grafo import Grafo, No
from arqueia.erros import ErroArqueia, NaoAchado

GRAFO = Grafo(nos=[No(id="t", tipo="tabela"), No(id="c", tipo="cap_tabela")]).conferir_forma()


@pytest.fixture
def dep(tmp_path):
    return Deposito(tmp_path / "projetos")


def test_ciclo_de_vida_e_pacote_de_ida_e_volta(dep):
    p = dep.criar("Ação & reação", GRAFO)
    nome = dep.guardar_dado(p, b"abc" * 9, "txt")
    n = dep.guardar_versao(p, "c", {"x": 1}, {"a": np.arange(3.0)})
    q = dep.importar(dep.exportar(p))
    assert q != p and dep.ler(q)["nome"] == "Ação & reação" and dep.ler(q)["usos"] == {"c": n}
    np.testing.assert_array_equal(dep.pesos(q, "c", 1)["a"], np.arange(3.0))
    assert dep.dado(q, nome).read_bytes() == b"abc" * 9
    d = dep.duplicar(p)
    dep.excluir(p)
    assert {i["id"] for i in dep.listar()} == {q, d}
    with pytest.raises(NaoAchado):
        dep.ler(p)


def test_peso_alterado_por_fora_e_recusado(dep, tmp_path):
    p = dep.criar("x", GRAFO)
    dep.guardar_versao(p, "c", {}, {"a": np.zeros(3)})
    f = tmp_path / "projetos" / p / "versoes/c/1/pesos.npz"
    b = bytearray(f.read_bytes())
    b[60] ^= 1
    f.write_bytes(b)
    with pytest.raises(ErroArqueia, match="alterados"):
        dep.pesos(p, "c", 1)


@pytest.mark.parametrize("nome", ["../fora.txt", "dados/../../fora.npz", "/etc/x", "C:/x.npz", "dados/abcdefgh12.py", "versoes/c/1/outro.json", "dados\\..\\x.npz"])
def test_pacote_malicioso_nao_grava_nada(dep, tmp_path, nome):
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w") as z:
        z.writestr("projeto.json", json.dumps({"formato": 1, "nome": "x", "nos": [], "fios": []}))
        z.writestr(nome, "mal")
    with pytest.raises(ErroArqueia):
        dep.importar(s.getvalue())
    assert not list((tmp_path / "projetos").iterdir()) and len(list(tmp_path.iterdir())) == 1


def test_pacote_do_futuro_e_lixo_sao_recusados(dep):
    s = io.BytesIO()
    with zipfile.ZipFile(s, "w") as z:
        z.writestr("projeto.json", json.dumps({"formato": 99, "nome": "x", "nos": [], "fios": []}))
    with pytest.raises(ErroArqueia, match="mais nova"):
        dep.importar(s.getvalue())
    with pytest.raises(ErroArqueia):
        dep.importar(b"nada")


@pytest.mark.parametrize("pid", ["..", "a/b", "", "ABCDEFGH1"])
def test_id_estranho_nao_vira_caminho(dep, pid):
    with pytest.raises(NaoAchado):
        dep.pasta(pid)
    with pytest.raises(NaoAchado):
        dep.excluir(pid)


def test_versao_em_uso_nao_se_apaga_e_projeto_estragado_nao_derruba_a_lista(dep, tmp_path):
    p = dep.criar("x", GRAFO)
    dep.guardar_versao(p, "c", {}, {"a": np.zeros(1)})
    with pytest.raises(ErroArqueia, match="em uso"):
        dep.apagar_versao(p, "c", 1)
    (tmp_path / "projetos" / p / "projeto.json").write_text("{", encoding="utf-8")
    assert dep.listar()[0]["estragado"]


def test_gravacoes_ao_mesmo_tempo_nao_se_atrapalham(tmp_path):
    d = tmp_path / "x.json"
    with ThreadPoolExecutor(8) as e:
        list(e.map(lambda i: aq.gravar_json(d, {"i": i, "t": "a" * 5000}), range(120)))
    assert aq.ler_json(d)["t"] == "a" * 5000 and [p.name for p in tmp_path.iterdir()] == ["x.json"]
