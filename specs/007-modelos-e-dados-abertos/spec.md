# Spec 007: abas, modelos abertos e dados abertos

Status: **aprovada** em 2026-12-22, com tudo na 0.2.2 · Versão 1.0.0 · 2026-12-22

## 1. Contexto

| Pedido | Situação |
|---|---|
| 1. Tirar o tema do menu Exibir | Feito (parte A) |
| 2. Fios mostravam as duas opções marcadas | Feito (parte A) |
| 3. Abas com arquivos novos | Feito (parte A) |
| 4. Catálogo de modelos abertos, sem depender do Ollama | Parte B |
| 5. Tirar camadas em Personalizar | Feito (parte A) |
| 6. Fine-tuning simples de modelos abertos | Parte D |
| 7. Ler o computador e indicar o que roda bem | Parte C |
| 8. Catálogo de dados abertos para treino | Parte E |

Os dois catálogos seguem o desenho de **Dados públicos do Brasil**, do Desata: menu com contagens à esquerda, busca no alto, cartões no meio e a página do item à direita.

As partes B, D e E são as primeiras em que a Arqueia baixa algo da internet. A constituição já diz como: rede só por ação explícita, com destino e finalidade à vista.

## 2. Requisitos

### A. Ajustes (construídos)
| ID | Requisito |
|---|---|
| RF-701 | O menu Exibir não repete o tema. Substitui essa parte do RF-658 |
| RF-702 | Em uma escolha única, só a opção em uso aparece marcada |
| RF-703 | Uma barra de abas mostra os projetos abertos. O botão + cria um projeto em outra aba, e abrir um projeto ou exemplo também cria uma |
| RF-704 | Cada aba lembra desfazer, bloco escolhido e posição do canvas. As abas voltam ao reabrir o programa |
| RF-705 | O treino continua com a aba atrás das outras. A aba mostra o sinal, e um aviso diz quando terminou |
| RF-706 | Fechar a aba nunca apaga o projeto. Se há um arquivo `.arqueia` atrasado, pergunta antes. Fechar a janela pergunta por todas as abas |
| RF-707 | Personalizar tem − e + ao lado do número de camadas. O − tira a escolhida ou, sem escolha, a do alto. Delete faz o mesmo. O mínimo é uma |

### B. Catálogo de modelos abertos
| ID | Requisito |
|---|---|
| RF-711 | O bloco **LLM aberto** e o núcleo do agente abrem o catálogo. Escolher, baixar e usar acontece ali, sem terminal e sem Ollama |
| RF-712 | A Arqueia traz o próprio motor de execução. Ele abre quando um modelo é usado, atende só neste computador, com uma chave por sessão, e fecha com o programa |
| RF-713 | Menu: Recomendados para este computador, Baixados, Favoritos; por uso (conversar, agente com ferramentas, português, escrever código, leves); por criador; e Do seu Ollama, quando houver |
| RF-714 | O cartão mostra nome, criador, uma frase, tamanho do download, licença e o selo do computador (parte C) |
| RF-715 | A página mostra para que serve, limites, janela de contexto, se aceita ferramentas, licença com o texto, origem, versões do arquivo (quantização) explicadas e o espaço em disco |
| RF-716 | O download só começa com um clique, diz de onde vem e quanto ocupa, mostra progresso, pausa, continua de onde parou e confere o SHA-256. Um arquivo que não confere é descartado |
| RF-717 | A lista inicial é curta e testada um a um pela Arqueia. Só entram modelos com licença aberta e sem cadastro. Data da conferência à vista |
| RF-718 | Também dá para trazer um arquivo GGUF do computador, com o aviso de que ele não foi conferido |
| RF-719 | Os modelos ficam em uma pasta comum a todos os projetos, que a pessoa pode mudar. O catálogo mostra quanto ocupam e apaga com confirmação |
| RF-720 | O arquivo `.arqueia` guarda qual modelo é usado, e não o modelo. Ao abrir em outro computador, oferece baixar |

### C. O que roda neste computador
| ID | Requisito |
|---|---|
| RF-731 | Lê processador, memória total e livre, placas de vídeo com a memória de cada uma e espaço em disco. Nada sai do computador |
| RF-732 | Cada modelo recebe um selo com o motivo: **Roda bem**, **Roda devagar** ou **Não recomendado**. Exemplo: “precisa de 6,5 GB e a placa tem 12 GB” |
| RF-733 | O cálculo soma o arquivo, a memória da conversa e uma folga para o Windows e os outros programas. Os números aparecem na página |
| RF-734 | Antes do primeiro uso, o selo é uma **estimativa**, e diz isso. Depois, vale a velocidade medida aqui, em tokens por segundo |
| RF-735 | Não recomendado não é proibido: avisa e deixa tentar. Só falta de disco impede o download |
| RF-736 | Em uma placa que falha, o motor volta para o processador e avisa |

### D. Fine-tuning de modelos abertos
| ID | Requisito |
|---|---|
| RF-741 | Botão **Fazer fine-tuning** na página do modelo e no bloco. São três passos, como no SLM: o que ele deve aprender, com quais dados, treinar |
| RF-742 | Os dados são pares de pedido e resposta: arquivo, escrever ali mesmo, exemplos, catálogo de dados ou as avaliações do agente já revisadas |
| RF-743 | Técnica: LoRA, ou QLoRA quando a memória é curta. A Arqueia escolhe os ajustes para o computador e mostra a receita, que pode ser mudada |
| RF-744 | O selo da parte C vale também para o treino, que pede mais memória do que conversar. Nos primeiros passos do treino, mede o tempo de verdade e mostra quanto falta. Dá para parar |
| RF-745 | Parte dos pares fica fora do estudo. Ao fim, a tela mostra respostas de antes e depois, lado a lado, e o erro na prova |
| RF-746 | O resultado é um **adaptador** pequeno, guardado como versão. O modelo original não muda, e dá para voltar |
| RF-747 | As peças de treino são um complemento, baixado só por quem usar, com o tamanho dito antes. Pode ser removido |

### E. Catálogo de dados abertos
| ID | Requisito |
|---|---|
| RF-751 | Botão **Dados abertos** nos blocos de dados e no passo Com quais dados?. Menu por finalidade: textos, conversas e instruções, decidir e classificar, tabelas, séries, imagens e sons |
| RF-752 | O cartão mostra nome, origem, idioma, tamanho, licença e com qual bloco funciona. A lista já vem filtrada pelo bloco de onde a pessoa veio |
| RF-753 | A página mostra uma prévia real, as colunas explicadas, o que dá para treinar, a licença em linguagem simples e como citar |
| RF-754 | **Usar** cria o bloco pronto, com a coluna de resposta escolhida. Bases grandes entram como amostra, e a tela diz quantas linhas de quantas |
| RF-755 | Só entram bases com licença declarada. As que proíbem uso comercial têm selo próprio. Base sem licença clara fica fora |
| RF-756 | A citação e a licença acompanham os dados no projeto e no arquivo salvo |

## 3. Aceite

| ID | Cenário |
|---|---|
| CA-81 | Em um computador sem Ollama, escolher um modelo, baixar e conversar com o agente sem sair da Arqueia |
| CA-82 | Cortar a internet no meio do download, continuar depois e obter o arquivo certo. Um byte trocado é recusado |
| CA-83 | Com o catálogo fechado e nenhum download pedido, nenhuma conexão sai do computador |
| CA-84 | Em computadores simulados de 8, 16 e 64 GB, com e sem placa, os selos mudam e o motivo confere com a conta |
| CA-85 | Treinar um modelo pequeno com 100 pares muda as respostas da prova, e voltar à versão anterior restaura as de antes |
| CA-86 | Cada base do catálogo abre, cria o bloco e treina um modelo (**passou** nas 26, com a rede de verdade) |
| CA-87 | Abas: trocar não perde nada, o treino segue ao fundo e a lista volta ao reabrir (**passou**) |

## 4. Decisões tomadas

| Nº | Questão | Decisão |
|---|---|---|
| 1 | Motor dos modelos dentro do pacote, ou baixado no primeiro uso? | **Dentro.** Ocupa 58 MB no disco e funciona na hora |
| 2 | O complemento de fine-tuning pode ser um download à parte, de centenas de MB a alguns GB? | **Sim.** Dentro do pacote, pesaria para todos |
| 3 | Só licenças abertas de verdade no catálogo de modelos? | **Sim**, Apache 2.0 e MIT. Llama e Gemma 3 ficam fora, por termos próprios e cadastro |
| 4 | Versões | **Tudo na 0.2.2** |

## 5. Ordem de construção

1. Leitura do computador (C), que é base dos selos.
2. Motor e catálogo de modelos (B).
3. Catálogo de dados (E), com a mesma tela.
4. Experimento de fine-tuning e, como passou, a parte D.

## 6. Fora desta versão

Busca livre no Hugging Face, modelos de imagem e voz abertos, treino por preferência (RLHF e DPO), treinar em nuvem e publicar modelos.
