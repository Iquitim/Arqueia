# Pesquisa 006: um SLM pequeno segue um prompt de sistema?

Status: **concluída** · 2026-12-22 · Responde à dúvida da parte D da [spec](spec.md)

## Pergunta

Um SLM treinado do zero, com cerca de 70 mil parâmetros, escreve de outro jeito quando a instrução muda? O aceite pedido (CA-76) era de ao menos 8 em 10 textos.

## Como foi medido

- **Modelo:** o do tamanho Médio: 64 dimensões, 2 camadas, posição rotativa, 1.500 passos, lote 16, com contexto de 72 tokens.
- **Dados:** inventados, em dois assuntos. Avisos de entrega em quatro estilos (formal, informal, curto e animado) e histórias em quatro (feliz, triste, curta e misteriosa). Cada exemplo começa com `Instrução: formal.`
- **Prova:** 40 pedidos que não estão no estudo, cada um com as quatro instruções: 160 textos por treino. O estilo foi conferido por marcas exclusivas de cada um.
- **Controle:** os mesmos textos, sem a instrução no treino, com a instrução colocada só na hora de usar. É o que aconteceria com um campo de prompt na 0.2.1.
- Dois treinos, com sementes diferentes, de cada configuração.

## Resultado

| Configuração | Estilo certo, avisos | Estilo certo, histórias |
|---|---|---|
| Sem instrução no treino (controle) | 25% e 25%, o mesmo que acaso | 25% e 25% |
| Com instrução, 4.000 exemplos | 100% e 100% | 100% e 100% |
| Com instrução, 1.000 exemplos | 100% e 100% | 100% e 100% |
| Com instrução, 400 exemplos | 98% e 97% | 100% e 100% |

Com temperatura 0,7, o resultado ficou entre 96% e 100%.

**Os dados copiados do pedido** (nome, região e horário) sofrem antes do estilo: nos avisos, com 400 exemplos, só 23% e 63% dos textos os copiaram certo. Com 1.000, foram 99% e 82%. Com 4.000, 98% e 100%.

**Outra frase com a mesma palavra**, como “Você é um assistente formal”, que nunca apareceu no estudo:

| Treino | Pior caso | Melhor caso |
|---|---|---|
| Uma só forma de escrever a instrução, 4.000 exemplos | 92% | 100% |
| Cinco formas de escrever, 4.000 exemplos | 100% | 100% |

## Onde quebra

| Caso | O que aconteceu |
|---|---|
| Sinônimo que ele não estudou (“cortês”, “resumido”, “breve”) | De 0% a 38%. Só “melancólica” passou disso (38% e 100%), e pode ser acaso |
| Negação (“Não seja formal”) | **0%: ele fez justamente o que se pediu para não fazer**, nos quatro treinos |
| Duas instruções juntas (“formal e curto”) | Seguiu só a segunda, em 95% a 100% dos textos |
| Nenhuma instrução | Escolheu um estilo por conta própria, diferente conforme o pedido |

## Conclusão

**A parte D passa e entra na 0.2.2**, desde que a instrução esteja nos dados de treino. O modelo reconhece a **palavra** da instrução, e não entende o que ela quer dizer. Isso muda o desenho da tela:

1. As instruções estudadas aparecem como opções para clicar. O texto livre continua possível.
2. A tela avisa de palavra que ele não estudou e de negação, dizendo que ele tende a fazer o contrário.
3. Uma instrução por vez, a não ser que os dados tragam a combinação.
4. O guia recomenda ao menos 1.000 exemplos e mais de uma forma de escrever a instrução.
5. Parte dos exemplos deve vir **sem** instrução, para haver um comportamento padrão conhecido.

## Limites desta medida

Os dados são inventados, regulares e com estilos bem diferentes entre si. Textos reais, com estilos parecidos, devem ser mais difíceis. O item 5 é uma recomendação que ainda não foi medida. O programa do experimento é descartável e não entra no produto.

# Quanto vale um “Gostei” (2026-12-22)

**Pergunta.** Uma correção vale seis exemplos no treino do decisor. Quanto deve valer um “Gostei”, que só confirma o que ele já acertou?

**Método.** Os exemplos de decisão de dois projetos prontos (Central de entregas e Clientes). Em cada sorteio, parte dos moldes saiu do estudo e fez o papel de pedidos reais. Os que o modelo já acertava receberam “Gostei” e voltaram ao treino com pesos 1, 3 e 6. Dois cenários: avaliações espalhadas entre as opções, ou quase todas em uma só. Oito sorteios por caso, 200 passos.

Diferença em relação a treinar sem as avaliações, em pontos de acerto nos **outros** pedidos novos (média ± erro-padrão):

| Peso | Central, espalhados | Central, uma opção | Clientes, espalhados | Clientes, uma opção |
|---|---|---|---|---|
| 1 | −1,4 ± 2,1 | −2,3 ± 2,2 | +4,5 ± 2,0 | +5,5 ± 2,3 |
| 3 | −0,8 ± 1,9 | −0,2 ± 1,9 | +5,6 ± 1,8 | +7,1 ± 2,2 |
| 6 | −0,5 ± 2,0 | −1,2 ± 1,3 | +4,2 ± 2,8 | +0,4 ± 2,5 |

Nos pedidos parecidos com os avaliados, o peso 3 ficou entre 97,6% e 100%, contra 91,4% a 97,0% sem as avaliações.

**Decisão.** “Gostei” vale **três** exemplos, e a correção continua valendo seis. Nenhum peso piorou o resultado além do acaso, e o peso 3 foi o mais regular.

**Limites.** As frases vêm de moldes, e não de pessoas. A diferença entre os pesos é pequena perto da oscilação entre sorteios: o teste mostra que 3 é seguro, e não que é o melhor.
