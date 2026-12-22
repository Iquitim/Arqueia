"""A janela por fora: porta fixa, uma por pasta, portátil ao lado e a prova do pacote."""

import ctypes
import json
import sys
import threading

import pytest

from arqueia import conferir, janela
from arqueia.config import MARCA, Pastas, descobrir


def test_porta_preferida_e_reserva():
    a, b = janela.porta(), janela.porta()
    try:
        assert a.getsockname()[0] == b.getsockname()[0] == "127.0.0.1" and a.getsockname()[1] != b.getsockname()[1]
    finally:
        a.close()
        b.close()


@pytest.mark.skipif(sys.platform != "win32", reason="trinco do Windows")
def test_uma_janela_por_pasta(tmp_path):
    assert not janela.ja_aberta(Pastas(tmp_path / "um"))
    um = janela.ja_aberta.trinco
    assert janela.ja_aberta(Pastas(tmp_path / "um"), 0.2) and um
    assert not janela.ja_aberta(Pastas(tmp_path / "outro"))


@pytest.mark.skipif(sys.platform != "win32", reason="trinco do Windows")
def test_espera_a_que_esta_fechando(tmp_path):
    """Fechar e logo abrir um arquivo: a nova assume quando a antiga termina, em vez de desistir."""
    p = Pastas(tmp_path / "fechando")
    assert not janela.ja_aberta(p)
    threading.Timer(0.5, lambda: ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(janela.ja_aberta.trinco))).start()
    assert not janela.ja_aberta(p, 5)


def test_portatil_guarda_ao_lado(tmp_path, monkeypatch):
    monkeypatch.delenv("ARQUEIA_DADOS", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "Arqueia.exe"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "usuario"))
    assert descobrir().raiz == tmp_path / "usuario/Arqueia"
    (tmp_path / MARCA).touch()
    p = descobrir()
    assert p.portatil and p.raiz == tmp_path / "dados" and "portátil" in janela.titulo(p)


def test_prova_do_pacote(tmp_path):
    assert conferir.conferir(tmp_path / "r.json") == 0, (tmp_path / "r.json").read_text(encoding="utf-8")
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["treino"][0] == "concluído"
