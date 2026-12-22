"""O treino vive em outro processo: morre, pausa e continua sem perder o que aprendeu."""

import time
from pathlib import Path

import pytest

from arqueia.dominio.grafo import Fio, Grafo, No


def projeto(lab, passos):
    pid = lab.dep.criar("t")
    texto = "\n".join(f"o número {i} vem antes do número {i + 1}." for i in range(900))
    arq = lab.dep.guardar_dado(pid, texto.encode(), "txt")
    ps = ["tokenizador", "embedding", "atencao", "proxima"]
    g = Grafo(nos=[No(id="t", tipo="textos", params={"arquivo": arq}), No(id="c", tipo="cap_texto", params={"passos": passos, "lote": 16}), *(No(id=f"p{i}", tipo=t, pai="c") for i, t in enumerate(ps))], fios=[Fio(de="t", para="c"), *(Fio(de=f"p{i}", para=f"p{i + 1}") for i in range(3))])
    lab.dep.gravar_grafo(pid, g)
    return pid, g


def esperar(lab, pid, g, *estados, limite=50):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        e = lab.modelos.andamento(pid, "c", g.assinatura("c"))
        if e and e["estado"] in estados:
            return e
        assert not e or e["estado"] != "falhou" or "falhou" in estados, e
        time.sleep(0.05)
    raise AssertionError(f"não chegou a {estados}: {e['estado']}")


def test_treina_guarda_e_escreve(lab):
    pid, g = projeto(lab, 60)
    c = lab.modelos.custo(pid, g, "c")
    lab.modelos.treinar(pid, g, "c")
    e = esperar(lab, pid, g, "concluído")
    m = lab.modelos.no_fluxo(pid, "c")
    assert e["versao"] == 1 and len(e["curva_estudo"]) == 60 and m.rede.parametros == c["parametros"]
    assert m.modelo["curva_prova"][-1][1] < m.modelo["curva_prova"][0][1]
    assert lab.modelos.situacao(pid, g)["c"]["salva"] == 1


def test_pausa_e_processo_morto_continuam_do_ponto(lab, monkeypatch):
    pid, g = projeto(lab, 3000)
    lab.modelos.treinar(pid, g, "c")
    esperar(lab, pid, g, "executando")
    while lab.modelos.andamento(pid, "c", g.assinatura("c"))["passo"] < 20:
        time.sleep(0.02)
    lab.modelos.parar(pid, "c", False)
    p1 = esperar(lab, pid, g, "pausado")["passo"]
    assert p1 >= 20
    lab.modelos.treinar(pid, g, "c")
    t = lab.modelos.fila.todos[pid, "c"]
    while t.estado["passo"] <= p1:
        time.sleep(0.02)
    assert t.estado["curva_estudo"][0][0] == 1  # a curva anterior veio junto
    t.processo.kill()
    e = esperar(lab, pid, g, "interrompido")
    assert "continuar" in e["mensagem"]
    lab.modelos.treinar(pid, g, "c")
    t = lab.modelos.fila.todos[pid, "c"]
    while t.estado["passo"] <= p1:
        time.sleep(0.02)
    lab.modelos.parar(pid, "c", True)
    esperar(lab, pid, g, "cancelado")
    assert not list(Path(lab.pastas.pontos).glob("*.npz")) and lab.modelos.versoes(pid, "c") == []


def test_erro_no_treino_chega_em_portugues(lab):
    pid, g = projeto(lab, 50)
    arq = lab.dep.guardar_dado(pid, b"curto demais " * 45, "txt")
    g.no("t").params["arquivo"] = arq
    g.no("p0").params["contexto"] = 256
    lab.modelos.treinar(pid, g, "c")
    assert "curto demais para um contexto" in esperar(lab, pid, g, "falhou")["mensagem"]


@pytest.mark.parametrize("n", [1])
def test_dois_treinos_do_mesmo_modelo_nao_se_atropelam(lab, n):
    from arqueia.erros import ErroArqueia

    pid, g = projeto(lab, 3000)
    lab.modelos.treinar(pid, g, "c")
    with pytest.raises(ErroArqueia, match="já está treinando"):
        lab.modelos.treinar(pid, g, "c")
