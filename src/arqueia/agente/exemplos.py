"""Pedidos de exemplo para ensinar um SLM a decidir. Partem do que está ligado ao agente: o tipo, o nome e os dados de cada bloco.

Cada molde vira algumas frases. A prova usa moldes inteiros que o modelo não estudou, e não só outro nome no mesmo molde.
"""

from __future__ import annotations

import random
import re
from typing import Any

from arqueia.agente.ferramentas import Ferramenta, montar
from arqueia.dominio.grafo import Grafo
from arqueia.dominio.tabela import Tabela
from arqueia.erros import ErroArqueia
from arqueia.familias.texto import decidir as dc
from arqueia.familias.texto.decidir import COLUNAS, CONVERSAR, CORRECAO
from arqueia.servico.fluxo import Fluxo

POR_MOLDE = 4
_TABELA = "{m} {nome}|{m} os dados de {nome}|lista de {nome}|quais são os itens de {nome}|quantas linhas tem {nome}|qual a soma de {num} em {nome}|qual a média de {num}|qual o maior {num}|qual o menor {num}|{num} acima de {n}|{num} abaixo de {n}|quais têm {num} maior que {n}|{m} só {v}|quantos são de {v}|os de {v}|como está {v}|o que tem de {v} em {nome}|total de {num}|{num} de {v}|abre a tabela {nome}|{nome} com {v}|me passa {nome}|detalhes de {v}|quem tem mais {num}|quem tem menos {num}"
MOLDES: dict[str, str] = {
    "tabela": _TABELA,
    "aplicar": "quais vão {alvo}|quem deve {alvo}|algum vai {alvo}|quantos vão {alvo}|{v} vai {alvo}|quais podem {alvo} em {v}|{m} os casos de {alvo}|lista de {alvo}|tem {alvo} hoje|{alvo} de {v}|quem tem mais risco|quais têm mais chance|quais estão em risco|qual a previsão para {v}|{m} as previsões|quantos devem {alvo}|{v} está em risco|lista dos casos com risco|quem preocupa mais|quais casos merecem atenção|tem algum caso crítico|quantos casos estão em perigo|{m} os casos previstos|quais os piores casos|qual é o mais arriscado|o que deve dar problema|{v} vai dar problema|me avisa quem está em risco|previsão de cada linha|chance de {v}|tem risco em {v}|quem devo olhar primeiro|risco dos casos de hoje|{alvo} em {v}|de quem é o maior risco|qual {item} tem mais risco|o {item} de {v} vai {alvo}|algum {item} preocupa|quais {itens} vão {alvo}|quantos {itens} devem {alvo}|{item} de {v} em risco|{itens} com problema em {v}|situação do {item} de {v}|os {itens} de {v} estão bem|{m} os {itens}|tem {item} atrasado ou parado|quem corre perigo|qual linha preocupa",
    "rota": "qual a rota|{m} a rota|qual a ordem das visitas|por onde começar|por onde eu passo primeiro|qual a primeira parada|qual a última parada|qual o melhor caminho|qual o caminho mais curto de todos|em que ordem visitar|qual o trajeto|quantos quilômetros tem o percurso|sequência de paradas|depois da primeira parada qual vem|próxima parada|para onde vou depois|qual o roteiro|roteiro do dia|caminho de hoje|onde termina a rota|que ordem seguir|distância total do percurso|quantas paradas são|{v} é qual parada|trajeto das visitas",
    "dimensionar": "quantos {rec} eu preciso|quantos {rec} são precisos|quanta gente preciso|quantas pessoas chamar|qual o tamanho da equipe|{rec} para amanhã|preciso de mais {rec}|quantos {rec} por dia|tenho {rec} suficientes|quantas pessoas escalar|a equipe dá conta do trabalho|falta gente|sobra gente|quantos trabalham na semana|{m} a escala|escala da semana|devo contratar mais|dá para atender com menos {rec}|quantas pessoas no dia mais cheio|time necessário|número de {rec}|quantas vagas abrir|reforço na equipe|quantos {rec} no próximo dia|dimensionar {rec}",
    "escolher": "o que cabe no limite|o que escolher primeiro|quais foram escolhidos|quem entrou na escolha|o que ficou de fora|quais são prioridade|qual a prioridade|o que fazer primeiro|qual a melhor combinação|quais valem mais a pena|quanto do limite foi usado|{v} foi escolhido|{v} entrou na lista|{m} os escolhidos|lista de prioridades|o que devo atender antes|seleção de hoje|quais compensam|sobrou espaço no limite|quais cabem no tempo|o que é mais importante agora|por que {v} ficou de fora|os selecionados|quantos couberam|quem sai na frente",
    "distribuir": "quem faz o quê|como ficou a divisão|qual a tarefa de {v}|quem ficou com {v}|{m} a divisão|quanto trabalho tem cada um|quem está mais carregado|quem está mais livre|dividir entre as pessoas|partes de cada um|a divisão ficou justa|tarefas de cada pessoa|o que a pessoa 1 faz|o que a pessoa 2 faz|distribuição do trabalho|quem pega {v}|responsável por {v}|carga de cada um|como repartir|quem tem mais tarefas|quem cuida de {v}|separar por pessoa|grupo de cada item|quem ficou com menos|{m} por pessoa",
    "regras": "o que fazer com {v}|qual a ação para {v}|qual a decisão de {v}|{m} as decisões|o que devo fazer|quais ações tomar|quantos precisam de ação|que atitude tomar|como agir com {v}|qual o próximo passo para {v}|ações de hoje|quem preciso contatar|lista de ações|qual regra valeu para {v}|quem não precisa de nada|o que ficou decidido|decisão de cada linha|quem recebe qual ação|qual a recomendação|o que você recomenda para {v}|encaminhamento de {v}|providências do dia|quem é urgente|tratamento de {v}|a ação indicada",
    "pares": "quem ficou com quem|quais são os pares|{m} os pares|com quem {v} ficou|par de {v}|quem combina com {v}|quais duplas se formaram|melhor combinação para {v}|{v} foi com qual|as duplas|quem sobrou sem par|formação dos pares|nota de cada par|qual o melhor par|combinação final",
    "escrever": "{m} os textos escritos|quais mensagens foram escritas|qual a mensagem de {v}|o texto para {v}|o que foi escrito para {v}|{m} as mensagens|quantos textos saíram certos|leia a mensagem de {v}|mensagens prontas|quais textos deram errado|o aviso de {v}|recado para {v}|cartas prontas|textos conferidos|comunicação para {v}|quantas mensagens saíram|que mensagem {v} recebe|avisos escritos|redações prontas|mensagem enviada a {v}",
    "resumir": "resumo por {cv}|total por {cv}|quanto dá cada {cv}|{m} o resumo|qual {cv} tem mais|qual {cv} tem menos|somas por {cv}|comparar os grupos|números por grupo|quanto tem {v} no total|visão geral por {cv}|quantos em cada {cv}|resumo dos grupos|agrupado por {cv}|total geral|balanço por {cv}|quadro resumido|qual grupo lidera|participação de {v}|consolidado",
    "caso": "e se {num} for {n}|qual o risco com {num} {n}|chance de {alvo} com {num} {n}|simule {num} {n}|simular um caso novo|prever um caso com {v}|se {num} subir para {n} o que acontece|um caso de {v} com {num} {n}|calcule a chance para {num} {n}|qual a previsão se {num} for {n}|o que acontece se for {v}|e se for {v}|teste com {num} {n}|imagine {num} de {n}|supondo {v} e {num} {n}|com {num} {n} dá {alvo}|um novo caso com {num} {n} e {v}|{num} {n} e {v}|{num} igual a {n} muda o resultado|hipótese de {num} {n}|previsão para um caso inventado|estime com {num} {n}|e com {n} de {num}|se fosse {v} seria {alvo}|vale a pena com {num} {n}|um {item} com {num} {n} vai {alvo}|simule um {item} de {n} {num}|e se o {item} for de {v}|um {item} novo em {v} com {num} {n}|{item} de {n} {num} em {v} vai {alvo}",
    "serie": "qual a previsão da semana|previsão para {n} dias|como será amanhã|quanto teremos amanhã|{m} a previsão de {nome}|o movimento vai crescer|vai aumentar ou diminuir|quanto esperar nos próximos dias|qual a tendência|próximos {n} dias|como vai ser a próxima semana|estimativa para sexta|estimativa para segunda|quanto vem por aí|quais os próximos valores|{nome} de amanhã|vai cair|vai subir nos próximos dias|qual o dia mais cheio|qual o dia mais fraco|projeção da semana|futuro de {nome}|expectativa para o mês|daqui a {n} dias como estará|quanto deve dar no sábado|quantos {valor} teremos {dia}|{valor} esperados para {dia}|vai ter muitos {valor}|quantos {valor} vêm {dia}|previsão de {valor}|a quantidade de {valor} vai subir|{valor} dos próximos {n} dias|demanda de {dia}|a demanda vai mudar",
    "texto": "escreva um texto|escreva uma mensagem|redija um aviso|continue este texto|complete a frase|crie uma mensagem para {gente}|invente um texto|escreve um recado para {gente}|gere um texto novo|faça uma redação|use {nome}|peça para {nome} escrever|componha uma mensagem|rascunhe um aviso|quero um texto sobre isso|monte uma mensagem curta|escreva algo para {gente}|produza um texto|formule um aviso|termine a frase",
    "comparar": "qual modelo é melhor|compare os modelos|qual errou menos|qual foi o melhor modelo|diferença entre os modelos|quem ganhou a comparação|{m} a comparação|qual método usar|os modelos empataram|desempenho dos modelos|qual modelo acerta mais|ranking dos modelos|vale trocar de modelo|qual deles é mais preciso|comparação de resultados",
    "guardar": "lembre que {gente} saiu de férias|lembre que {gente} está doente|anote que {coisa} quebrou|guarde que {dia} é feriado|não esqueça que {dia} tem reunião|memorize que {gente} prefere a tarde|anote ligar para {gente}|lembre de avisar {gente}|salve que {coisa} chegou|registre que {gente} mudou de turno|guarda aí que {coisa} está pronta|anota que {dia} não abre|quero que você lembre que {gente} viaja {dia}|não se esqueça de {coisa}|lembrete {coisa} {dia}|tome nota {gente} vem {dia}|grave que {coisa} é urgente|deixe anotado que {coisa} atrasou|lembra que {gente} gosta de café|coloque na memória que {coisa} acabou|para lembrar {dia} tem entrega|fica registrado que {gente} confirmou|anote o seguinte {coisa}|guarde essa informação {gente} é nova|não deixe eu esquecer de {coisa}",
    "lembrar": "o que você lembra|o que você anotou|quais são suas anotações|{m} a memória|o que eu pedi para guardar|quais recados você tem|leia as anotações|o que está guardado|tem alguma anotação|quais lembretes existem|o que você sabe sobre mim|o que eu te contei|repita o que anotou|{m} os lembretes|o que tem na memória|lista de anotações|recorda o que falei|você guardou alguma coisa|relembre os recados|{m} tudo que foi anotado|o que ficou registrado|quais notas você tem|me lembra do que eu disse|havia algum lembrete|o que eu tinha pedido para lembrar",
    "grafo": "quem {rel} {b}|o que {a} {rel}|o que você sabe sobre {a}|fale de {a}|fale sobre {b}|quem é {a}|qual a ligação entre {a} e {b}|{a} {rel} o quê|o que tem a ver com {b}|quem está ligado a {b}|relações de {a}|{b} é de quem|com o que {a} trabalha|quem usa {b}|quem cuida de {b}|me conte sobre {a}|quem responde por {b}|{a} tem relação com quem|informações sobre {a}|fatos sobre {b}|de quem é {b}|{a} está ligado a quê|o que se sabe de {b}|conexões de {a}|qual o papel de {a}",
    "fora": "use {nome}|pergunte a {nome}|consulte {nome}|peça ajuda a {nome}|o que {nome} diz|chame {nome}|busque em {nome}|abra {nome}|procure em {nome}|fale com {nome}|quero usar {nome}|veja com {nome}|acione {nome}|rode {nome}|mande para {nome}",
    CONVERSAR: "oi|olá|bom dia|boa tarde|boa noite|oi tudo certo|obrigado|valeu|muito bom|quem é você|quem está falando|se apresente|você é quem|o que você faz|o que você sabe fazer|como você funciona|me ajude|preciso de ajuda|o que posso perguntar|até logo|tchau|legal|ok|entendi|você é um robô|qual o seu nome|oi agente|olá tudo joia|quais são suas funções|me explica o que você consegue fazer|beleza|perfeito obrigado|agradeço|tudo tranquilo|e aí|parabéns|gostei|como usar você|adeus|você está aí|alô|que bom|certo|oi de novo|não era isso|deixa para lá|esquece|nada não|show|obrigada pela ajuda",
}
_GENTE = ("Ana", "Bruno", "Carla", "João", "Hugo", "Marta", "Paulo", "Lia", "o gerente", "o cliente")
_COISA = ("a van", "a impressora", "o relatório", "o pagamento", "a chave", "o estoque", "a encomenda", "a porta", "o café", "o contrato")
_DIA = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "amanhã", "hoje")
_MOSTRE = ("mostre", "me mostra", "quero ver", "me diga", "ver", "abre", "me fala")
_ANTES = ("", "", "", "oi ", "por favor ", "então ", "agora ", "preciso saber ", "queria saber ", "me diz ", "e ", "você sabe ")
_DEPOIS = ("", "", "", "", " por favor", " agora", " hoje", " aí", " para mim")


def rotulo(f: Ferramenta) -> str:
    """O nome da opção. A memória tem duas ações, então o nome diz qual."""
    return f"{f.rotulo}: guardar" if f.tipo == "guardar" else f"{f.rotulo}: ler" if f.tipo == "lembrar" else f.rotulo


def flexoes(p: str) -> list[str]:
    """Outros jeitos de dizer o que se prevê: “atrasou” também é atrasar, atraso e atrasado."""
    if re.fullmatch(r"\w{4,}ou", p):
        q = p[:-2]
        return [f"{q}ar", f"{q}o", f"{q}os", f"{q}ado", f"{q}ada", f"{q}ados", f"{q}ar"]
    if re.fullmatch(r"\w{3,}(iu|eu)", p):
        q, i = p[:-2], p[-2]
        return [f"{q}{i}r", f"{q}ída" if i == "i" else f"{q}ida", f"{q}{i}ndo", f"{q}{i}r"]
    return [p]


def assunto(g: Grafo, nid: str) -> dict[str, list[str]]:
    """As palavras do negócio, tiradas dos nomes das tabelas que alimentam o bloco: “Pedidos de hoje” ensina pedido e pedidos."""
    pilha, vistos, out = [nid], set(), {"item": [], "itens": [], "valor": []}
    while pilha:
        if (a := pilha.pop()) in vistos:
            continue
        vistos.add(a)
        n = g.no(a)
        pilha += [q.id for q in g.ligados(a)]
        if n.tipo == "serie" and n.params.get("valor"):
            out["valor"].append(str(n.params["valor"]).lower())
        elif n.tipo == "tabela" and (m := re.match(r"(\w{3,}[aeo])s\b", n.rotulo.lower())):
            out["item"].append(m[1])
            out["itens"].append(m[0])
    return out


def _valores(f: Ferramenta, tipo: str, sobre: dict[str, list[str]]) -> dict[str, list[str]]:
    v: dict[str, list[str]] = {**sobre, "nome": [f.rotulo], "m": list(_MOSTRE), "gente": list(_GENTE), "coisa": list(_COISA), "dia": list(_DIA)}
    if f.tipo == "tabela":
        t = f.dado
        v["num"] = [c for c in t.nomes if t.tipos[c] == "numero" and ":" not in c][:8]
        v["cv"] = [c for c in t.nomes if t.tipos[c] == "tipo"][:6]
        v["v"] = [str(x) for c in v["cv"] for x in dict.fromkeys(t.col[c].tolist()[:200]) if 1 < len(str(x)) < 24][:40]
        if tipo == "aplicar":
            v["alvo"] = [c.split(":")[0].replace(" previsto", "") for c in t.nomes if ": chance de" in c or " previsto" in c][:2]
            v["alvo"] = [x for a in v["alvo"] for x in flexoes(a)]
    elif f.tipo == "caso":
        ps = f.dado.modelo["preparo"]
        v["num"] = [p["coluna"] for p in ps if p["tipo"] == "numero"][:8]
        v["v"] = [str(x) for p in ps if p["tipo"] != "numero" for x in p["valores"][:6]]
        v["alvo"] = flexoes(f.dado.modelo["alvo"])
    elif f.tipo == "grafo":
        v["a"], v["rel"], v["b"] = ([q[i] for q in f.dado] for i in range(3))
    return v


def _encher(molde: str, v: dict[str, list[str]], r: random.Random) -> str | None:
    falta = False

    def um(m: re.Match[str]) -> str:
        nonlocal falta
        if m[1] == "n":
            return str(r.randint(2, 60))
        if not v.get(m[1]):
            falta = True
            return ""
        return r.choice(v[m[1]])

    t = re.sub(r"\{(\w+)\}", um, molde)
    return None if falta else f"{r.choice(_ANTES)}{t}{r.choice(_DEPOIS)}".lower()


def criar(fs: list[tuple[Ferramenta, str, dict[str, Any], dict[str, list[str]]]], semente: int = 7) -> list[dict[str, str]]:
    """``fs``: (ferramenta, tipo do bloco, ajustes dele, palavras do assunto). Devolve linhas prontas para virar a tabela de exemplos."""
    r, out, vistos = random.Random(semente), [], set()  # noqa: S311 (só varia as frases)

    def por(rot: str, tipo: str, v: dict[str, list[str]]) -> None:
        for i, molde in enumerate(MOLDES[tipo].split("|")):
            for _ in range(POR_MOLDE):
                t = _encher(molde, v, r)
                if t and t not in vistos:
                    vistos.add(t)
                    out.append(dict(zip(COLUNAS, (t, rot, f"molde {rot} {i + 1}"), strict=True)))

    feitos = set()
    for f, tipo, params, sobre in fs:
        if (rot := rotulo(f)) in feitos:
            continue
        feitos.add(rot)
        qual = tipo if tipo in MOLDES else f.tipo if f.tipo in MOLDES else "tabela"
        v = _valores(f, tipo, sobre)
        if qual == "dimensionar":
            v["rec"] = [str(params.get("recurso", "pessoas")), f.rotulo]
        por(rot, qual, v)
    por(CONVERSAR, CONVERSAR, {})
    return out


def para_agente(pid: str, g: Grafo, cap: str, fluxo: Fluxo, velhas: Tabela | None = None) -> tuple[Tabela, list[str]]:
    """(exemplos, avisos). Com ``velhas``, só acrescenta as opções que ainda não estão lá: nada que a pessoa escreveu se perde."""
    fs, avisos = montar(pid, g, cap, fluxo, lambda *_: None)
    pecas = [(f, g.no(f.no).tipo, g.no(f.no).params, assunto(g, f.no)) for f in fs]
    for n in g.filhos(cap):  # as de fora não são abertas aqui: basta o nome
        if n.tipo in ("mcp", "a2a") and n.id in g.usados(cap):
            pecas.append((Ferramenta(n.rotulo, n.id, n.rotulo, "", {}, lambda _: "", "fora"), n.tipo, n.params, {}))
    if not pecas:
        raise ErroArqueia("O agente ainda não tem nada para usar. Ligue a ele modelos, tabelas ou decisões e tente de novo." + (f" {avisos[0]}" if avisos else ""))
    tem = [dict(zip(COLUNAS, l, strict=True)) for l in dc.linhas(velhas)] if velhas else []
    ja = {l["usar"] for l in tem}
    return Tabela.de_dicts(tem + [l for l in criar(pecas) if l["usar"] not in ja]), avisos


def corrigir(t: Tabela, pedido: str, usar: str) -> Tabela:
    """Uma correção vale mais que um exemplo: no treino, ela se repete, e nunca vai para a prova."""
    limpo = dc.limpar(pedido)
    fica = [l for l in dc.linhas(t) if not (l[2] == CORRECAO and dc.limpar(l[0]) == limpo)]
    return Tabela.de_dicts([dict(zip(COLUNAS, l, strict=True)) for l in [*fica, (pedido.strip()[:300], usar, CORRECAO)]])
