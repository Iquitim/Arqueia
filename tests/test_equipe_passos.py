"""A máquina de passos: quatro formas, limites que sempre valem e uma linha do tempo que não se perde."""

import threading
import time

import pytest

from arqueia.equipe.contrato import FIM, INICIO, Contrato, Membro
from arqueia.equipe.linha import Linha
from arqueia.equipe.passos import Corrida, Parou, Volta
from arqueia.erros import ErroArqueia


def montar(forma, nomes, rs, nucleo="llm", **x):
    ms = [Membro(id=n, no=n, nome=n, nucleo=nucleo) for n in nomes]
    return Contrato(id="e", nome="E", forma=forma, membros=ms, relacoes=[dict(zip(("de", "para", "tipo"), r[:3], strict=True)) | (r[3] if len(r) > 3 else {}) for r in rs], **x)


def correr(k, faz, pedido="pedido", linha=None, **x):
    linha = linha or Linha()
    c = Corrida(k, faz, linha, **{q: x.pop(q) for q in ("cancelou", "relogio") if q in x})
    return c.correr(pedido, **x), linha


def diz(texto, **x):
    return Volta(texto, fontes=[texto], **x)


SEQ = [(INICIO, "a", "depois"), ("a", "b", "depois"), ("b", FIM, "depois")]


def test_sequencia_leva_o_pedido_original_e_o_resultado():
    vistos = []
    f, l = correr(montar("sequencia", "ab", SEQ), lambda v: vistos.append((v.membro.id, v.pedido, v.recebidos)) or diz(f"de {v.membro.id}"))
    assert vistos == [("a", "pedido", []), ("b", "pedido", [("a", "de a")])]
    assert f.texto == "de b" and f.passos == 2 and [p["estado"] for p in l.ver()] == ["pronto", "pronto"]


def test_quem_nao_escreve_passa_adiante_o_que_recebeu():
    f, _ = correr(montar("sequencia", "ab", SEQ, "slm"), lambda v: Volta(f"de {v.membro.id}"))
    assert f.texto == "**a:** de a\n\n**b:** de b"


def test_supervisor_consulta_e_cada_passo_diz_quem_chamou():
    k = montar("supervisor", "cab", [(INICIO, "c", "depois"), ("c", FIM, "depois"), ("c", "a", "consulta"), ("c", "b", "consulta")])

    def faz(v):
        return diz(" e ".join(v.perguntar(q.id, f"e {q.id}?") for q in v.consulta)) if v.membro.id == "c" else diz(f"{v.membro.id}:{v.pedido}")

    f, l = correr(k, faz)
    assert f.texto == "a:pedido e b:pedido" and f.com == "c"
    assert [(p["nome"], p["pai"], p["quem"]) for p in l.ver()] == [("c", None, ""), ("a", 0, "c"), ("b", 0, "c")]


def test_passagem_troca_quem_fala_e_lembra():
    k = montar("passagem", "tx", [(INICIO, "t", "depois"), ("t", "x", "passa"), ("x", FIM, "depois")])
    f, l = correr(k, lambda v: Volta("", passou="x", motivo="é dele") if v.membro.id == "t" else diz("sou x"))
    assert f.texto == "sou x" and f.com == "x" and l.ver()[1]["como"] == "passa"
    f, l = correr(k, lambda v: diz(v.membro.id), ativo="x")
    assert f.texto == "x" and f.passos == 1


def test_ninguem_passa_para_quem_nao_esta_ligado():
    k = montar("passagem", "txy", [(INICIO, "t", "depois"), ("t", "x", "passa"), ("x", "y", "passa")], falha="parar")
    f, _ = correr(k, lambda v: Volta("", passou="y"))
    assert f.estado == "falhou" and "não está ligado" in f.texto


def test_grafo_com_condicoes_e_paralelo_espera_os_dois():
    k = montar("grafo", "abcd", [(INICIO, "a", "depois"), ("a", "b", "depois"), ("a", "c", "depois"), ("b", "d", "depois"), ("c", "d", "depois"), ("d", FIM, "depois")])
    juntos, maior, trava = 0, 0, threading.Lock()

    def faz(v):
        nonlocal juntos, maior
        with trava:
            juntos += 1
            maior = max(maior, juntos)
        time.sleep(0.05)
        with trava:
            juntos -= 1
        return diz("+".join([*(t for _, t in v.recebidos), v.membro.id]))

    f, _ = correr(k, faz)
    assert f.texto == "a+b+a+c+d" and maior == 2 and f.passos == 4


@pytest.mark.parametrize(("texto", "fim"), [("chance de 72%", "sim"), ("chance de 9,5%", "nao")])
def test_condicao_escolhe_o_caminho(texto, fim):
    k = montar("grafo", ["a", "sim", "nao", "z"], [
        (INICIO, "a", "depois"), ("a", "sim", "depois", {"se": {"op": "maior", "valor": "50"}}), ("a", "nao", "depois", {"se": {"op": "senao"}}),
        ("sim", "z", "depois"), ("nao", "z", "depois"), ("z", FIM, "depois")])
    f, l = correr(k, lambda v: diz(texto if v.membro.id == "a" else "ok"))
    assert [p["nome"] for p in l.ver()] == ["a", fim, "z"] and f.estado == "pronto"


def volta(n=None, **x):
    return montar("grafo", ["redator", "revisor"], [
        (INICIO, "redator", "depois"), ("redator", "revisor", "depois"), ("revisor", "redator", "depois", {"se": {"op": "contem", "valor": "refazer"}, "voltas": n}),
        ("revisor", FIM, "depois", {"se": {"op": "contem", "valor": "aprovado"}})], **x)


def test_volta_refaz_ate_aprovar_e_mostra_o_rascunho_anterior():
    vezes, viu = [], []

    def faz(v):
        vezes.append(v.membro.id)
        if v.membro.id == "redator":
            viu.append(v.recebidos)
            return diz(f"texto {len(viu)}")
        return diz("aprovado" if len(viu) == 3 else "refazer")

    f, _ = correr(volta(5), faz)
    assert vezes == ["redator", "revisor"] * 3 and f.texto == "aprovado"
    assert viu[1] == [("redator, na volta anterior", "texto 1"), ("revisor", "refazer")]


def test_volta_sem_fim_para_no_limite_e_diz_onde():
    """CA-96, com e sem limite na própria volta."""
    f, _ = correr(volta(2), lambda v: diz("refazer"))
    assert f.estado == "limite" and f.passos == 6 and "parou em revisor: já voltou 2 vezes" in f.texto
    f, l = correr(volta(None, limites={"passos": 7}), lambda v: diz("refazer"))
    assert f.estado == "limite" and f.passos == 7 == len(l.ver()) and "Parei em redator: a equipe chegou ao limite de 7 passos" in f.texto


def test_limites_de_tempo_e_de_tokens():
    agora = [0.0]

    def faz(v):
        agora[0] += 50
        return diz("x")

    f, _ = correr(montar("sequencia", "ab", SEQ, limites={"minutos": 1}), faz, relogio=lambda: agora[0])
    assert f.passos == 2 and f.estado == "pronto"  # o segundo passo começou antes do limite
    agora[0] = 0
    f, _ = correr(volta(None, limites={"minutos": 1}), lambda v: faz(v) and diz("refazer"), relogio=lambda: agora[0])
    assert f.estado == "limite" and "1 minuto" in f.texto and f.passos == 2

    def gasta(v):
        v.gastar(900, 200)
        return diz("refazer")

    f, _ = correr(volta(None, limites={"tokens": 1500}), gasta)
    assert f.estado == "limite" and "tokens" in f.texto and sum(f.tokens) == 2200


def test_o_tempo_de_responder_a_permissao_nao_conta():
    agora = [0.0]

    def faz(v):
        agora[0] += 300
        v.esperou(300)
        return diz("x")

    f, _ = correr(montar("sequencia", "ab", SEQ, limites={"minutos": 1}), faz, relogio=lambda: agora[0])
    assert f.estado == "pronto"


@pytest.mark.parametrize(("regra", "vezes", "estado"), [("tentar", 2, "pronto"), ("pular", 1, "pronto"), ("parar", 1, "falhou")])
def test_regra_para_falhas(regra, vezes, estado):
    foi = []

    def faz(v):
        if v.membro.id == "a":
            foi.append(1)
            raise ErroArqueia("quebrou")
        return diz("fim")

    f, _ = correr(montar("sequencia", "ab", SEQ, falha=regra), faz)
    assert len(foi) == vezes and f.estado == estado
    assert (f.faltou == ["a"] and f.texto == "fim") if estado == "pronto" else "a falhou: quebrou" in f.texto


def test_cancelar_para_na_hora():
    with pytest.raises(Parou):
        correr(montar("sequencia", "ab", SEQ), lambda v: diz("x"), cancelou=lambda: True)


def test_numero_que_ninguem_disse_fica_marcado():
    def faz(v):
        return Volta("São 7 entregadores", fontes=["Entregadores: 7"]) if v.membro.id == "a" else Volta("Chame 7 entregadores e 2 motos", fontes=[])

    f, l = correr(montar("sequencia", "ab", SEQ), faz)
    assert f.sem_fonte == ["2"] and not l.ver()[0]["sem_fonte"]


def test_rodar_de_novo_de_um_passo_aproveita_os_anteriores():
    k, feitos = montar("sequencia", "abc", [(INICIO, "a", "depois"), ("a", "b", "depois"), ("b", "c", "depois"), ("c", FIM, "depois")]), []

    def faz(v):
        feitos.append(v.membro.id)
        return diz(f"{v.membro.id}{len(feitos)}")

    f, l = correr(k, faz)
    assert f.texto == "c3"
    f, _ = correr(k, faz, linha=l, de=(1, 1))
    assert feitos == ["a", "b", "c", "b", "c"] and f.r == 2 and f.texto == "c5"
    assert [(p["nome"], p["devolveu"], p.get("reusado", False)) for p in l.corrida(2)] == [("a", "a1", True), ("b", "b4", False), ("c", "c5", False)]


def test_rodar_de_novo_do_colega_refaz_o_chefe():
    k, feitos = montar("supervisor", "cab", [(INICIO, "c", "depois"), ("c", FIM, "depois"), ("c", "a", "consulta"), ("c", "b", "consulta")]), []

    def faz(v):
        feitos.append(v.membro.id)
        return diz(" ".join(v.perguntar(q.id, "?") for q in v.consulta) or v.membro.id)

    _, l = correr(k, faz)
    feitos.clear()
    correr(k, faz, linha=l, de=(1, 2))
    assert feitos == ["c", "b"]


# ---------------------------------------------------------------- linha do tempo
def test_linha_sobrevive_a_uma_queda(tmp_path):
    arq = tmp_path / "e.jsonl"
    l = Linha(arq)
    correr(montar("sequencia", "ab", SEQ), lambda v: diz("x"), linha=l)
    l.novo(r=2, nome="cortado", estado="fazendo")
    with arq.open("ab") as f:
        f.write(b'{"i": 9, "r"')
    n = Linha(arq)
    assert [p["estado"] for p in n.ver()] == ["pronto", "pronto", "interrompido"] and n.proxima() == 3
    n.limpar()
    assert not arq.exists() and Linha(arq).ver() == []


def test_linha_guarda_so_os_ultimos(tmp_path):
    l = Linha(tmp_path / "e.jsonl", maximo=20)
    for i in range(70):
        l.mudar(l.novo(r=i, estado="fazendo"), estado="pronto")
    assert len(l.ver()) == 20 and len(Linha(tmp_path / "e.jsonl", 20).ver()) == 20
    assert len((tmp_path / "e.jsonl").read_bytes().splitlines()) <= 140


def test_menos_de_50_ms_por_passo_fora_do_modelo(tmp_path):
    k = volta(None, limites={"passos": 100})
    t0 = time.perf_counter()
    f, _ = correr(k, lambda v: diz("refazer " + "palavra " * 400), linha=Linha(tmp_path / "e.jsonl"))
    assert f.passos == 100 and (time.perf_counter() - t0) / 100 < 0.05
