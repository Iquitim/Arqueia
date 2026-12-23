"""Três equipes prontas, uma de cada jeito de dividir o trabalho. Os dados são inventados, e nenhuma precisa de um LLM."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from arqueia.dominio.grafo import Fio
from arqueia.exemplos import dados

if TYPE_CHECKING:
    from arqueia.exemplos.galeria import Mesa

COLUNA, LARGA, ALTURA = 186, 290, 86  # no grafo, os fios levam escrita a condição, e precisam de espaço

PROVA = [{"pedido": p, "esperado": e} for p, e in (("quem atende o Norte?", "Carla"), ("qual a rota de hoje?", "ordem"), ("quais pedidos vão atrasar?", "chance de sim"), ("quem dirige a van azul?", "Bruno"))]


def _equipe(m: Mesa, x: float, y: float, nome: str, forma: str, agentes: dict[str, str], lugares: dict[str, tuple[int, int]], fios: list[Any], **p: Any) -> None:
    """``agentes``: agente → a parte dele. ``lugares``: (coluna, linha) de cada peça. ``fios``: pares, com ``pedido`` e ``resposta`` nas pontas."""
    cap = m.no("cap_equipe", x, y, nome, forma=forma, **p)
    onde = {"pedido": (0, 0), "resposta": (max(c for c, _ in lugares.values()) + 1, 0)} | lugares
    pecas = {}
    for k, tipo in (("pedido", "chegada"), *((a, "membro") for a in agentes), ("resposta", "entrega")):
        c, l = onde[k]
        pecas[k] = m.no(tipo, 20 + c * (LARGA if forma == "grafo" else COLUNA), 60 + l * ALTURA, None, cap, **({"agente": k, "tarefa": agentes[k]} if tipo == "membro" else {}))
    m.liga(cap, *agentes)
    m.g.fios += [Fio(de=pecas[a], para=pecas[b], **(x[0] if x else {})) for a, b, *x in fios]


def supervisor(m: Mesa) -> None:
    his, hoje = m.tabela(0, 0, "Entregas passadas", dados.entregas_passadas()), m.tabela(0, 120, "Pedidos de hoje", dados.pedidos_de_hoje())
    mov = m.tabela(0, 420, "Movimento diário", dados.movimento(), "serie", valor="pedidos", data="dia")
    ris = m.cap("tabela", 290, 0, "Risco de atraso", ["colunas", ("floresta", {"arvores": 40}), "decisao"], alvo="atrasou")
    dem = m.cap("serie", 290, 400, "Demanda da semana", ["historico", "ciclo", "suave", "prever"])
    ap = m.no("aplicar", 610, 60, foco="sim")
    ro, eq = m.no("rota", 610, 190, "Rota do dia"), m.no("dimensionar", 610, 410, "Entregadores", cada=38)
    ent = m.cap("agente", 910, 80, "Entregas", funcao="Cuida dos pedidos do dia: risco de atraso, ordem das visitas e rota.", quando="o pedido fala de atraso, cliente, rota ou visita")
    pes = m.cap("agente", 910, 400, "Pessoas", funcao="Cuida da equipe: quantos entregadores chamar, a demanda dos próximos dias e quem atende cada região.", quando="o pedido fala de gente, escala, demanda ou região")
    gr = m.no("conhecimento", 20, 146, None, pes, fatos=[["Norte", "é atendido por", "Carla"], ["Sul", "é atendido por", "Bruno"], ["Leste", "é atendido por", "Bruno"], ["Bruno", "dirige", "a van azul"], ["Carla", "dirige", "a moto"]])
    che = m.cap("agente", 1230, 240, "Coordenador", funcao="Recebe o pedido e escolhe quem responde.")
    m.liga(m.dentro(pes, "condutor"), gr)
    m.liga(ris, his)
    m.liga(dem, mov)
    m.liga(ap, hoje, ris)
    m.liga(ro, hoje)
    m.liga(eq, dem)
    m.liga(ent, ap, ro, ris)
    m.liga(pes, eq, dem)
    m.decisor(290, 220, ent, "equipe-entregas")
    m.decisor(290, 560, pes, "equipe-pessoas")
    m.decisor(610, 700, che, "equipe-chefe")
    _equipe(m, 1550, 240, "Central", "supervisor", {che: "", ent: "", pes: ""}, {che: (2, 0), ent: (1, 1), pes: (1, 2)}, [("pedido", che), (che, "resposta"), (ent, che), (pes, che)], prova=PROVA)


def sequencia(m: Mesa) -> None:
    mov, tar = m.tabela(0, 20, "Movimento diário", dados.movimento(), "serie", valor="pedidos", data="dia"), m.tabela(0, 260, "Tarefas do dia", dados.tarefas())
    dem = m.cap("serie", 290, 0, "Demanda da semana", ["historico", "ciclo", "suave", "prever"])
    eq = m.no("dimensionar", 610, 130, "Entregadores", cada=38)
    es = m.no("escolher", 610, 260, "O que cabe no dia", valor="importância", custo="minutos", limite=900)
    a = m.cap("agente", 910, 0, "Previsão", funcao="Diz quantos pedidos esperar.", devolve="numeros")
    b = m.cap("agente", 910, 130, "Escala", funcao="Diz quantos entregadores chamar.", devolve="numeros")
    c = m.cap("agente", 910, 260, "Tarefas", funcao="Diz o que fazer no dia.", devolve="lista")
    m.liga(dem, mov)
    m.liga(eq, dem)
    m.liga(es, tar)
    m.liga(a, dem)
    m.liga(b, eq)
    m.liga(c, es)
    _equipe(m, 1240, 110, "Resumo da manhã", "sequencia", {a: "Qual a previsão da demanda para amanhã?", b: "Quantos entregadores preciso amanhã?", c: "Mostre O que cabe no dia"}, {a: (1, 0), b: (2, 0), c: (3, 0)}, [("pedido", a), (a, b), (b, c), (c, "resposta")])


def grafo(m: Mesa) -> None:
    his, hoje = m.tabela(0, 60, "Quem já saiu ou ficou", dados.clientes_passados()), m.tabela(0, 230, "Clientes de agora", dados.clientes_de_agora())
    ris = m.cap("tabela", 290, 40, "Risco de saída", ["colunas", "escala", "linear", "decisao"], alvo="saiu")
    ap = m.no("aplicar", 610, 200, foco="sim")
    es = m.no("escolher", 910, 140, "Quem recebe oferta", valor="saiu: chance de sim", custo="custo da oferta", limite=600)
    re = m.no("regras", 910, 270, "O que fazer", nome="ação", senao="acompanhar", regras=[{"coluna": "reclamações", "op": ">=", "valor": "3", "resposta": "resolver a reclamação"}, {"coluna": "saiu: chance de sim", "op": ">=", "valor": "30", "resposta": "mandar mensagem"}])
    a = m.cap("agente", 1210, 0, "Análise", funcao="Calcula a chance de um cliente sair.", devolve="numeros")
    b = m.cap("agente", 1210, 130, "Oferta", funcao="Diz quem recebe oferta dentro do orçamento.", devolve="lista")
    c = m.cap("agente", 1210, 260, "Acompanhamento", funcao="Diz a ação de rotina para cada cliente.", devolve="lista")
    m.liga(ris, his)
    m.liga(ap, hoje, ris)
    m.liga(es, ap)
    m.liga(re, ap)
    m.liga(a, ris)
    m.liga(b, es)
    m.liga(c, re)
    _equipe(m, 1540, 100, "Retenção", "grafo", {a: "", b: "Mostre Quem recebe oferta", c: "Mostre O que fazer"}, {a: (1, 0), b: (2, 0), c: (2, 1)}, [
        ("pedido", a), (a, b, {"se": {"op": "contem", "valor": "saiu: sim"}}), (a, c, {"se": {"op": "senao"}}), (b, "resposta"), (c, "resposta")])
