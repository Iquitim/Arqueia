"""Fine-tuning de modelos abertos: pares limpos, prova separada, preparo claro e o resultado preso ao seu modelo."""

import json
import sys

import pytest

from arqueia.abertos import ajuste as aj
from arqueia.abertos import complemento as cp
from arqueia.abertos import fichas
from arqueia.erros import ErroArqueia
from arqueia.servico import abertos as sa

PARES = [(f"Onde está o pedido {i}?", f"[ENTREGA] Vou ver o {i}.") for i in range(120)]


def test_limpar_e_dividir_nao_deixam_a_prova_vazar():
    bons, avisos = aj.limpar([*PARES, PARES[0], ("", "x"), ("y", "z" * 5000)])
    assert len(bons) == 120 and len(avisos) == 3
    estudo, prova = aj.dividir([*bons, ("  onde ESTÁ o pedido 3? ", "outra resposta")])
    lado = [{" ".join(p.lower().split()) for p, _ in q} for q in (estudo, prova)]
    assert not lado[0] & lado[1] and 3 <= len(prova) <= 41 and len(estudo) + len(prova) >= 120


def test_poucos_pares_sao_recusados_com_a_conta(lab):
    with pytest.raises(ErroArqueia, match="Há 5 pares.*ao menos 20"):
        lab.ajustes.guardar_pares(PARES[:5])
    r = lab.ajustes.guardar_pares(PARES[:30])
    assert r["total"] == 30 and any("Com menos de 100" in a for a in r["avisos"])


@pytest.mark.parametrize("texto", ["pedido;resposta\na;b\nc;d\n", "resposta;pedido\nb;a\nd;c\n", "x;y\na;b\nc;d\n"])
def test_planilha_de_pares(texto):
    assert sa.do_arquivo("p.csv", texto.encode()) == [("a", "b"), ("c", "d")]


def test_o_preparo_diz_tamanho_e_origem_e_nao_deixa_treinar_sem_as_pecas(lab):
    p = lab.ajustes.preparo("qwen35-08b")
    assert [bool(i["tamanho"] and i["de"]) for i in p["itens"]] == [True] * 3 and not p["pronto"]
    lab.ajustes.guardar_pares(PARES)
    with pytest.raises(ErroArqueia, match="Falta baixar: Peças de treino"):
        lab.ajustes.treinar("qwen35-08b", "", {})
    with pytest.raises(ErroArqueia, match="não aceita fine-tuning"):
        lab.ajustes.preparo("gpt-oss-20b")


def _guardado(lab, modelo="qwen35-08b"):
    d = lab.ajustes.pasta / ("a" * 12)
    d.mkdir(parents=True)
    (d / "ajuste.gguf").write_bytes(b"GGUF")
    (d / "ajuste.json").write_text(json.dumps({"nome": "Meu", "modelo": modelo, "quando": "2026-12-22"}), encoding="utf-8")
    return "a" * 12


def test_o_ajuste_so_serve_no_modelo_dele(lab):
    i = _guardado(lab)
    assert lab.ajustes.adaptador(i, "aberto:qwen35-08b/x").name == "ajuste.gguf"
    with pytest.raises(ErroArqueia, match="feito para outro modelo"):
        lab.ajustes.adaptador(i, "aberto:granite42-3b/x")
    with pytest.raises(ErroArqueia, match="não está neste computador"):
        lab.ajustes.adaptador("b" * 12, "aberto:qwen35-08b/x")
    with pytest.raises(ErroArqueia, match="não existe"):
        lab.ajustes.apagar("../../x")
    lab.ajustes.renomear(i, "Atendente")
    assert lab.ajustes.lista()[0]["nome"] == "Atendente"
    lab.ajustes.apagar(i)
    assert not lab.ajustes.lista()


FALSO = """
import json, sys
from pathlib import Path
p = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
def diz(**k): print("@" + json.dumps(k), flush=True)
diz(t="abrindo"); diz(t="lembrando"); diz(t="pronto", aprende=10, longos=0, tokens=20); diz(t="prova", k=0, erro=3.0)
for k in range(1, p["passos"] + 1): diz(t="passo", k=k, erro=3 / k, por_passo=0.01)
diz(t="prova", k=p["passos"], erro=0.1)
s = Path(p["saida"]); s.mkdir(parents=True, exist_ok=True); (s / "ajuste.gguf").write_bytes(b"GGUF")
diz(t="fim", antes=3.0, melhor=0.1, passo=p["passos"], pico=1)
"""


@pytest.fixture
def pronto(lab, tmp_path, monkeypatch):
    """Tudo já baixado, com um treino de mentira que fala como o de verdade."""
    (tmp_path / "receitas").mkdir()
    (tmp_path / "receitas/treinar.py").write_text(FALSO, encoding="utf-8")
    monkeypatch.setattr(cp, "RECEITAS", tmp_path / "receitas")
    monkeypatch.setattr(cp.Complemento, "python", property(lambda _: sys.executable))
    antigo = lab.ajustes.preparo
    monkeypatch.setattr(lab.ajustes, "preparo", lambda k: {**(p := antigo(k)), "itens": [{**i, "tem": True} for i in p["itens"]], "pronto": True})
    monkeypatch.setattr(lab.ajustes, "_converter", lambda _t: None)
    monkeypatch.setattr(lab.abertos, "conversar", lambda _r, fs, fer=None, *, escala, **_: {"cancelado": False, "texto": f"{'depois' if escala else 'antes'}: {fs[-1]['content']}", "chamadas": [{"function": {"name": "guardar_lembrete"}}] if fer and not escala else []})
    lab.ajustes.guardar_pares(PARES)
    return lab


def _terminar(lab):
    import time

    for _ in range(600):
        if not lab.ajustes.ativo():
            return lab.ajustes.treino
        time.sleep(0.02)
    raise AssertionError("não terminou")


def test_do_treino_ao_ajuste_guardado(pronto):
    pronto.ajustes.treinar("qwen35-08b", "Atendente", {"passos": 20})
    t = _terminar(pronto)
    assert t["estado"] == "concluído", t
    a = pronto.ajustes.lista()[0]
    assert a["id"] == t["id"] and a["nome"] == "Atendente" and a["erro"] == [3.0, 0.1] and a["receita"]["passos"] == 20
    assert a["ferramentas"] == [2, 0, 4] and a["respostas"][0]["antes"].startswith("antes:") and a["respostas"][0]["depois"].startswith("depois:")


def test_ajustes_fora_da_faixa_sao_recusados(pronto):
    with pytest.raises(ErroArqueia, match="passos vai de"):
        pronto.ajustes.treinar("qwen35-08b", "", {"passos": 9_000_000})


def test_so_aceita_modelos_com_pesos_seguros():
    for k, q in fichas.arquivos().items():
        if o := q.get("original"):
            assert any(a["nome"].endswith(".safetensors") for a in o["arquivos"]), k


def test_remover_as_pecas_tira_so_o_que_serve_para_treinar(lab):
    k = "qwen3-06b"
    d, j = lab.abertos.pasta / k, lab.ajustes
    (d / "original").mkdir(parents=True)
    (d / "original" / "model.safetensors").write_bytes(b"0" * 900)
    (d / "conversar.gguf").write_bytes(b"GGUF")
    assert j.pecas()["ocupa"] == 900 and j.pecas()["originais"] == 1
    j.remover_pecas()
    assert j.pecas() == {"tem": False, "tipo": None, "ocupa": 0, "originais": 0} and (d / "conversar.gguf").is_file()
