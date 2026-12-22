# Spec 005: ver e editar (0.2.1)

Status: **autorizada** pelo pedido de 2026-12-21 · Versão 1.1.0 · Emenda às specs 003 e 004

## 1. Contexto

Seis pedidos do uso da 0.2.0: mostrar o espaço vetorial do Transformer; listar métodos comuns também para séries, com a LEBRE entre eles; explicar o que é a LEBRE; remover um bloco por um botão nele, como no Desata; trocar o tema com mais cuidado, com sol e lua; e abrir os dados de um bloco em uma janela que mostra tudo e deixa editar.

## 2. Requisitos

### A. Espaço vetorial
| ID | Requisito |
|---|---|
| RF-501 | O Transformer ganha a aba **Espaço**: os tokens do vocabulário como pontos, em 3D ou no plano, com giro, aproximação, busca e escolha |
| RF-502 | Escolher um token liga-o aos mais próximos, com a similaridade de cosseno e a distância calculada com **todos** os números, e não com os três da tela |
| RF-503 | **A frase**: os tokens da frase mudam de lugar de peça em peça, com um controle de altura |
| RF-504 | A tela diz quanto da variação original cabe no desenho. Uma sombra não é apresentada como o espaço inteiro |

### B. Métodos e LEBRE
| ID | Requisito |
|---|---|
| RF-511 | Detalhes de um modelo de tabela ou de série lista os métodos comuns pelo nome conhecido, em grupos, com uma linha sobre cada um. Um clique troca |
| RF-512 | Séries ganham Holt-Winters, ARIMA, árvores em sequência e a **LEBRE real**, pelo pacote publicado `lebre`, sem reescrever o cálculo |
| RF-513 | A LEBRE pode olhar as outras colunas de números da série, sempre com o valor do período **anterior**. Nada do futuro entra na previsão |
| RF-514 | Além do próximo período, a LEBRE repete a própria previsão. É uma extensão da Arqueia, e a tela diz isso |
| RF-515 | Nota sobre a LEBRE: o que é, de onde vem, licença, quando ajuda e os seus limites. Em Detalhes, em Explorar e no Manual |

### C. Canvas e tema
| ID | Requisito |
|---|---|
| RF-521 | Lixeira no canto do bloco ao passar o ponteiro ou com ele escolhido. Remove na hora, e o aviso oferece Desfazer |
| RF-522 | O botão do tema mostra o que virá: lua no claro, sol no escuro. A troca é suave, sem clarão ao abrir, e respeita quem pede menos movimento |

### D. Janela de dados
| ID | Requisito |
|---|---|
| RF-531 | Todo bloco de dados tem **Abrir dados**, que abre uma janela sobre o canvas. Ela muda de lugar e de tamanho, e pode ficar aberta ao lado de outras |
| RF-532 | Mostra **todos** os dados: tabelas e séries com rolagem, ordem e busca; textos inteiros, por partes quando grandes; todas as imagens, sons e vídeos |
| RF-533 | Edita: células, linhas e colunas; textos; tipo, exclusão e, nas imagens, a cor de cada quadradinho |
| RF-534 | Nada muda até **Salvar**. Salvar cria um dado novo, e Ctrl+Z no canvas volta ao anterior. Fechar com mudança pergunta |
| RF-535 | Valor que não serve é recusado com o motivo, na própria célula. O arquivo original da pessoa nunca é tocado |

### E. Ajustes depois do primeiro uso (2026-12-21)
| ID | Requisito |
|---|---|
| RF-541 | Dois cliques abrem a célula mesmo que a mão trema ou a grade seja redesenhada no meio |
| RF-542 | A interface usa os termos da área (token, vocabulário, embedding, espaço vetorial, feed-forward, normalização, logits, lote, taxa de aprendizado, semente), cada um com explicação simples. O Manual traz a página Termos técnicos |
| RF-543 | O espaço vetorial mostra os tokens **antes e depois do treino**, com os embeddings iniciais verdadeiros, refeitos pela semente, e os vizinhos de cada momento |
| RF-544 | Resultados segue a escolha: sem bloco, o projeto inteiro; com bloco, só as abas que servem a ele. Dados, modelo, SLM, agente e decisão têm cada um as suas |
| RF-545 | Um SLM gera no próprio painel. A tela diz que ele continua textos, e que a conversa é do agente |
| RF-546 | O agente usa os nomes Servidor MCP, Agente A2A, Grafo de conhecimento, Orquestrador, LLM local e Prompt de sistema, com a diferença entre MCP e A2A explicada |
| RF-547 | Temperatura, top-k e top-p na geração, em Ver, na Conta e no programa exportado. Desligados por padrão, os cortes não mudam o que já funcionava |

### F. Núcleo do agente e SLM em três passos (2026-12-22)
| ID | Requisito |
|---|---|
| RF-551 | O agente tem uma entrada **Núcleo**: um SLM da pessoa, ensinado a decidir, ou um LLM aberto. Só um por vez. Sem núcleo, a tela diz que são só regras, sem IA |
| RF-552 | Um SLM decide como no function calling: cada opção é um token, e só o erro na escolha conta no treino. A prova usa formas de pedir que não entraram no estudo |
| RF-553 | A Arqueia cria os exemplos de decisão a partir do que está ligado ao agente, completa o que falta sem apagar o que a pessoa escreveu, e aceita uma planilha |
| RF-554 | A conversa mostra a chance de cada opção e as palavras desconhecidas. Abaixo da confiança mínima, o agente pergunta |
| RF-555 | A pessoa corrige uma escolha. O agente cumpre a certa, a correção vira exemplo, e treinar de novo fica a um clique |
| RF-556 | O **prompt de sistema** fica à vista no agente. A tela diz quem o lê: o LLM, sim; o SLM que decide, não |
| RF-557 | O SLM se monta em três passos: o que criar (textos, imagens, sons, vídeos ou decisões), com quais dados, e treinar, com três tamanhos e o tempo previsto. As peças de dentro continuam disponíveis |
| RF-558 | A **receita do treino** lista cada técnica usada de verdade, com o ajuste ligado, e diz o que não é usado |
| RF-559 | **Fine-tuning** continua de um SLM treinado, com o desenho, os pesos e o vocabulário dele, e só no mesmo tipo de dado |
| RF-560 | Projetos antigos abrem com o LLM e o prompt nos lugares novos, e as versões já treinadas continuam valendo |

## 3. Aceite

| ID | Cenário | Prova |
|---|---|---|
| CA-51 | Os vizinhos do espaço são os da conta com todos os números, e a projeção preserva o máximo de variação | `test_texto.py` |
| CA-52 | Nenhum método novo vê o futuro, a conta fecha, e a LEBRE dá o mesmo que o pacote publicado | `test_serie.py`, `test_lebre.py` |
| CA-53 | Exportada, a previsão com a LEBRE dá o mesmo resultado fora da Arqueia | `test_lebre.py` |
| CA-54 | Editar, salvar, recalcular e desfazer devolve cada dado como era | `test_dados.py`, `tests/tela/dados.mjs` |
| CA-55 | Uma tabela de um milhão de linhas abre e rola até o fim | `tests/tela/dados.mjs` |
| CA-56 | Doze tamanhos de tela, dois temas, com a janela de dados e o espaço | `tests/tela/tamanhos.mjs` |
| CA-57 | Dois cliques com o mouse andando entre apertar e soltar abrem a célula | `tests/tela/dados.mjs` |
| CA-58 | Os cortes deixam exatamente os tokens certos, e o programa exportado escreve o mesmo | `test_amostragem.py` |
| CA-59 | O antes do treino é a tabela de que o treino partiu, inclusive nos exemplos | `test_amostragem.py` |
| CA-60 | Cada tipo de bloco mostra só as suas abas, e o que a pessoa digitou não some | `tests/tela/foco.mjs` |
| CA-61 | O SLM do exemplo acerta ao menos 21 de 25 pedidos escritos à parte, fora dos moldes | `test_decidir.py` |
| CA-62 | Uma correção é aprendida no treino seguinte, e o decisor exportado decide igual fora da Arqueia | `test_decidir.py` |
| CA-63 | O fine-tuning começa com o erro do modelo de partida, e recusa outro desenho ou tipo de dado | `test_decidir.py` |
| CA-64 | Um projeto antigo é atualizado sem perder o prompt, o LLM nem as versões | `test_decidir.py` |
| CA-65 | Do canvas vazio a um SLM treinado, em três passos, e fine-tuning a partir dele | `tests/tela/slm.mjs` |
| CA-66 | Criar, ensinar, corrigir e trocar o núcleo sem sair da tela | `tests/tela/nucleo.mjs` |
| CA-67 | Imagem, som e vídeo treinam pelos três passos, com amostras durante o treino e na versão guardada | `tests/tela/criar-midia.mjs`, `tests/test_midia.py` |

## 4. Fora desta versão

LoRA e fine-tuning de modelos abertos, um SLM que copie nomes e números do pedido (hoje são lidos por regras), decisões em vários passos com SLM, fórmulas na janela de dados, criar uma tabela do zero, valores futuros conhecidos das outras colunas e desenhar quadros de vídeo ou sons.
