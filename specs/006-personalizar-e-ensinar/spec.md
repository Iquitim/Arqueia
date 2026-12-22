# Spec 006: personalizar e ensinar (0.2.2)

Status: **aprovada** em 2026-12-22 · Versão 1.0.0 · 2026-12-22 · Emenda à spec 005

## 1. Contexto

Seis pedidos do uso da 0.2.1. Em comum: a pessoa já **vê** como tudo funciona e agora quer **mexer** e **ensinar**.

| Pedido | O que já existe na 0.2.1 | O que falta |
|---|---|---|
| Avaliar respostas do agente | “Não era isso?” corrige a escolha do SLM, e a correção entra direto nos exemplos | Dizer que acertou, escrever a resposta certa, avaliar com qualquer núcleo e ter um lugar para rever |
| Mudar a receita | Passos, lote, taxa e semente mudam. O resto é fixo no motor | Otimizador, agenda da taxa e as demais técnicas |
| Personalizar o Transformer | As peças mudam dentro da cápsula, no canvas. Em Explorar, só dá para ligar e desligar | Mudar a arquitetura no próprio diagrama |
| Prompt de sistema no SLM | Só no agente, e só o LLM aberto o lê | Um SLM que aprenda a seguir instruções |
| Guiar os dados de treino | Uma linha de ajuda e o erro depois de trazer o arquivo | Mostrar antes o que serve e conferir depois |
| Menu Exibir | Botão Painéis, tema, minimapa e tamanho da interface, espalhados | Um lugar só, com fios, organização e contadores |

## 2. Requisitos

### A. Avaliar as respostas do agente
| ID | Requisito |
|---|---|
| RF-601 | Toda resposta do agente tem **Gostei** e **Não gostei**, com qualquer núcleo. Um clique basta, e outro desfaz |
| RF-602 | Em **Não gostei**, a pessoa pode dizer o que faltou: escolheu o bloco errado, entendeu mal um nome ou número, ou respondeu mal. Conforme o caso, aponta o bloco certo, o valor certo ou escreve a resposta certa. Tudo é opcional |
| RF-603 | As avaliações ficam na aba **Avaliações** do agente, em Resultados: pedido, o que ele fez, a avaliação, o certo e se já foi usado no treino. Dá para filtrar, editar, excluir e baixar em CSV |
| RF-604 | **Levar para o treino** acrescenta as avaliações escolhidas aos exemplos de decisão. Nada entra no treino sem esse passo. O “Não era isso?” de hoje passa a seguir o mesmo caminho |
| RF-605 | A tela diz o que cada avaliação consegue ensinar. No SLM, o bloco certo ensina, mas o valor e o texto não, porque ele não os escreve. No LLM aberto, nada é treinado: as respostas certas podem entrar como exemplos no prompt, se a pessoa ligar essa opção |
| RF-606 | Uma parte das avaliações fica reservada para a prova e nunca é estudada. Depois do treino, a tela mostra quantos desses pedidos reais ele acertava antes e quantos acerta agora |
| RF-607 | As avaliações vão no arquivo `.arqueia`, e a tela avisa disso ao salvar, porque são pedidos de verdade |

### B. Receita do treino editável
| ID | Requisito |
|---|---|
| RF-611 | Cada técnica da receita que tem alternativa pode ser mudada ali mesmo: otimizador (AdamW ou SGD com momento), agenda da taxa (cosseno, linear ou constante), aquecimento, weight decay, corte de gradiente, omissão de tokens, suavização dos rótulos e parada antecipada |
| RF-612 | O que não tem alternativa, como a retropropagação, aparece como fixo, com o motivo |
| RF-613 | Cada mudança diz o que se espera dela, em uma linha, e avisa quando o valor costuma estragar o treino. O aviso não impede |
| RF-614 | O que saiu do recomendado fica marcado, e **Voltar ao recomendado** desfaz técnica por técnica ou tudo |
| RF-615 | A versão guarda a receita usada. **Comparar receitas** põe as curvas e as notas de duas versões lado a lado, na mesma prova |
| RF-616 | Com a receita recomendada, o resultado é igual ao da 0.2.1, e as versões já treinadas continuam valendo |

### C. Personalizar o Transformer
| ID | Requisito |
|---|---|
| RF-621 | Explorar ganha **Personalizar**: no próprio diagrama, acrescentar, duplicar, remover e mudar a ordem das camadas, e trocar os ajustes de cada peça (cabeças, dimensões, posição, normalização, ativação, expansão) |
| RF-622 | A edição acontece em um rascunho, que mostra as diferenças para o desenho do canvas. O modelo treinado e a versão em uso não mudam |
| RF-623 | A cada mudança, a tela mostra o que muda em parâmetros e tempo de treino, e se a combinação é válida. Uma combinação que não funciona diz por quê e oferece o conserto |
| RF-624 | A tela diz que uma arquitetura nova precisa de treino: os pesos antigos não servem para ela. **Treinar esta arquitetura** cria uma versão nova e, no fim, mostra as duas lado a lado |
| RF-625 | Pontos de partida prontos, montados com as peças que existem: clássico (posição aprendida, normalização depois, ReLU), atual (RoPE, RMSNorm antes, SwiGLU) e sem atenção (só convolução causal) |
| RF-626 | **Usar no canvas** ou **Treinar esta arquitetura** leva o rascunho para a cápsula, e Ctrl+Z desfaz. Abrir Personalizar parte sempre do desenho que está no canvas |
| RF-627 | O passo **Treinar** ganha o controle **Camadas**, de 1 a 8, ao lado do tamanho. Uma camada é uma atenção com um feed-forward. A tela diz que o tempo cresce quase na mesma proporção e que mais camadas nem sempre acertam mais |

### D. Prompt de sistema no SLM
| ID | Requisito |
|---|---|
| RF-631 | O SLM de textos aceita um **prompt de sistema**, colocado antes de cada texto que ele escreve |
| RF-632 | Ele só segue o que aprendeu a seguir. Por isso, os dados de texto podem ter uma coluna **instrução**, como “formal” ou “curto”, e o treino a põe antes de cada exemplo |
| RF-633 | A tela oferece as instruções que ele estudou, para clicar. No texto livre, avisa de palavra que ele nunca viu, de duas instruções juntas e de negação, que ele tende a cumprir ao contrário |
| RF-634 | Um teste compara a saída com e sem o prompt, e a tela diz se ele mudou alguma coisa |
| RF-635 | O prompt ocupa a janela de contexto. A tela mostra quantos tokens sobram |
| RF-636 | O SLM que decide continua sem ler o prompt de sistema do agente, e a tela continua dizendo isso |

### E. Guia dos dados de treino
| ID | Requisito |
|---|---|
| RF-641 | O passo **Com quais dados?** mostra, antes de qualquer arquivo e conforme o que o SLM vai criar: o que serve, como deve ser por dentro, o mínimo, o recomendado e um exemplo bom ao lado de um ruim |
| RF-642 | Quatro entradas à vista: trazer um arquivo, escrever ou colar ali mesmo, usar um exemplo pronto e baixar um modelo para preencher |
| RF-643 | Depois de trazer os dados, uma conferência diz o que está bom, o que atrapalha e o que impede o treino: quantidade, repetições, tipos desequilibrados, linhas curtas demais e arquivos que não abriram. Cada problema tem um botão que leva até ele |
| RF-644 | **Como ele vai ler** mostra três exemplos da própria pessoa virando tokens, seja texto, pedido, imagem, som ou vídeo |
| RF-645 | Os números da tela são os limites reais do motor, vindos dele, e não um texto à parte |

### F. Menu Exibir
| ID | Requisito |
|---|---|
| RF-651 | A barra do alto ganha **Exibir**. Escolhas abrem ao lado com o valor atual, e o que liga e desliga mostra a marca. Funciona só com o teclado |
| RF-652 | **Fios:** curvos ou retos. Os retos têm cantos arredondados, desviam dos blocos e não correm um por cima do outro. Durante o arraste, o fio fica curvo |
| RF-653 | **Organizar o fluxo** arruma os blocos em colunas, da esquerda para a direita, sem sobrepor. Ctrl+Z desfaz |
| RF-654 | **Canvas:** minimapa (automático, sempre ou nunca), grade de fundo e foco (F11) |
| RF-655 | **Nos blocos:** tempo da última execução ou do treino, e número de parâmetros dos SLMs |
| RF-656 | **Contador de tokens** do agente, em cada resposta e na conversa. Com LLM, usa a contagem que o Ollama devolve. Com SLM, conta pelo vocabulário dele e avisa quando o pedido não coube. Sem núcleo, não aparece |
| RF-657 | **Aviso ao terminar o treino**, também com a janela em segundo plano |
| RF-658 | Painéis, tema e tamanho da interface entram no menu. Sol e lua continuam no alto |
| RF-659 | As escolhas ficam guardadas neste computador, não no projeto. O padrão deixa a tela limpa: contadores e tempos começam desligados |

## 3. Aceite

| ID | Cenário | Prova prevista |
|---|---|---|
| CA-71 | Avaliar, corrigir, editar na aba, levar para o treino e ver o antes e depois, sem sair da tela | teste de tela |
| CA-72 | Um pedido reservado para a prova nunca aparece no estudo | teste do motor |
| CA-73 | A receita recomendada dá os mesmos pesos da 0.2.1, número por número | teste do motor |
| CA-74 | Cada opção da receita muda o treino, pausa e continua do mesmo ponto, e aparece na versão | teste do motor |
| CA-75 | Personalizar não altera a versão em uso. Toda combinação permitida treina, e as outras explicam o motivo | teste do motor e de tela |
| CA-76 | Com o SLM do exemplo, trocar a instrução muda o estilo em ao menos 8 de 10 textos | experimento e teste do motor |
| CA-77 | Para cada tipo de dado, o modelo baixado e preenchido é aceito e treina | teste do motor |
| CA-78 | Os fios retos não atravessam blocos nos doze exemplos, e organizar não deixa blocos sobrepostos | teste de tela |
| CA-79 | A contagem do LLM é a que o Ollama devolve, e a do SLM é a do vocabulário dele | teste do motor |
| CA-80 | Projetos e versões da 0.2.1 abrem e funcionam sem mudança | teste do motor |

## 4. Experimentos

- **Seguir instruções (parte D): passou.** O estilo pedido saiu em 97% a 100% dos textos, contra 25% sem a instrução no treino. Números, método e limites na [pesquisa](pesquisa.md).
- **Peso das avaliações (parte A): a fazer** antes de construir a parte. Hoje uma correção vale seis exemplos. Falta medir quanto deve valer um “Gostei”.

### Medido: quantas camadas (2026-12-22)

Acerto na prova final, média de duas sementes, com 64 dimensões, lote 16 e a mesma quantidade de passos em cada dado (1.500 nos textos, 500 nos desenhos). O tempo é relativo a uma camada, em um núcleo do processador.

| Camadas | Avisos | Histórias | Desenhos | Tempo |
|---|---|---|---|---|
| 1 | 86,2% | 77,8% | 95,2% | 1× |
| 2 | 86,1% | 78,6% | 96,5% | cerca de 2× |
| 3 | 85,3% | 78,6% | 96,9% | 3× a 4× |
| 4 | 85,5% | 77,6% | 97,1% | 4× a 5× |
| 6 | 85,5% | 76,8% | 97,3% | 6× a 8× |

Duas sementes não bastam para separar diferenças de menos de um ponto. Os dados são os dos exemplos, inventados e regulares: textos reais e maiores podem pedir mais camadas.

## 5. Decisões do usuário (2026-12-22)

| Nº | Decisão |
|---|---|
| 1 | As avaliações só entram no treino depois de revisadas, com um botão que leva todas |
| 2 | Com LLM aberto, as respostas certas podem entrar como exemplos no prompt, em uma opção que começa desligada e mostra o custo em tokens |
| 3 | O prompt de sistema do SLM entra se o experimento passar. **Passou** |
| 4 | Os fios seguem o Desata: retos por padrão, com os curvos a um clique |
| 5 | Tudo em uma versão só, na ordem abaixo |
| 6 | O número de camadas pode ser mudado, de 1 a 8 (RF-627) |

## 6. Ordem proposta

1. Guia dos dados (E), que serve de base para A e D.
2. Prompt de sistema no SLM (D).
3. Receita (B), controle de camadas e Personalizar (C), que usam a mesma comparação entre versões.
4. Peso das avaliações, por experimento, e Avaliações (A).
5. Menu Exibir (F), que não depende das outras partes.

## 7. Fora desta versão

Fine-tuning e LoRA de modelos abertos, treino por preferência (RLHF e DPO), criar tipos novos de peça, fórmulas de erro escritas pela pessoa, busca automática da melhor receita ou arquitetura, formatos de número e data no menu Exibir e avaliações enviadas para fora do computador.
