"""Fechar a janela pergunta por todas as abas com arquivo, e não só pela que está à vista."""

from types import SimpleNamespace

import arqueia.janela as janela
from arqueia.armazenamento import arquivo as ar


def _motor(monkeypatch, salvos, resposta):
    perguntas, gravados = [], []
    monkeypatch.setattr(ar, "estado", lambda dep, pid: None if pid not in salvos else {"nome": pid, "salvo": salvos[pid]})
    monkeypatch.setattr(ar, "salvar", lambda dep, pid, **k: gravados.append(pid))
    monkeypatch.setattr(janela, "caixa", lambda texto, *a: perguntas.append(texto) or resposta)
    return SimpleNamespace(lab=SimpleNamespace(dep=None, aberto="b", abas=["a", "b", "c", "d"])), perguntas, gravados


def test_pergunta_por_cada_aba_que_mudou(monkeypatch):
    m, perguntas, gravados = _motor(monkeypatch, {"a": False, "b": False, "c": True}, janela.SIM)
    assert janela._salvar_antes(m) and gravados == ["b", "a"] and len(perguntas) == 2


def test_cancelar_mantem_aberto_e_para_de_perguntar(monkeypatch):
    m, perguntas, gravados = _motor(monkeypatch, {"a": False, "b": False}, 2)
    assert not janela._salvar_antes(m) and not gravados and len(perguntas) == 1
