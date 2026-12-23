# Pesquisa 008: o que o Decisor sabe e o que não sabe

Experimentos de 2026-12-22, com os exemplos de decisão dos três projetos prontos, 300 passos e três sementes por caso. Os programas são descartáveis e não entram no produto.

## Pedidos fora do assunto

**Pergunta.** Em quantos pedidos sem relação com o projeto um bloco responde? O que reduz isso?

**Prova.** Duas listas de 60 pedidos escritos à mão, como “qual é a capital da França”, que nenhum modelo estudou. “Bloco respondeu” conta só chance de 60% ou mais, como no programa.

**Defesas testadas**
1. Uma opção a mais, **Fora do assunto**, com 86 exemplos de conversa geral no treino.
2. Uma **trava de palavras**: tirando palavras comuns, ao menos metade do pedido precisa existir nos exemplos do projeto.

| Projeto | Hoje | Só a trava | As duas | Segunda lista, as duas |
|---|---|---|---|---|
| Central | 24 a 35 de 60 | 9 ou 10 | 5 ou 6 | 4 a 6 |
| Clientes | 29 a 31 de 60 | 6 a 8 | 3 ou 4 | 2 ou 3 |
| Oficina | 27 a 33 de 60 | 3 a 5 | 2 a 4 | 1 |

**O custo.** Pedidos do assunto respondidos com o bloco certo:

| Medida | Hoje | As duas defesas |
|---|---|---|
| Central, moldes nunca estudados | 81% | 65% |
| Clientes, moldes nunca estudados | 91% | 76% |
| Oficina, moldes nunca estudados | 77% | 71% |
| Central, 28 pedidos escritos à mão | 22 a 25 | 24 a 26 |

A trava sozinha não perdeu nenhum dos 28 pedidos escritos à mão. Ela recusa moldes porque as palavras deles são raras no estudo, e não porque o pedido seja estranho. Um pedido recusado do assunto não recebe resposta errada: a tela pergunta qual bloco usar.

**Conclusão.** A meta CA-88, no máximo 6 em 60, é alcançável. A CA-89, perder no máximo 2 pontos, **não** passa medida por moldes. Medida por pedidos escritos à mão, passou na Central, e falta escrever as listas de Clientes e Oficina.

**Limites.** O corte de metade foi escolhido olhando as mesmas listas. A versão final precisa de uma terceira, escrita depois. Pedidos próximos do assunto e sem resposta, como “qual o telefone da Ana”, ainda recebem um bloco em 0 a 3 de 8 casos.

## Por que os acertos caíram depois das avaliações

**Método.** Doze sementes, com e sem seis avaliações, na mesma prova de 108 pedidos.

| | Média | Menor | Maior |
|---|---|---|---|
| Sem avaliações | 90,3 | 82 | 98 |
| Com avaliações | 89,8 | 80 | 96 |

**Resposta.** As avaliações não pioram o agente em média. A queda de 85 para 79 cabe na oscilação de um treino para outro. O defeito é essa oscilação: a pessoa ensina algo e o agente pode mudar para pior por sorteio.

**O que reduz a oscilação.** Um comitê: vários Decisores pequenos, cada um com a sua semente, e a média das chances.

| Decisores | Média em 108 | Pior | Melhor |
|---|---|---|---|
| 1 | 90,2 | 82 | 98 |
| 3 | 95,8 | 89 | 103 |
| 5 | 96,2 | 92 | 101 |
| 7 | 97,0 | 89 | 100 |

**Decisão.** Comitê de três: pega quase todo o ganho. O treino leva até três vezes o tempo, e hoje ele é de segundos. Falta medir o comitê junto com as duas defesas.

Escolher a melhor semente pela parte de ajuste não resolve: o melhor no ajuste muitas vezes não é o melhor na prova final.

## Placa AMD e computador fraco

Este computador tem uma NVIDIA RTX 5070 e uma AMD Radeon 780M, integrada ao processador Ryzen 7 8700G. Uma medida por caso:

| Onde | Modelo | Lê (tokens/s) | Escreve (tokens/s) |
|---|---|---|---|
| NVIDIA RTX 5070 | Granite 4.2 3B | 1.448 | 74,9 |
| **AMD Radeon 780M** | Granite 4.2 3B | 547 | 23,4 |
| Processador, 8 núcleos | Granite 4.2 3B | 191 | 26,4 |
| Processador, 4 núcleos | Granite 4.2 3B | 130 | 26,3 |
| NVIDIA RTX 5070 | Granite 4.0 350M | 1.701 | 31,1 |
| AMD Radeon 780M | Granite 4.0 350M | 1.914 | 9,3 |
| Processador, 8 núcleos | Granite 4.0 350M | 1.806 | 179,0 |

- A AMD integrada funciona com o motor da 0.2.2. Placas AMD separadas continuam sem teste.
- O modelo de 350 milhões escreveu bem mais rápido no processador do que nas placas. Se a medida se repetir, a Arqueia deve escolher onde rodar também pelo tamanho do modelo.
- Com limite de 1 GB, o modelo de 3 bilhões não abre e o de 350 milhões abre. É uma **imitação**: o limite do Windows não conta o arquivo do modelo lido direto do disco. Mostra se o erro é tratado, e não como é usar um computador de 8 GB.
- **Placa Intel:** não há como testar aqui.

## Medidas da construção (2026-12-22)

Listas escritas à mão em `tests/referencia/pedidos/`. As primeiras foram escritas antes do treino e serviram para melhorar os moldes. As `-cega` foram escritas depois dos moldes e só mediram, até a rodada em que o vocabulário de Escolher e de Regras cresceu. Em clientes, `-cega2` veio depois disso.

**Fora do assunto respondidos por um bloco, nos Decisores que acompanham o programa (CA-88: até 6 de 60)**

| Exemplo | 0.2.2 | 0.2.3, primeira lista | 0.2.3, lista cega |
|---|---|---|---|
| Central | 29 | 2 | 2 |
| Clientes | 27 | 3 | 1 |
| Oficina | 27 | 2 | 0 |

**Pedidos do assunto respondidos certo (primeira lista)**

| Exemplo | 0.2.2 | 0.2.3 | Errados com certeza, antes e agora |
|---|---|---|---|
| Central | 43 de 58 | 53 de 58 | 6 e 0 |
| Clientes | 36 de 45 | 42 de 45 | 6 e 0 |
| Oficina | 35 de 47 | 44 de 47 | 5 e 2 |

**Quanto custa a parte A (CA-89: até 2 pontos).** O mesmo comitê, com os mesmos moldes, com e sem a parte A, em 3 sorteios e com todas as listas:

| Exemplo | Sem | Com | Diferença |
|---|---|---|---|
| Central | 80,0 de 91 | 78,7 | 1,5 ponto a menos |
| Clientes | 85,7 de 96 | 83,0 | **2,8 pontos a menos: a meta não foi cumprida** |
| Oficina | 62,3 de 69 | 63,0 | 1 ponto a mais |

Em clientes, os erros com certeza caem de 4,7 para 1 em 96. O que se perde vira “não sei” ou “em dúvida”, com as opções à vista.

**Levar avaliações ao treino (CA-91).** Em 10 sementes, a versão nova ficou entre 155 e 168 de 211, contra 160 da atual. As duas que pioraram não entraram em uso.
