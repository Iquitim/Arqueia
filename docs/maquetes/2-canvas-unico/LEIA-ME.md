# Maquete navegável da Arqueia

Descartável. Serve para avaliar a experiência, e nenhum código daqui vai para o produto. A primeira maquete está em `../1-abas/`.

**Abrir:** dois cliques em `index.html`. Não precisa instalar nada nem de internet. Mantenha a pasta dentro do projeto, porque o logo vem da pasta acima.

## A ideia

Um canvas só. Os dados entram, os modelos preveem e os blocos de decisão dizem o que fazer. Cada modelo é uma cápsula: fechada, é um bloco do fluxo; aberta, mostra as peças, que você troca, liga e treina.

O exemplo principal é uma central de entregas: prever atrasos, montar o plano do dia, escrever os avisos aos clientes e dimensionar a equipe de amanhã.

## O que é real e o que não é

| Real, calculado na hora | Fictício ou simulado |
|---|---|
| **Executar**: cada bloco usa a saída do anterior | Dados: avisos, histórias, pedidos e demanda foram gerados por molde |
| Treino do modelo de texto, em miniatura (cerca de 21 mil parâmetros) | Agenda (MCP) e transportadora (A2A): nada é enviado |
| Sete métodos para tabela e sete para série | O agente decide por regras simples, e não por um modelo |
| Plano do dia: melhor combinação de pedidos no tempo disponível | O plano não calcula rotas nem trânsito |
| Atenção, chances e palpites de "Ver por dentro" | "Copo de provas": inspirado na LEBRE, não é o cálculo dela |

O modelo de texto dos exemplos já vem treinado com este mesmo motor. O acerto alto vem de textos muito repetitivos, e não indica a qualidade com textos comuns.

## Como ler os resultados

- **Comparação com o básico:** todo modelo é comparado com uma saída simples, como repetir ontem. Quem não a supera aparece como "Fraco".
- **Diferença pequena:** aparece como "praticamente igual", porque pode ser acaso. Versões feitas com dados diferentes não são comparadas.
- **Versão em uso:** treinar cria uma versão, mas o fluxo e o agente só mudam quando você clica em **Usar no fluxo**.
- **Prova final:** uma parte dos dados fica guardada para o fim, sem participar das escolhas.

## Roteiro sugerido (10 minutos)

1. Clique em **Executar** e veja os avisos, o plano e a equipe.
2. Clique em **Plano do dia**, mude as horas disponíveis e troque o objetivo.
3. Na aba **Conversa**, peça o plano de hoje e pergunte se o pedido 1002 vai atrasar.
4. Selecione **Risco de atraso** e clique em **Testar os 7 métodos**. Troque a árvore por outro e salve a versão.
5. Abra o **Redator de avisos**, apague as duas **Atenções** e treine. Clique em **Usar no fluxo**, execute e veja os avisos saírem errados. Depois volte à versão 1.
6. No redator, clique em **Ver por dentro**, siga a **Visita guiada** e troque o produto.
7. Em **Exemplos e novo**, abra os outros quatro exemplos e o canvas vazio.
8. Repita um trecho no outro tema.

## Ainda não representado

- Agente que se abre como cápsula e mapa pequeno do canvas.
- Dados próprios em tabela e série. Hoje só dá para colar textos.
- Visão por dentro de árvores e séries no nível da que existe para o Transformer.
- Imagem, áudio e vídeo.
- Salvar e abrir projetos, GNN, IA simbólica, ajuste de modelos abertos e exportação.
