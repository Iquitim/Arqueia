# Spec 003: Arqueia 0.1

Status: **autorizada** em 2026-12-21 ("pode seguir sem interrupções até chegarmos à versão 0.1") · Versão 1.0.0

## 1. Contexto

A maquete provou a experiência: um canvas só, cápsulas que se abrem e resultados honestos. Esta spec transforma isso em produto instalável. Ela emenda as specs 001 e 002 onde a seção 7 indica.

Pedidos que a originam (2026-12-21):
- visualização própria para cada modelo: a árvore desenhada e explorável, a rede da rede neural, a função da regressão logística;
- o Transformer visto como diagrama **e** como matemática;
- três painéis que trocam de lugar, expandem e recolhem, como no Desata;
- instalador, portátil e guia.

## 2. Histórias

- **H1.** Abro o programa e, no primeiro minuto, vejo um fluxo completo funcionando.
- **H2.** Trago a minha planilha, escolho o que prever e recebo um modelo com uma leitura honesta.
- **H3.** Abro qualquer modelo e vejo **como ele é** e **que conta ele fez** para um caso meu.
- **H4.** Treino um modelo de texto meu, paro, fecho, volto e continuo.
- **H5.** Transformo previsões em decisões: o que cabe, quem faz, em que ordem, com quantas pessoas.
- **H6.** Converso com um agente que usa só o que liguei a ele e pede licença antes de agir fora.
- **H7.** Arrumo a tela do meu jeito e ela continua assim amanhã.

## 3. Requisitos

### A. Projeto e dados
| ID | Requisito |
|---|---|
| RF-301 | Criar, abrir, renomear, duplicar, excluir, exportar e importar projetos. Tudo é salvo sozinho |
| RF-302 | Trazer CSV, Excel, texto, imagens, sons WAV e GIFs. Mostrar prévia e problemas encontrados |
| RF-303 | Ao menos 8 exemplos prontos, cobrindo todas as famílias, com dados gerados pela própria Arqueia |
| RF-304 | Desfazer e refazer valem para toda mudança no canvas |

### B. Modelos
| ID | Requisito |
|---|---|
| RF-311 | **Texto:** Transformer e variações montadas por peças, treinadas do zero, com pausa, continuação e melhor ponto guardado |
| RF-312 | **Tabela:** sete métodos, para classificar e para estimar números, com categorias, vazios e escala tratados |
| RF-313 | **Série:** oito métodos, com ciclo, vários passos à frente e faixa provável |
| RF-314 | **Imagem, som e vídeo em miniatura:** o mesmo Transformer aprende sequências de pedaços e gera novos exemplos. O limite de tamanho fica à vista |
| RF-315 | Testar todos os métodos na mesma prova, com um clique |
| RF-316 | Estudo, ajuste e prova final separados. Comparações usam os mesmos casos, e diferença dentro do acaso é empate |
| RF-317 | Exportar cada versão em formato aberto, com um programa curto que a usa fora da Arqueia |

### C. Explorar: ver e entender a conta
| ID | Requisito |
|---|---|
| RF-321 | Todo modelo tem a visão **Explorar**, com desenho próprio e a conta do caso escolhido, com números reais |
| RF-322 | **Árvore:** desenho da árvore, com ramos que abrem e fecham, zoom, caminho do caso e a conta de cada divisão |
| RF-323 | **Floresta e árvores em sequência:** todas as árvores, cada uma explorável, e como o conjunto decide |
| RF-324 | **Rede neural:** neurônios e pesos desenhados. Clicar em um neurônio mostra a conta dele |
| RF-325 | **Regressão:** a função desenhada (sigmoide ou reta), com o ponto do caso e a parcela de cada coluna |
| RF-326 | **Vizinhos:** os casos mais próximos, com as distâncias. **Bayes:** as curvas de cada grupo e o placar |
| RF-327 | **Transformer:** diagrama vertical como o do artigo original, fiel ao que a pessoa montou, com blocos clicáveis. Cada bloco tem **Ver** e **Conta**, com fórmula e matrizes reais |
| RF-328 | **Série:** o gráfico, o peso que o método dá a cada dia do passado e a conta da próxima previsão |
| RF-329 | Fórmulas em notação matemática, com cada símbolo explicado em português |

### D. Decisão
| ID | Requisito |
|---|---|
| RF-331 | Blocos: prever casos, escolher o que cabe, dimensionar equipe, distribuir tarefas, montar rota, escrever textos e comparar modelos |
| RF-332 | Cada decisão diz se a solução é a melhor possível ou uma boa aproximação, e compara com um jeito simples |
| RF-333 | O resultado de um bloco é uma tabela que alimenta o seguinte |

### E. Agente
| ID | Requisito |
|---|---|
| RF-341 | O agente é uma cápsula que se abre: condutor, memória, conhecimento, ferramentas MCP e outros agentes A2A |
| RF-342 | Dois condutores: regras, que funciona sem nada instalado, e modelo aberto pelo Ollama do próprio computador |
| RF-343 | Cada passo mostra o que foi chamado, com quê e o que voltou. Há limite de passos |
| RF-344 | Ferramenta externa só roda depois de permissão. Programa MCP só inicia após aprovação do comando exato |

### F. Tela
| ID | Requisito |
|---|---|
| RF-351 | Três painéis (blocos, detalhes e resultados) em três posições (esquerda, direita e embaixo). Trocam de lugar por arraste ou menu, mudam de tamanho, recolhem em faixa e voltam ao padrão |
| RF-352 | Modo foco com F11, minimapa, busca com Ctrl+K, manual com F1 |
| RF-353 | Arranjo, tema e último projeto são lembrados |

### G. Distribuição
| ID | Requisito |
|---|---|
| RF-361 | Instalador por usuário, portátil em zip e guia em PDF, com SHA-256 e lista de licenças |

## 4. Não funcionais

Valem os RNF das specs 001 e 002. Metas medidas nesta entrega, no computador de desenvolvimento: abrir em até 5 s, API comum em até 100 ms durante treino, memória parada até 500 MB. Sem notebook de referência, nenhuma velocidade é prometida ao público.

## 5. Aceite

| ID | Cenário | Requisitos |
|---|---|---|
| CA-31 | **Dado** cada exemplo, **quando** é aberto e executado, **então** todos os blocos entregam resultado | RF-303, RF-331 |
| CA-32 | **Dado** cada método de tabela, **quando** exportado e recarregado, **então** prevê igual à biblioteca que o treinou | RF-317 |
| CA-33 | **Dado** cada peça do Transformer, **quando** o gradiente é conferido por diferença numérica, **então** bate | RF-311 |
| CA-34 | **Dado** um treino, **quando** o processo é morto, **então** o programa segue e o treino continua do último ponto | RF-311 |
| CA-35 | **Dado** cada modelo, **quando** a conta mostrada em Explorar é refeita, **então** dá a mesma previsão | RF-321 a RF-328 |
| CA-36 | **Dado** um painel movido, **quando** a página reabre, **então** ele está no mesmo lugar | RF-351 |
| CA-37 | **Dado** um pacote malicioso, **quando** é importado, **então** é recusado sem gravar fora da pasta | RF-301 |
| CA-38 | **Dado** um pedido sem a chave da sessão ou de outra origem, **quando** chega ao servidor, **então** é recusado | segurança |
| CA-39 | **Dado** o portátil extraído em pasta com acento, **quando** abre, **então** cria e treina um projeto e só grava na própria pasta | RF-361 |
| CA-40 | **Dado** o instalador silencioso, **quando** instala e desinstala, **então** os projetos ficam | RF-361 |

## 6. Fora da 0.1

Ajuste fino de modelos abertos, GNN, IA simbólica, agrupamento, blocos com código próprio, GPU, assinatura digital, atualização automática e a LEBRE completa. O **Copo de provas** é inspirado nela e diz isso na tela.

## 7. Emendas

- **001:** RF-106 (dois tipos de projeto) é substituído pelo canvas único. RF-153 e RF-154 (código de extensões) ficam para depois da 0.1.
- **002:** as seções 3 e RF-201 a RF-210 passam a valer como canvas único com cápsulas (D-29). RF-203 é detalhado pelo RF-351.
- **Pela 004:** o grupo “Decidir e entregar” (RF-331) vira três grupos, e Exportar e Importar viram Salvar e Abrir (RF-401 a RF-405).
