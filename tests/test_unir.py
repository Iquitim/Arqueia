"""Unir um fine-tuning ao original: a conta, o que não muda e o que é recusado (RF-1013)."""

import io
import json
import time
import zipfile

import numpy as np
import pytest

from arqueia.abertos import unir as u
from arqueia.erros import ErroArqueia
from arqueia.exportar import gguf_texto as g
from arqueia.servico.levar_ajuste import LevarAjuste

R = np.random.default_rng(3)
ATENCAO = "blk.0.attn_q.weight"


def gravar(p, arq, pesos, alfa=None):
    campos = [g._campo("general.architecture", 8, arq)]
    if alfa:
        campos.append(g._campo("adapter.lora.alpha", 6, alfa))
    p.write_bytes(g.arquivo(campos, pesos))
    return p


@pytest.fixture
def par(tmp_path):
    base = {ATENCAO: R.normal(0, 1, (48, 64)).astype("f4"), "token_embd.weight": R.normal(0, 1, (10, 64)).astype("f4"), "blk.0.attn_norm.weight": R.normal(0, 1, 64).astype("f4")}
    a, b = R.normal(0, 0.3, (4, 64)).astype("f4"), R.normal(0, 0.3, (48, 4)).astype("f4")
    return base, a, b, gravar(tmp_path / "base.gguf", "llama", base), gravar(tmp_path / "aj.gguf", "llama", {f"{ATENCAO}.lora_a": a, f"{ATENCAO}.lora_b": b}, 8.0)


def test_soma_o_ajuste_e_copia_o_resto(par, tmp_path):
    base, a, b, original, ajuste = par
    antes, passos = original.read_bytes(), []
    u.unir(original, ajuste, tmp_path / "x.gguf", passos.append)
    l = u.Leitor(tmp_path / "x.gguf")
    certo = base[ATENCAO] + b @ a * 2  # alfa 8 dividido por posto 4
    passo = np.abs(certo).max() / 127
    assert np.abs(l.abrir(l.pesos[ATENCAO]) - certo).max() <= passo
    assert np.abs(certo - base[ATENCAO]).max() > passo * 5  # o ajuste não é menor que o arredondamento
    for n in ("token_embd.weight", "blk.0.attn_norm.weight"):
        assert np.array_equal(l.abrir(l.pesos[n]), base[n])
    assert l.campos["general.architecture"] == "llama"
    l.fechar()
    assert original.read_bytes() == antes and passos[-1] == 1.0


@pytest.mark.parametrize("arq,nome", [("qwen3", ATENCAO), ("llama", "blk.9.attn_q.weight")])
def test_ajuste_de_outro_modelo_e_recusado_e_nada_sobra(par, tmp_path, arq, nome):
    _, a, b, original, _ = par
    outro = gravar(tmp_path / "o.gguf", arq, {f"{nome}.lora_a": a, f"{nome}.lora_b": b}, 8.0)
    with pytest.raises(ErroArqueia, match="outro modelo"):
        u.unir(original, outro, tmp_path / "x.gguf")
    assert not (tmp_path / "x.gguf").exists()


@pytest.mark.parametrize("dado", [b"GGUF", b"GGUF" + b"\xff" * 60, b"nada disso, so um texto qualquer aqui"])
def test_arquivo_estranho_vira_mensagem(par, tmp_path, dado):
    (tmp_path / "ruim.gguf").write_bytes(dado)
    with pytest.raises(ErroArqueia, match="não é um modelo"):
        u.unir(tmp_path / "ruim.gguf", par[4], tmp_path / "x.gguf")


def preparar(lab, par, monkeypatch):
    i, d = "b" * 12, lab.ajustes.pasta / ("b" * 12)
    d.mkdir(parents=True)
    d.joinpath("ajuste.gguf").write_bytes(par[4].read_bytes())
    d.joinpath("ajuste.json").write_text(json.dumps({"nome": "Meu ajuste", "modelo": "qwen3-06b", "quando": "2026-12-22", "receita": {"passos": 10, "tecnica": "lora"}, "pares": 30, "prova": 5, "erro": [2.0, 0.5], "ferramentas": [4, 4, 5]}), encoding="utf-8")
    l = LevarAjuste(lab.ajustes)
    monkeypatch.setattr(l, "_original", lambda _: ("x", par[3]))
    return i, l


def esperar(l):
    fim = time.monotonic() + 20
    while l.anda["estado"] in ("unindo", "conferindo") and time.monotonic() < fim:
        time.sleep(0.02)
    return l.anda


def test_pasta_pronta_e_adaptador(lab, par, tmp_path, monkeypatch):
    i, l = preparar(lab, par, monkeypatch)
    monkeypatch.setattr(l, "conferir", lambda *_: 0.1)
    nome, z = l.adaptador(i)
    with zipfile.ZipFile(io.BytesIO(z)) as q:
        assert nome == "Meu ajuste" and set(q.namelist()) == {"LEIA-ME.txt", "FICHA.md", "ajuste.gguf"} and "--lora" in q.read("LEIA-ME.txt").decode()
    for vez in ("meu-ajuste", "meu-ajuste-2"):  # a segunda vez não passa por cima da primeira
        l.unir(i, tmp_path / "sai")
        assert esperar(l)["estado"] == "pronto", l.anda
        p = tmp_path / "sai" / vez
        assert {x.name for x in p.iterdir()} == {"modelo.gguf", "Modelfile", "FICHA.md", "LEIA-ME.txt"}
    f = (p / "FICHA.md").read_text(encoding="utf-8")
    assert "de 2,00 para 0,50" in f and "Licen" in f and "FROM ./modelo.gguf" in (p / "Modelfile").read_text()


def test_o_que_nao_confere_nao_e_entregue(lab, par, tmp_path, monkeypatch):
    i, l = preparar(lab, par, monkeypatch)

    def nao(*_):
        raise ErroArqueia("O arquivo unido respondeu diferente.")

    monkeypatch.setattr(l, "conferir", nao)
    l.unir(i, tmp_path / "sai")
    a = esperar(l)
    assert a["estado"] == "falhou" and "diferente" in a["mensagem"] and not list((tmp_path / "sai").iterdir())
