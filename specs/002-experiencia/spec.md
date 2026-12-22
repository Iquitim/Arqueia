# Spec 002: Experiência

Status: **aprovada** em 2026-12-19 · Versão 1.2.0

Emendas em 2026-12-19, após a avaliação da maquete:
- **1.1.0:** sem modo avançado, painel recolhido e visualizações mais didáticas.
- **1.2.0:** o agente passa a ser um projeto próprio, com três espaços. Antes, o Harness era o quarto espaço de todo projeto.
- **Em 2026-12-21:** emendada pela seção 7 da spec 003 (canvas único com cápsulas).

## 1. Contexto

A experiência é a principal proposta de valor da Arqueia. Esta spec define a estrutura da tela, a abertura, a didática e a identidade visual comuns a todo o produto. Cada família e cada espaço ganham detalhes nas próprias specs.

Decisões que a orientam: inspiração no Desata (D-19), projetos de modelo e de agente, cada um com três espaços (D-28), dois temas com a mesma qualidade e paleta em torno do roxo do logo (D-21), ensino dentro do trabalho e lições curtas opcionais (D-22).

### O que vem do Desata e o que é próprio

| Herdado | Próprio da Arqueia |
|---|---|
| Barra superior com os espaços ao centro e Executar à direita | Dois tipos de projeto, cada um com os próprios espaços |
| Abertura pelos dados, com "Comece por aqui" quando não há nada | Origens que incluem modelos abertos e exemplos de IA |
| Biblioteca à esquerda, canvas no centro, resultado à direita, resumos embaixo | Previsão de custo ao vivo, Raio X e comparação de experimentos |
| Blocos com cor e ícone por família, agrupados em etapas | Visões diferentes por família de modelo |
| Abas, busca Ctrl+K, modo foco, manual com F1, lições, recuperação | Uma experiência só, com profundidade progressiva |

Quem usa o Desata deve se sentir em casa. Quem nunca usou não pode depender disso.

## 2. Histórias de usuário

- **H1. Analista:** quero abrir o programa e saber por onde começar sem ler um manual.
- **H2. Analista:** quero entender o que um bloco faz com os **meus** dados.
- **H3. Analista:** quero saber se o resultado é bom e o que tentar em seguida.
- **H4. Pesquisador:** quero chegar a qualquer parâmetro sem passar por assistentes.
- **H5. Pesquisador:** quero ver experimentos lado a lado, com a evidência da diferença.
- **H6. Qualquer pessoa:** quero trabalhar por horas, no claro ou no escuro, sem cansar a vista.

## 3. Dois tipos de projeto

Um modelo se prepara, se monta e se treina. Um agente reúne modelos, conhecimento e ferramentas para agir. São trabalhos diferentes, e cada um tem o próprio caminho.

### Projeto de modelo

| Espaço | Pergunta que responde | Conteúdo principal |
|---|---|---|
| **Dados** | Com o que vou ensinar? | Fontes, prévia, qualidade, divisões, tokenização |
| **Arquitetura** | Como o modelo é feito? | Canvas, blocos, dimensões, custo previsto |
| **Laboratório** | Ele aprendeu? Por quê? | Treino, métricas, Raio X, comparação, playground |

### Projeto de agente

| Espaço | Pergunta que responde | Conteúdo principal |
|---|---|---|
| **Montagem** | Quem participa e o que pode fazer? | Canvas com condutor, especialistas, ferramentas, permissões e limites |
| **Conhecimento** | O que ele sabe? | Memória editável e grafo de conhecimento |
| **Execução** | Como ele agiu? | Passo a passo, permissões, limites, falhas e avaliação |

Na tela, o nome é **Agente**. "Harness" é o termo técnico do conjunto em volta do modelo e aparece na ajuda.

## 4. Requisitos funcionais

### A. Estrutura da tela

| ID | Requisito |
|---|---|
| RF-201 | A barra superior mostra marca, nome e tipo do projeto, os espaços daquele tipo, menus, tema, ajuda, salvar e a ação principal |
| RF-202 | A ação principal fica sempre no mesmo lugar e diz o que fará naquele contexto, como Treinar, Avaliar ou Executar. Durante um trabalho, dá lugar a Pausar, quando houver suporte, e Parar |
| RF-203 | Cada espaço tem biblioteca à esquerda, trabalho no centro, detalhes à direita e resumos embaixo. Painéis podem ser recolhidos, redimensionados e restaurados ao padrão. Na Arquitetura, os detalhes só aparecem quando há algo selecionado ou a corrigir |
| RF-204 | Trocar de espaço preserva seleção, posição e zoom de cada um |
| RF-205 | Itens relacionados se ligam entre espaços: de uma métrica à arquitetura que a gerou, de uma falha do agente ao modelo chamado |
| RF-206 | Projetos abertos ficam em abas. A barra inferior mostra estado, trabalhos em andamento e recursos usados |
| RF-207 | Ctrl+K encontra blocos, ações, projetos, experimentos e ajuda. F11 ativa o modo foco. F1 abre o manual |
| RF-208 | A interface funciona a partir de 1280 × 720 e com escala do Windows de até 200%, recolhendo painéis quando preciso |
| RF-209 | Do modelo para o agente: **Usar em um agente** inclui a versão aprovada como especialista, em um agente existente ou novo |
| RF-210 | Do agente para o modelo: **Investigar o modelo** abre o Raio X no caso exato que falhou, explica o contexto e oferece a volta à mesma execução |

### B. Abertura

| ID | Requisito |
|---|---|
| RF-211 | Sem projeto aberto, a pessoa escolhe entre criar **um modelo** e **um agente**, com uma frase sobre cada um. Com projeto recente, oferece continuar de onde parou |
| RF-212 | Sem nada aberto, **Comece por aqui** mostra exemplos e pontos de partida do tipo escolhido. Para modelo, as origens são textos, tabela, série temporal, grafo, pacote do Desata, modelo aberto e exemplo pronto |
| RF-213 | Cada origem diz o que será possível criar com ela e o que é necessário |
| RF-214 | Há ao menos um exemplo local por família, que abre já executado, identificado como exemplo e pronto para ser modificado |
| RF-215 | O pesquisador pode ir direto à Arquitetura com um grafo vazio e definir essa abertura como padrão |

### C. Profundidade progressiva

| ID | Requisito |
|---|---|
| RF-221 | Uma faixa mostra o próximo passo sugerido e o motivo. Pode ser dispensada e trazida de volta |
| RF-222 | Cada bloco mostra primeiro os ajustes essenciais. Os demais ficam em **Mais ajustes**, no mesmo lugar, com todos os parâmetros |
| RF-223 | **Mais ajustes** indica, ainda fechado, se os valores são os recomendados ou foram personalizados. O formato técnico das ligações e a ficha do experimento aparecem sob demanda |
| RF-224 | Qualquer valor automático pode ser aberto para mostrar como foi definido |

### D. Canvas

| ID | Requisito |
|---|---|
| RF-231 | Cada bloco mostra nome, resumo da configuração, estado e portas. A família é indicada por cor **e** ícone |
| RF-232 | As ligações mostram o que passa por elas. Na Arquitetura, a dimensão dos tensores, em linguagem simples, com a notação técnica sob demanda |
| RF-233 | Um painel de custo mostra parâmetros, memória e tempo estimado, e destaca quanto a última alteração mudou |
| RF-234 | O zoom é semântico: de longe, etapas e nomes. De perto, parâmetros e dimensões |
| RF-235 | Blocos podem ser agrupados em etapas com título e cor, recolhidos e organizados automaticamente |
| RF-236 | Bloco distante tem caminho de volta por minimapa e por Ajustar à tela |
| RF-237 | Durante o treino, o canvas pode mostrar sinais reais por bloco, como tempo, memória e gradiente, com legenda e escala |
| RF-238 | Duas versões de uma arquitetura podem ser comparadas no canvas, com blocos acrescentados, removidos e alterados |

### E. Laboratório e Execução

| ID | Requisito |
|---|---|
| RF-241 | A vista de treino mostra progresso, tempo restante com incerteza, curvas de treino e validação, amostras reais do que o modelo já produz e uma visão didática da família se formando, como o palpite ou a região de decisão |
| RF-242 | Um diagnóstico em linguagem simples aponta o sinal observado, a interpretação provável e ações sugeridas. Distingue fato de hipótese |
| RF-243 | O Raio X escolhe a visualização conforme a família e informa o que ela mostra e o que **não** prova |
| RF-244 | A comparação mostra qualidade, custo e incerteza, e conclui: melhor, pior ou sem evidência suficiente |
| RF-245 | O playground identifica a versão usada e o domínio em que ela foi avaliada |
| RF-246 | O Raio X é interativo e conta uma história: a viagem da frase em um SLM, o caminho do caso em uma árvore, o acúmulo de evidência em uma série. Pode ser assistido ou percorrido passo a passo |
| RF-247 | Animações são fluidas, podem ser pausadas e têm alternativa estática. Durante um treino real, o ritmo segue os eventos reais e nunca simula avanço |
| RF-248 | Na Execução, cada passo mostra quem agiu, o que recebeu e devolveu e o que saiu do computador |
| RF-249 | Limite atingido, permissão negada e regra de bloqueio aparecem como passos, com a explicação e o caminho para ajustar |

### F. Didática

| ID | Requisito |
|---|---|
| RF-251 | Todo bloco tem **Como funciona**, com explicação e exemplo calculado a partir dos dados do projeto, quando existirem |
| RF-252 | Termos técnicos têm definição curta no local, com caminho para aprofundar |
| RF-253 | As lições são opcionais, duram até 10 minutos, usam um projeto próprio e avançam conforme a ação da pessoa |
| RF-254 | O manual fica dentro do programa, funciona sem internet, tem busca e mostra onde está cada item na tela |
| RF-255 | Dicas podem ser dispensadas uma a uma ou todas, e não voltam sem pedido |

### G. Estados e avisos

| ID | Requisito |
|---|---|
| RF-261 | Cada vista define os estados vazio, carregando, em andamento, erro, cancelado e concluído |
| RF-262 | Ações destrutivas dizem o que será perdido. Sempre que possível, oferecem desfazer em vez de confirmação |
| RF-263 | Um trabalho longo pode avisar ao terminar, pelo sistema, se a pessoa permitir |
| RF-264 | Ao fechar com treino em andamento, o programa oferece pausar e guardar, continuar em segundo plano ou parar |

### H. Identidade visual

| ID | Requisito |
|---|---|
| RF-271 | Temas claro e escuro têm as mesmas funções e o mesmo cuidado. O padrão segue o Windows, e a troca é imediata |
| RF-272 | Todas as cores vêm de um conjunto único de nomes semânticos. Nenhuma tela define cor própria |
| RF-273 | O roxo da marca indica ação principal, seleção e foco. Não é usado para sucesso, aviso ou erro |
| RF-274 | O degradê fica reservado à marca e a momentos pontuais, e nunca atrás de texto longo |
| RF-275 | As cores das famílias se distinguem entre si, do roxo de ação e em simulações de daltonismo |
| RF-276 | O logo tem variante para fundo escuro, com o símbolo inalterado. Os arquivos originais são preservados |
| RF-277 | Movimento comunica mudança ou progresso e respeita a opção de reduzir movimento |

## 5. Paleta inicial

Cores do logo medidas por amostragem: símbolo de **#4402BD** a **#A342FA**, com **#7423E3** no meio, e letras próximas de **#24003C** (no arquivo vetorial, `#2A0040`).

| Papel | Claro | Escuro |
|---|---|---|
| Fundo | `#FAF8FD` | `#130D1C` |
| Cartões e painéis | `#FFFFFF` | `#1D1529` |
| Texto principal | `#24003C` | `#F1ECF8` |
| Texto secundário | `#5E5070` | `#B3A7C4` |
| Ação, seleção e foco | `#6D28D9` | `#B884FF` |
| Texto sobre a ação | `#FFFFFF` | `#130D1C` |

**Contraste calculado sobre o fundo:**

| Par | Claro | Escuro | Mínimo AA |
|---|---|---|---|
| Texto principal | 17,5 | 16,4 | 4,5 |
| Texto secundário | 7,0 | 8,4 | 4,5 |
| Ação | 6,7 | 7,1 | 4,5 |
| Texto sobre a ação | 7,1 | 7,1 | 4,5 |

Dois achados justificam esses ajustes:
- O roxo vivo do logo (`#A342FA`) tem contraste de 4,2 no claro e 4,3 no escuro, abaixo do mínimo para texto comum. Fica para áreas grandes e gráficos.
- As letras do logo têm contraste de **1,03** sobre o fundo escuro proposto: ficam praticamente invisíveis.

Cores de famílias, estados e gráficos serão definidas e validadas no protótipo.

## 6. Requisitos não funcionais

Somam-se aos da [spec 001](../001-fundacao-arqueia/spec.md). Metas são propostas a medir.

| ID | Requisito | Meta proposta |
|---|---|---|
| RNF-21 | Trocar de espaço | Até 200 ms em 95% dos casos |
| RNF-22 | Trocar de tema | Até 200 ms, sem recarregar |
| RNF-23 | Contraste | 4,5 para texto comum, 3 para texto grande e elementos de controle |
| RNF-24 | Teclado e leitor de tela | Fluxo principal completo sem mouse. Testado com NVDA |
| RNF-25 | Curvas de treino longas | Navegação fluida com 1 milhão de pontos, por redução que preserva picos |
| RNF-26 | Componentes visuais | Compartilhados entre espaços, com catálogo e teste visual nos dois temas |

## 7. Critérios de aceite

| ID | Cenário | Requisitos |
|---|---|---|
| CA-21 | **Dado** o primeiro uso, **quando** o programa abre, **então** a pessoa chega a um exemplo funcionando em até 3 cliques | RF-211 a RF-214 |
| CA-22 | **Dado** um ajuste extra alterado, **quando** "Mais ajustes" é fechado, **então** o bloco indica que há valores personalizados | RF-223 |
| CA-23 | **Dado** um grafo válido, **quando** um bloco muda, **então** custo e diferença são atualizados sem executar | RF-233 |
| CA-24 | **Dado** um experimento sem ganho comprovado, **quando** é comparado, **então** a conclusão é "sem evidência suficiente" | RF-244 |
| CA-25 | **Dado** um treino em andamento, **quando** a janela é fechada, **então** há três escolhas e nada se perde em silêncio | RF-264 |
| CA-26 | **Dado** cada vista, **quando** vista nos dois temas, **então** cumpre os contrastes e exibe a variante correta do logo | RF-271, RF-276, RNF-23 |
| CA-27 | **Dado** só o teclado, **quando** o fluxo principal é feito, **então** é concluído com foco sempre visível | RNF-24 |
| CA-28 | **Dada** cada lição, **quando** percorrida pelo teste automático, **então** todos os passos avançam | RF-253 |
| CA-29 | **Dada** uma falha de especialista na execução, **quando** a pessoa investiga, **então** o Raio X abre no mesmo caso e a volta preserva a execução | RF-210 |
| CA-30 | **Dado** um modelo com versão aprovada, **quando** é usado em um agente, **então** aparece na Montagem como especialista, com a versão identificada | RF-209 |

## 8. Validação com pessoas

Antes do `plan.md`, propomos um **protótipo navegável descartável**, sem motor de IA e com dados identificados como fictícios. Ele exige autorização.

- **Participantes:** 5 analistas sem experiência em IA e 2 pessoas com prática em aprendizado de máquina.
- **Tarefas:** começar por um exemplo, entender um bloco, corrigir uma ligação, ler um treino e comparar duas versões.
- **Meta:** ao menos 4 dos 5 analistas concluem sem ajuda e explicam com as próprias palavras o que aconteceu.
- **Questão central:** hipótese H-06, se o analista compreende o canvas livre.

## 9. Riscos

| Risco | Resposta |
|---|---|
| Interface carregada por reunir muitas famílias | Mostrar só o que o projeto usa, e testar com analistas |
| Excesso de roxo cansa e perde significado | Neutros na maior parte da tela, roxo só com função |
| Pesquisador sente falta de detalhe | Todo parâmetro no próprio bloco, e teste com pessoas experientes |
| Animação encanta, mas ensina errado | Rotular simplificações e dizer o que a visão não prova |
| Dois tipos de projeto confundem quem começa | Escolha logo na abertura, tipo sempre visível ao lado do nome e pontes nos dois sentidos |
| Semelhança com o Desata confunde qual está aberto | Cor, marca e nomes de espaços próprios |
| Diagnóstico soa mais certo do que é | Separar sinal observado de hipótese |

## 10. Fora desta spec

- Conteúdo de cada bloco e visualização específica por família.
- Detalhes do canvas do harness (spec 009).
- Telas para celular.
- Escolha de framework visual.

## 11. Questões abertas

- Q1. Ajustes resultantes da maquete, autorizada em 2026-12-19 e guardada em `docs/maquetes/1-abas/`.
