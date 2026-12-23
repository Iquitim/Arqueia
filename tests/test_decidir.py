"""O SLM que decide pelo agente, as correções da pessoa e o fine-tuning."""

import json
import re
import subprocess
import sys
import time
import zipfile

import numpy as np
import pytest

from arqueia.agente import exemplos
from arqueia.dominio.grafo import Fio, Grafo, No
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.execucao.trabalhador import Preparo
from arqueia.exemplos import galeria
from arqueia.exportar.pacote import montar
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto import treino as tr
from arqueia.familias.texto.modelo import ModeloTexto, herdar, juntar
from arqueia.servico.avaliacoes import acrescentar
from arqueia.servico.modelos import Pronto
from test_agente import central, falar  # noqa: F401 (central é uma preparação do pytest)

# Escritas depois de o modelo estar pronto, e não usadas para ajustá-lo.
NOVAS = [
    ("algum pedido vai chegar atrasado no centro", "Prever casos"), ("quais entregas me preocupam mais", "Prever casos"), ("lista os pedidos arriscados", "Prever casos"),
    ("para onde o motorista vai primeiro", "Rota do dia"), ("quero ver o trajeto do dia", "Rota do dia"), ("qual parada vem depois", "Rota do dia"),
    ("quantos entregadores escalo no sábado", "Entregadores"), ("vai faltar entregador", "Entregadores"),
    ("e se o pedido tiver distância 40", "Risco de atraso"), ("qual a chance com chuva e distância 15", "Risco de atraso"), ("calcule o risco de um pedido com 8 itens", "Risco de atraso"),
    ("quantos pedidos chegam semana que vem", "Demanda da semana"), ("o movimento de sexta vai ser grande", "Demanda da semana"), ("me dá a previsão para 10 dias", "Demanda da semana"),
    ("anota que o bruno trocou a van", "Memória: guardar"), ("lembre-se de comprar fita", "Memória: guardar"), ("lê para mim as anotações", "Memória: ler"), ("quais lembretes eu deixei", "Memória: ler"),
    ("quem atende a região sul", "Grafo de conhecimento"), ("o que a carla dirige", "Grafo de conhecimento"), ("escreve um aviso de atraso para a marta", "Redator de avisos"), ("redige uma mensagem para o cliente", "Redator de avisos"),
    ("boa noite tudo bem", "Conversar"), ("o que você consegue fazer", "Conversar"), ("valeu pela ajuda", "Conversar"),
]


def decisor(lab, pid):
    g = lab.grafo(pid)
    n = next(n for n in g.nos if n.nome == "Decisor")
    return n, lab.modelos.no_fluxo(pid, n.id)


def test_decide_pedidos_que_nunca_viu(lab, central):  # noqa: F811
    _, m = decisor(lab, central[0])
    certos = sum(dc.chances(m.redes, m.dic, m.decisoes, p)["opcoes"][0][0] == r for p, r in NOVAS)
    assert certos >= 21, certos


def test_opcoes_desligadas_saem_da_conta(lab, central):  # noqa: F811
    _, m = decisor(lab, central[0])
    r = dc.chances(m.rede, m.dic, m.decisoes, "mostre a rota", {"Conversar", "Entregadores"})
    assert {o for o, _ in r["opcoes"]} == {"Conversar", "Entregadores"} and sum(p for _, p in r["opcoes"]) == pytest.approx(1, abs=1e-3)
    assert dc.chances(m.rede, m.dic, m.decisoes, "oi", {"nada disso"})["opcoes"] == []


def test_agente_decide_com_o_slm_e_mostra_as_chances(lab, central):  # noqa: F811
    itens, _ = falar(lab, *central, "qual a ordem das visitas?")
    d = next(i for i in itens if i["quem"] == "decisao")
    assert d["chances"][0][0] == "Rota do dia" and not d["duvida"]
    assert itens[-1]["fonte"] == "Rota do dia" and "Conversar" in itens[-1]["opcoes"]


def test_na_duvida_pergunta_e_a_escolha_vira_avaliacao(lab, central):  # noqa: F811
    pid, cap = central
    itens, _ = falar(lab, pid, cap, "blá xyz qwerty")
    fim = itens[-1]
    assert next(i for i in itens if i["quem"] == "decisao")["duvida"] and len(fim["sugere"]) == 3
    with pytest.raises(ErroArqueia, match="não vale mais"):
        lab.agente.escolher(pid, lab.grafo(pid), cap, fim["i"], "Outra coisa")
    n, _ = decisor(lab, pid)
    antes = lab.grafo(pid).fonte(n.id).params["arquivo"]
    marca = lab.agente.escolher(pid, lab.grafo(pid), cap, fim["i"], "Rota do dia")
    assert marca["certo_bloco"] == "Rota do dia"  # a tela só busca falas novas: a marca da antiga vem aqui
    while lab.agente.ver(pid, cap)["estado"] != "livre":
        time.sleep(0.02)
    novos = lab.agente.ver(pid, cap, fim["i"])["itens"]
    assert novos[-1]["fonte"] == "Rota do dia" and any(i["quem"] == "guardou" for i in novos)
    assert lab.grafo(pid).fonte(n.id).params["arquivo"] == antes  # nada entra no treino sem a pessoa pedir
    (a,) = lab.avaliacoes.lista(pid, cap)
    assert (a["pedido"], a["certo"], a["gostou"], a["usado"]) == ("blá xyz qwerty", "Rota do dia", False, False)


def test_correcao_e_aprendida(lab, central, tmp_path):  # noqa: F811
    n, m = decisor(lab, central[0])
    t = lab.modelos.tabela(central[0], lab.grafo(central[0]).fonte(n.id))
    pedido = "cadê o pessoal da logística"
    novo = acrescentar(t, [(pedido, "Entregadores", dc.CORRECAO)])
    c, d, partes = dc.corpus(dc.linhas(novo), "palavra", 900, 24)
    assert sum(l[2] == dc.CORRECAO for l in partes[0]) == dc.PESOS[dc.CORRECAO] and not any(l[2] == dc.CORRECAO for p in partes[1:] for l in p)
    rede, e = ModeloTexto(m.modelo["pecas"], c.vocab, 24, 1), tr.Estado()
    for _ in tr.treinar(rede, c, 200, 32, 0.003, 1, e):
        pass
    assert dc.chances(rede, c.dic, d, pedido)["opcoes"][0][0] == "Entregadores"


def test_prova_usa_moldes_que_nao_estudou():
    ls = [(f"{q} {r} {i} {k}", r, f"molde {r} {i}") for r in ("A", "B") for i in range(12) for k, q in enumerate(("um", "dois", "tres"))]
    a, b, c = dc.dividir(ls)
    assert a and b and c and not {l[2] for l in a} & {l[2] for l in b + c} and len(a) + len(b) + len(c) == len(ls)
    with pytest.raises(ErroArqueia, match="poucos exemplos"):
        dc.corpus(ls[:3], "palavra", 100, 16)


def test_so_a_decisao_conta_no_erro(lab, central):  # noqa: F811
    n, _ = decisor(lab, central[0])
    c, _, _ = dc.corpus(dc.linhas(lab.modelos.tabela(central[0], lab.grafo(central[0]).fonte(n.id))), "palavra", 900, 24)
    x, y = tr._lote(c, 24, 16, 1, 0)
    assert ((y >= 0).sum(1) == 1).all() and (y[y >= 0] >= c.rotulo0).all()
    assert ((x == c.rotulo0 - 1).sum(1) == 1).all()  # a omissão nunca esconde o separador


def test_exemplos_se_completam_sem_perder_o_que_havia(lab, central):  # noqa: F811
    pid, cap = central
    g = lab.grafo(pid)
    minha = Tabela.de_dicts([dict(zip(dc.COLUNAS, ("minha frase", "Rota do dia", ""), strict=True))])
    t, avisos = exemplos.para_agente(pid, g, cap, lab.fluxo, minha)
    ls = dc.linhas(t)
    assert not avisos and ls[0][0] == "minha frase" and sum(l[1] == "Rota do dia" for l in ls) == 1
    assert {l[1] for l in ls} == {*g.opcoes(cap), *dc.SEM_BLOCO}
    next(n for n in g.nos if n.nome == "Rota do dia").nome = "Caminho"
    lab.dep.gravar_grafo(pid, g)
    assert lab.modelos.situacao(pid, lab.grafo(pid))[cap]["nucleo"]["faltam"] == ["Caminho"]


def test_decisor_nao_escreve_nem_serve_de_ferramenta(lab, central):  # noqa: F811
    pid, cap = central
    n, m = decisor(lab, pid)
    g = lab.grafo(pid)
    assert g.nucleo(cap).id == n.id and n.rotulo not in g.opcoes(cap)
    from arqueia.servico.usar_modelos import continuar
    with pytest.raises(ErroArqueia, match="aprendeu a decidir"):
        continuar(m, "oi", 5)


def test_exportado_decide_igual(lab, central, tmp_path):  # noqa: F811
    pid = central[0]
    n, m = decisor(lab, pid)
    z = tmp_path / "m.zip"
    z.write_bytes(montar(m.ficha, lab.dep.pesos(pid, n.id, m.ficha["n"])))
    zipfile.ZipFile(z).extractall(tmp_path)
    s = subprocess.run([sys.executable, "escrever.py", "Quais vão atrasar?"], cwd=tmp_path, capture_output=True, encoding="cp1252" if sys.platform == "win32" else "utf-8", check=True).stdout
    o = dc.chances(m.redes, m.dic, m.decisoes, "Quais vão atrasar?")["opcoes"][0]
    assert re.match(rf"\s*{100 * o[1]:.1f}%  {re.escape(o[0])}", s), s


def test_comite_decide_pela_media_e_uma_rede_so_continua_valendo(lab, central):  # noqa: F811
    _, m = decisor(lab, central[0])
    assert len(m.redes) == dc.COMITE == m.decisoes["comite"]
    um = [dict(map(tuple, dc.chances(q, m.dic, m.decisoes, "qual a ordem das visitas")["opcoes"])) for q in m.redes]
    juntas = dict(map(tuple, dc.chances(m.redes, m.dic, m.decisoes, "qual a ordem das visitas")["opcoes"]))
    assert all(juntas[r] == pytest.approx(np.mean([u[r] for u in um]), abs=2e-4) for r in juntas)
    pesos = {**juntar(m.redes[:1]), "erros": m.erros}  # como nas versões feitas antes da 0.2.3
    velho = Pronto({**m.ficha, "modelo": {**m.modelo, "decisoes": {k: v for k, v in m.decisoes.items() if k in ("rotulos", "sep", "exemplos")}}}, pesos)
    assert len(velho.redes) == 1 and dict(map(tuple, dc.chances(velho.redes, velho.dic, velho.decisoes, "qual a ordem das visitas")["opcoes"])) == um[0]
    assert "visit" in dc.conhecidas(velho.dic, velho.decisoes)


def test_treina_pausa_e_continua_o_comite(lab, central):  # noqa: F811
    pid = central[0]
    n, _ = decisor(lab, pid)
    g = lab.grafo(pid)
    g.no(n.id).params.update(passos=100, semente=5)
    lab.dep.gravar_grafo(pid, g)
    ass = g.assinatura(n.id)
    lab.modelos.treinar(pid, g, n.id)
    fim = time.monotonic() + 60
    while (e := lab.modelos.andamento(pid, n.id, ass, 0))["passo"] < 60:
        assert time.monotonic() < fim and e["estado"] != "falhou", e
        time.sleep(0.01)
    lab.modelos.parar(pid, n.id, False)
    while (e := lab.modelos.andamento(pid, n.id, ass, 0))["estado"] == "pausando":
        time.sleep(0.05)
    assert e["estado"] == "pausado"
    m, _ = _treinar(lab, pid, n.id)
    assert len(m.redes) == dc.COMITE and not np.allclose(m.redes[0].w[f"{m.rede.emb['id']}.tabela"], m.redes[1].w[f"{m.rede.emb['id']}.tabela"])


# ---------------------------------------------------------------- projetos antigos
def test_projeto_antigo_leva_o_llm_e_o_prompt_para_o_lugar_novo():
    g = Grafo(nos=[No(id="a", tipo="cap_agente"), No(id="p", tipo="pedido", pai="a"), No(id="c", tipo="condutor", pai="a", params={"tipo": "ollama", "modelo": "qwen", "instrucoes": "Seja breve.", "limite": 4}), No(id="r", tipo="resposta", pai="a")], fios=[Fio(de="p", para="c"), Fio(de="c", para="r")]).conferir_forma()
    assert g.nucleo("a").params["modelo"] == "qwen" and g.no("a").params["instrucoes"] == "Seja breve." and g.no("c").params["limite"] == 4
    assert len(g.conferir_forma().nos) == 5  # atualizar de novo não repete o bloco


def test_ajustes_novos_nao_invalidam_versoes_antigas(lab):
    for q in ("licao", "desenhos", "central"):
        pid = galeria.abrir(lab, q)
        s = lab.modelos.situacao(pid, lab.grafo(pid))
        assert all(x["salva"] == 1 for x in s.values() if x["familia"] == "texto"), q


# ---------------------------------------------------------------- fine-tuning
def _treinar(lab, pid, cap):
    g = lab.grafo(pid)
    lab.modelos.treinar(pid, g, cap)
    fim = time.monotonic() + 60
    while (e := lab.modelos.andamento(pid, cap, g.assinatura(cap), 10**9))["estado"] not in ("concluído", "falhou"):
        assert time.monotonic() < fim
        time.sleep(0.05)
    assert e["estado"] == "concluído", e
    return lab.modelos.versao(pid, cap, e["versao"]), e


def test_fine_tuning_continua_do_modelo_pronto(lab):
    pid = galeria.abrir(lab, "licao")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.tipo == "cap_texto")
    base = lab.modelos.versao(pid, cap, 1)
    g.no(cap).params.update(partida="ajuste", base=None, passos=50, taxa=1)
    assert "Continuar de" in g.problemas(cap)[0]["texto"]
    g.no(cap).params["base"] = {"cap": cap, "n": 1}
    lab.dep.gravar_grafo(pid, g)
    assert lab.modelos.custo(pid, g, cap)["vocabulario"] == base.modelo["vocab"]
    m, e = _treinar(lab, pid, cap)
    assert e["curva_prova"][0][1] == pytest.approx(base.ficha["medidas"]["erro"], rel=0.05)  # já começa sabendo
    assert m.modelo["dicionario"] == base.modelo["dicionario"] and m.antes.shape == (base.modelo["vocab"], 64)
    np.testing.assert_allclose(m.antes, base.rede.w[f"{base.rede.emb['id']}.tabela"], atol=1e-6)
    lab.modelos.apagar(pid, cap, m.ficha["n"])
    g.no(cap).params["base"] = {"cap": cap, "n": 9}
    with pytest.raises(ErroArqueia, match="não existe mais"):
        lab.modelos.custo(pid, g, cap)


def test_fine_tuning_recusa_outro_desenho_e_outro_tipo_de_dado(lab):
    pid = galeria.abrir(lab, "licao")
    g = lab.grafo(pid)
    cap = next(n.id for n in g.nos if n.tipo == "cap_texto")
    g.no(cap).params.update(partida="ajuste", base={"cap": cap, "n": 1})
    next(p for p in g.filhos(cap) if p.tipo == "embedding").params["d"] = 32
    with pytest.raises(ErroArqueia, match="peças precisam ser iguais"):
        lab.modelos.custo(pid, g, cap)
    tipo, arq, _ = galeria.dado_pronto(lab, pid, "imagem")
    g.nos.append(No(id="m", tipo=tipo, params={"arquivo": arq}))
    g.fios = [f for f in g.fios if f.para != cap] + [Fio(de="m", para=cap)]
    with pytest.raises(ErroArqueia, match="outro tipo de dado"):
        lab.modelos.custo(pid, g.conferir_forma(), cap)


def test_herdar_casa_as_pecas_pela_ordem(lab):
    pid = galeria.abrir(lab, "licao")
    m = lab.modelos.versao(pid, next(n.id for n in lab.grafo(pid).nos if n.tipo == "cap_texto"), 1)
    pecas = json.loads(re.sub(r'"n(\d+)"', r'"z\1"', json.dumps(m.modelo["pecas"])))
    novo = ModeloTexto(pecas, m.modelo["vocab"], m.modelo["contexto"], pesos=herdar(m.modelo, m.rede.w, pecas, m.modelo["vocab"], m.modelo["contexto"]))
    ids = np.array([[3, 4, 5]])
    np.testing.assert_allclose(novo.ida(ids), m.rede.ida(ids), atol=1e-5)
    assert Preparo.partida  # usado pelo processo de treino
