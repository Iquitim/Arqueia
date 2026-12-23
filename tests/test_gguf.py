"""O SLM que vai para o Ollama: o desenho que cabe, o arquivo e a conferência no motor de verdade (RF-1014)."""

import io
import zipfile

import numpy as np
import pytest

from arqueia.abertos import motor
from arqueia.dominio.blocos import BLOCOS
from arqueia.erros import ErroArqueia
from arqueia.exemplos import dados
from arqueia.exportar import gguf_texto as gg
from arqueia.familias.texto import modelo as mt
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.pedacos import Dicionario
from arqueia.servico import levar

CAMADA = (("atencao", {}), ("densa", {"ativacao": "swiglu"}))


def desenho(modo="parte", posicao="rotativa", vies=False, camada=CAMADA, vezes=2, **emb):
    ps = [("tokenizador", {"modo": modo}), ("embedding", {"d": 32, "posicao": posicao, **emb}), *(camada * vezes), ("norma", {}), ("proxima", {"vies": vies})]
    return [{"id": f"p{i}", "tipo": t, "params": {**BLOCOS[t].params, **q}, "de": [f"p{i - 1}"] if i else []} for i, (t, q) in enumerate(ps)]


def modelo(ps, modo="parte"):
    dic = Dicionario.aprender(dados.historias(), modo, 300)
    return {"pecas": ps, "vocab": len(dic.lista), "contexto": 32, "dicionario": dic.guardar(), "midia": None}


@pytest.mark.parametrize(("muda", "diz"), [({"modo": "palavra"}, "BPE"), ({"posicao": "aprendida"}, "RoPE"), ({"vies": True}, "viés"), ({"camada": (("densa", {}),)}, "alternar"), ({"camada": (("atencao", {"norma": "depois"}), CAMADA[1])}, "antes"), ({"camada": (CAMADA[0], ("densa", {}))}, "SwiGLU")])
def test_diz_o_que_impede(muda, diz):
    assert any(diz in t for t in gg.porque_nao(modelo(desenho(**muda), muda.get("modo", "parte"))))


def test_desenho_compativel_cabe_e_nao_ganha_vies_no_treino():
    ps = desenho()
    m = modelo(ps)
    assert gg.porque_nao(m) == []
    rede = mt.ModeloTexto(ps, m["vocab"], 32)
    ids = np.random.default_rng(0).integers(2, m["vocab"], (4, 33))
    rede.aprender(ids[:, :-1], ids[:, 1:])
    fim = ps[-1]["id"]
    assert f"{fim}.vies" not in rede.g and not rede.w[f"{fim}.vies"].any()
    assert rede.parametros == mt.ModeloTexto(desenho(vies=True), m["vocab"], 32).parametros - m["vocab"]


@pytest.mark.skipif(not motor.servidor().is_file(), reason="o motor vem de ferramentas/buscar_motor.py")
@pytest.mark.parametrize("divide", [True, False])
def test_o_motor_le_igual(tmp_path, divide):
    ps = desenho()
    ps[-1]["params"]["divide"] = divide
    m, t = modelo(ps), dados.historias()
    dic = Dicionario.ler(m["dicionario"])
    ids = np.array(dic.codificar(t))
    n = len(ids)
    c = tr.Corpus(ids[: int(0.8 * n)], ids[int(0.8 * n) : int(0.9 * n)], ids[int(0.9 * n) :], vocab=m["vocab"], dic=dic)
    rede = mt.ModeloTexto(ps, m["vocab"], 32)
    for _ in tr.treinar(rede, c, 60, 16, 5e-3, 1, tr.Estado()):
        pass
    f = {"familia": "texto", "nome": "Contador é bom", "n": 1, "criado": "2026-12-22", "impressao": "x", "modelo": m, "medidas": {"avisos": []}, "leitura": {"placar": "acerta", "basico": "", "notas": []}}
    with zipfile.ZipFile(io.BytesIO(levar.montar(f, mt.juntar([rede]), "formal", "ollama", tmp_path))) as z:
        assert z.read("modelo.gguf")[:4] == b"GGUF" and 'SYSTEM """formal"""' in z.read("Modelfile").decode()
        assert "ollama create contador-e-bom" in z.read("LEIA-ME.txt").decode()
        assert "Todas foram iguais" in z.read("FICHA.md").decode()
    ruim = {k: v.copy() for k, v in rede.w.items()}
    ruim["p2.o"] *= -1
    with pytest.raises(ErroArqueia, match="não o entregou"):
        levar.conferir_gguf(gg.montar(m, ruim, "x"), m, rede.w, tmp_path, 6)
