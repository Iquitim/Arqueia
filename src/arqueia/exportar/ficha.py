"""A ficha que acompanha todo pacote (RF-1031): para que serve, com que dados, como foi medido, até onde vai e com que licença."""

from __future__ import annotations

from typing import Any

SEM_ORIGEM = "Dados da própria pessoa, ou de um exemplo da Arqueia. A licença é a que ela decidir."


def para_que(f: dict[str, Any]) -> str:
    m = f["modelo"]
    if f["familia"] == "tabela":
        return f"Olha {', '.join(p['coluna'] for p in m['preparo'])} e {'responde' if m['tarefa'] == 'classificar' else 'estima'} a coluna {m['alvo']}."
    if f["familia"] == "serie":
        return f"Prevê os próximos {m['horizonte']} períodos de uma série."
    if m.get("decisoes"):
        return f"Lê um pedido e escolhe entre {len(m['decisoes']['rotulos'])} opções: {', '.join(m['decisoes']['rotulos'])}."
    if m.get("midia"):
        return f"Cria itens destes tipos: {', '.join(m['midia']['rotulos'])}."
    return "Continua um texto, no estilo dos textos que estudou."


def limites(f: dict[str, Any]) -> list[str]:
    m = f["modelo"]
    l = {
        "tabela": ["Só vale para casos parecidos com os do estudo. Fora das faixas que ele viu, a resposta é um palpite.", "Mostra o que costuma andar junto, e não o que causa o quê."],
        "serie": ["Supõe que o futuro repete o jeito do passado. Uma mudança brusca só aparece depois de acontecer.", "Quanto mais longe, maior o erro."],
        "texto": [f"Lê até {m.get('contexto')} tokens de uma vez.", "É pequeno, e só conhece o assunto dos dados de treino. Não sabe se o que escreve é verdade."],
    }[f["familia"]]
    if f["familia"] == "texto" and m.get("decisoes"):
        l = [l[0], "Um pedido fora das opções pode receber mesmo assim uma opção. Confira a chance antes de agir."]
    return l


def leva_dados(f: dict[str, Any]) -> str:
    """O aviso de RF-1032: o que há da pessoa dentro do arquivo. Vazio quando não há."""
    if any(p["tipo"] == "vizinhos" for p in f["modelo"]["pecas"]):
        return "O método Vizinhos guarda as próprias linhas do treino. Quem receber o arquivo pode ler esses dados."
    if f["familia"] == "serie":
        return "O arquivo leva a série inteira, porque a previsão parte dela. Quem receber pode ler esses valores."
    if f["familia"] == "texto" and not f["modelo"].get("midia"):
        return "O arquivo leva o vocabulário do treino, e um SLM pode repetir trechos do que estudou. Não treine com dados que não podem sair daqui."
    if f["familia"] == "texto":
        return "Um SLM pode recriar itens muito parecidos com os que estudou."
    return ""


def _medido(f: dict[str, Any]) -> list[str]:
    d, l = f["medidas"], f["leitura"]
    out = [f"{l['placar'].capitalize()}. {l.get('basico', '')}".strip()]
    if f["familia"] == "tabela":
        out.append(f"Dos {d['linhas']} casos, {d['estudo']} foram para o estudo e {d['ajuste']} para o ajuste. O placar vem de casos que ele não estudou.")
    elif f["familia"] == "texto":
        out.append("O placar vem de um trecho que ele não estudou.")
    return [*out, *d.get("avisos", []), *l.get("notas", [])]


def montar(f: dict[str, Any], conferido: str = "") -> str:
    fonte = (f.get("fonte") or {}).get("params", {}).get("fonte")
    dados = [SEM_ORIGEM]
    if isinstance(fonte, dict) and fonte.get("licenca"):
        dados = [f"{fonte['nome']}. Licença: {fonte['licenca']}. {fonte['texto']}", f"Como citar: {fonte['citar']}", f"Origem: {fonte['pagina']}", str(fonte.get("mudou", ""))]
    partes = {
        "Para que serve": [para_que(f)],
        "Como foi medido": _medido(f),
        "Dados de treino": dados,
        "Limites": limites(f),
        "O que vai junto": [leva_dados(f) or "Só os números que o modelo aprendeu e os nomes das colunas. As linhas do treino não vão."],
        "Versão": [f"Versão {f['n']}, de {str(f['criado'])[:10]}. Impressão dos dados: {f['impressao']}. Feito na Arqueia." if "n" in f else "Feito na Arqueia."],
    }
    if conferido:
        partes["Conferência do arquivo"] = [conferido]
    return f"# {f['nome']}\n\n" + "\n\n".join(f"## {t}\n\n" + "\n".join(f"- {x}" for x in l if x) for t, l in partes.items()) + "\n"
