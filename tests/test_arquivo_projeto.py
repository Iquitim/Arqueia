"""Salvar e abrir arquivos .arqueia: o que a pessoa vê, e o que nunca pode acontecer com o trabalho dela."""

import json
import os
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from arqueia import chamadas
from arqueia.api.app import criar
from arqueia.armazenamento import arquivo as ar
from arqueia.config import Pastas
from arqueia.erros import ErroArqueia
from arqueia.exemplos import galeria
from arqueia.servico.laboratorio import Laboratorio


def test_salvar_mudar_e_abrir_em_outro_computador(lab, tmp_path):
    pid, f = galeria.abrir(lab, "preco"), tmp_path / "meus projetos" / "Imóveis"
    f.parent.mkdir()
    assert ar.estado(lab.dep, pid) is None
    e = ar.salvar(lab.dep, pid, f)
    assert e["nome"] == "Imóveis.arqueia" and e["salvo"] and Path(e["caminho"]).is_file()
    lab.dep.mudar(pid, nome="Casas")
    assert not ar.estado(lab.dep, pid)["salvo"]
    assert ar.salvar(lab.dep, pid)["salvo"]
    with zipfile.ZipFile(e["caminho"]) as z:
        assert ar.ELO not in z.namelist() and str(tmp_path).encode() not in b"".join(z.read(n) for n in z.namelist())
    outro = Laboratorio(Pastas(tmp_path / "outro"))
    try:
        novo = ar.abrir(outro.dep, Path(e["caminho"]))
        a, b = lab.dep.ler(pid), outro.dep.ler(novo)
        assert b["nome"] == "Casas" and a["nos"] == b["nos"] and a["fios"] == b["fios"]
        nomes = lambda d, p: sorted(n for n, _ in d.arquivos(p) if n != "projeto.json")  # noqa: E731
        assert nomes(lab.dep, pid) == nomes(outro.dep, novo) and ar.estado(outro.dep, novo)["salvo"]
        assert ar.abrir(outro.dep, Path(e["caminho"])) == novo  # abrir de novo volta ao mesmo
    finally:
        outro.fechar()


def test_arquivo_mudado_por_fora(lab, tmp_path):
    pid, f = galeria.abrir(lab, "oficina"), tmp_path / "a.arqueia"
    ar.salvar(lab.dep, pid, f)
    outro = galeria.abrir(lab, "combinar")
    f.write_bytes(lab.dep.exportar(outro))
    os.utime(f, (1, 1))
    antes = f.read_bytes()
    with pytest.raises(ar.MudouFora):
        ar.salvar(lab.dep, pid)
    assert f.read_bytes() == antes
    novo = ar.abrir(lab.dep, f)
    assert novo not in (pid, outro) and lab.dep.ler(pid)["nome"] == "Planejar o dia" and ar.estado(lab.dep, pid) is None
    ar.salvar(lab.dep, pid, f, True)
    assert ar.estado(lab.dep, pid)["salvo"] and ar.estado(lab.dep, novo) is None


def test_falha_ao_gravar_nao_perde_nada(lab, tmp_path):
    pid, f = galeria.abrir(lab, "oficina"), tmp_path / "a.arqueia"
    ar.salvar(lab.dep, pid, f)
    antes = f.read_bytes()
    with pytest.raises(ErroArqueia):
        ar.salvar(lab.dep, pid, tmp_path / "não existe" / "b.arqueia")
    assert f.read_bytes() == antes and ar.estado(lab.dep, pid)["nome"] == "a.arqueia"


@pytest.mark.parametrize(("nome", "dado"), [("a.zip", b"PK"), ("a.arqueia", b"nada"), ("falta.arqueia", None)])
def test_abrir_o_que_nao_e_projeto(lab, tmp_path, nome, dado):
    if dado is not None:
        (tmp_path / nome).write_bytes(dado)
    with pytest.raises(ErroArqueia):
        ar.abrir(lab.dep, tmp_path / nome)
    assert lab.dep.listar() == []


class Falsa:
    def __init__(self):
        self.destino = self.origem = self.fator = None

    def onde_salvar(self, nome, pasta):
        self.pedido = (nome, pasta)
        return self.destino

    def qual_abrir(self):
        return self.origem

    def zoom(self, f):
        self.fator = f


def test_pela_tela(tmp_path):
    app = criar(Pastas(tmp_path / "d"), "chave")
    with TestClient(app, base_url="http://127.0.0.1:4777", headers={"origin": "http://127.0.0.1:4777"}) as c:
        c.get("/entrar?c=chave")
        pid = c.post("/api/projetos", json={"exemplo": "oficina"}).json()["id"]
        assert c.post(f"/api/projetos/{pid}/salvar", json={}).json() == {"baixar": True} and c.post("/api/arquivos/abrir").json() == {"enviar": True}
        lab, j = app.state.lab, Falsa()
        lab.janela = j
        assert c.post(f"/api/projetos/{pid}/salvar", json={}).json() == {"cancelado": True} and j.pedido == ("Planejar o dia", "")
        j.destino = tmp_path / "x.arqueia"
        assert c.post(f"/api/projetos/{pid}/salvar", json={}).json()["arquivo"]["salvo"]
        # Um caminho mandado pela página é ignorado: quem escolhe é a caixa do Windows.
        c.post(f"/api/projetos/{pid}/salvar", json={"caminho": str(tmp_path / "mal.arqueia")})
        assert not (tmp_path / "mal.arqueia").exists()
        (tmp_path / "x.arqueia").write_bytes(b"outro")
        assert "mudou_fora" in c.post(f"/api/projetos/{pid}/salvar", json={}).json()
        assert c.post(f"/api/projetos/{pid}/salvar", json={"substituir": True}).json()["arquivo"]["salvo"]
        lab.pedidos = [tmp_path / "x.arqueia"]
        assert c.post("/api/arquivos/pedido").json() == {"id": pid} and c.post("/api/arquivos/pedido").json() == {"id": None}
        assert c.post("/api/janela/zoom", json={"fator": 1.25}).json()["ok"] and j.fator == 1.25 and c.post("/api/janela/zoom", json={"fator": 50}).status_code == 422


def test_pedido_do_windows_e_recado(tmp_path):
    p = Pastas(tmp_path)
    assert chamadas.arquivo_pedido(["--x", "C:/a b/Meu.ARQUEIA"]).name == "Meu.ARQUEIA" and chamadas.arquivo_pedido(["x.txt"]) is None
    from threading import Event

    chegou, vistos = Event(), []
    chamadas.escutar(p, lambda fs: (vistos.extend(fs), chegou.set()))
    chamadas.deixar_pedido(p, tmp_path / "é meu.arqueia")
    assert chegou.wait(5) and vistos == [tmp_path / "é meu.arqueia"] and not list((tmp_path / "abrir").glob("*"))


def test_projeto_da_versao_anterior(lab):
    """Os ajustes novos não existem nos projetos da 0.1: entram com o padrão, e o resultado é o mesmo."""
    pid = galeria.abrir(lab, "oficina")
    antes = [e for e in lab.fluxo.executar(pid, lab.grafo(pid)) if "corpo" in e]
    p = lab.dep.ler(pid)
    for n in p["nos"]:
        for k in {"escolher": ("objetivo", "minimo", "maximo", "grupo", "por_grupo"), "distribuir": ("quem",)}.get(n["tipo"], ()):
            del n["params"][k]
    (lab.dep.pasta(pid) / "projeto.json").write_text(json.dumps(p), encoding="utf-8")
    depois = [e for e in lab.fluxo.executar(pid, lab.grafo(pid)) if "corpo" in e]
    assert len(antes) >= 4 and [e["corpo"] for e in antes] == [e["corpo"] for e in depois]
