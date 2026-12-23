"""Pedidos que os blocos não respondem. O SLM que decide os estuda para saber dizer “não sei”.

Há dois tipos: os de outro assunto, e os que falam do negócio mas pedem algo que não está em bloco nenhum.
"""

from __future__ import annotations

from arqueia.familias.texto.assunto import raizes

_ASSUNTOS = "futebol|culinária|política|cinema|música|história|geografia|astronomia|medicina|religião|moda|viagens|jogos|animais|plantas|livros|economia|física|química|esportes|televisão|carros antigos|dinossauros|vulcões|xadrez|fotografia|dança|teatro|idiomas|filosofia"
VALORES: dict[str, list[str]] = {
    "lugar": ["portugal", "japão", "bahia", "argentina", "roma", "marte", "minas gerais", "egito", "londres", "canadá", "angola", "recife"],
    "objeto": ["a televisão", "o avião", "a geladeira", "o telefone", "um violão", "a bicicleta", "o microscópio", "um computador"],
    "obra": ["dom casmurro", "os lusíadas", "esta frase", "bom apetite", "garota de ipanema", "hamlet"],
    "famoso": ["santos dumont", "pelé", "napoleão", "machado de assis", "einstein", "cleópatra", "tiradentes"],
    "comida": ["bolo de cenoura", "pão caseiro", "feijoada", "lasanha", "pudim", "café gelado"],
    "tema": _ASSUNTOS.split("|"),
    "moeda": ["dólar", "euro", "bitcoin"],
    "app": ["youtube", "navegador", "calendário", "email", "mapa", "calculadora"],
    "parente": ["minha mãe", "meu pai", "meu amigo", "meu chefe", "minha tia"],
}
OUTRO_ASSUNTO = "qual a capital de {lugar}|onde fica {lugar}|quantos habitantes tem {lugar}|quem descobriu {lugar}|quem inventou {objeto}|quem escreveu {obra}|quando nasceu {famoso}|quem foi {famoso}|como fazer {comida}|receita de {comida}|me ensina {tema}|fala sobre {tema}|o que é {tema}|explique {tema}|qual o melhor filme de {tema}|qual a cotação do {moeda}|quanto custa {objeto}|quantos anos tem {famoso}|traduza {obra} para o inglês|conte uma piada|cante uma música|qual o sentido da vida|quanto é {n} vezes {n}|qual a raiz de {n}|que horas são em {lugar}|quem ganhou o jogo ontem|qual o resultado do jogo|me recomende um livro de {tema}|escreva um código em python|como emagrecer|qual remédio para dor|quem é o presidente de {lugar}|qual o maior rio do mundo|qual a distância até {lugar}|por que o céu é azul|como funciona {objeto}|qual a história de {lugar}|notícias sobre {tema}|me indica um restaurante em {lugar}|como aprender {tema}|qual a cor de {objeto}|quem canta {obra}|qual o placar|me ajuda com a lição de {tema}|quais os sintomas de gripe|como consertar {objeto}|abra o {app}|toque {obra}|ligue para {parente}|mande um email para {parente}|desligue {objeto}|escreva um poema sobre {tema}|você gosta de {comida}|qual o seu {tema} preferido|quanto é {n} mais {n}|quantos {tema} existem no mundo|em que ano {famoso} morreu|como se diz {obra} em inglês|vale a pena comprar {moeda}|como está o tempo em {lugar}"
SEM_BLOCO = "qual o {dado} de {v}|me passa o {dado} de {v}|{v} tem {dado}|qual o seu {dado}|quem é o dono da empresa|quanto a empresa faturou|quanto lucramos este ano|tem vaga de emprego|quem é o gerente|quantos funcionários temos|qual o {dado} da empresa|qual o {dado} do chefe|quando vence o aluguel|qual a senha do sistema"
_DADOS = ("telefone", "email", "endereço", "salário", "aniversário", "cpf", "sobrenome", "contrato", "apelido", "cargo")


def moldes() -> str:
    return f"{OUTRO_ASSUNTO}|{SEM_BLOCO}"


def valores(colunas: list[str], nomes: list[str]) -> dict[str, list[str]]:
    """Um dado que o projeto tem, como uma coluna telefone, não pode ser ensinado como fora do assunto."""
    tem = raizes(colunas)
    return {**VALORES, "dado": [d for d in _DADOS if not raizes([d]) & tem], "v": nomes[:40]}


__all__ = ["moldes", "valores"]
