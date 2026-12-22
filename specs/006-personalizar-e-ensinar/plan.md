# Plano 006: Arqueia 0.2.2

Status: **aprovado** em 2026-12-22 · Responde à [spec 006](spec.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Receita (B) | Uma ficha `Receita` no motor, com os valores de hoje como padrão. Os ajustes ficam no bloco SLM | Um lugar só diz o que é padrão, o que pode mudar e os limites. A tela lê do motor |
| Versões antigas (B) | Ajuste igual ao padrão não entra na assinatura do modelo | Sem isso, toda versão da 0.2.1 apareceria como “Mudou” |
| Otimizadores (B) | AdamW e SGD com momento, em NumPy | Os dois usam os estados que o ponto de retomada já guarda |
| Camadas (C) | O controle refaz as peças da cápsula, como os tamanhos já fazem | Não cria uma segunda forma de descrever o modelo |
| Rascunho (C) | A tela manda o desenho provisório, e o motor devolve problemas, parâmetros e tempo, sem gravar | A conferência é a mesma do canvas |
| Instruções (D) | O motor junta instrução, entrada e resposta em uma linha de texto. O prompt fica fora da assinatura | O treino de texto não muda. Trocar o prompt não pede treino |
| Contexto (D) | A conferência compara a maior linha com a janela de contexto e oferece o ajuste | Se a linha não cabe, a instrução fica de fora do que o modelo vê |
| Guia (E) | Cada tipo de dado declara no motor o que aceita, os limites e um exemplo | O texto da tela não se separa do que o código cobra |
| Avaliações (A) | Arquivo próprio no projeto, `avaliacoes.json`, editado na janela de dados que já existe | Separa o que a pessoa disse do que o modelo estuda |
| Reserva para a prova (A) | Um em cada cinco pedidos, escolhido pelo próprio texto do pedido | O mesmo pedido cai sempre no mesmo lado, mesmo avaliado duas vezes |
| Fios retos (F) | O traçado e o organizador do Desata, adaptados | Já resolvem desvio de blocos e pistas separadas. São 286 linhas de contas, sem depender da tela |
| Tokens (F) | Do Ollama, os campos `prompt_eval_count` e `eval_count`. Do SLM, o vocabulário dele | São contagens reais. Conferido na documentação do Ollama |

Nenhuma biblioteca nova.

## Módulos

| Parte | Motor | Interface |
|---|---|---|
| A | novo `servico/avaliacoes.py`; `agente/conversa.py`, `familias/texto/decidir.py` | novo `avaliacoes.js`; `doca.js`, `nucleo.js` |
| B | novo `familias/texto/receita.py`; `treino.py` | novo `receita.js`, saindo de `slm.js` |
| C | rota de rascunho em `rotas_modelos.py` | novos `explorar/personalizar.js` e `explorar/comparar.js` |
| D | novo `familias/texto/instrucoes.py`; `trabalhador.py`, `exportar/` | `slm.js`, `doca-bloco.js`, `explorar/texto.js` |
| E | novos `dominio/entradas.py` e `servico/conferencia.py` | novo `guia-dados.js` |
| F | contagem em `rede.py` e `conversa.py` | novos `exibir.js`, `fios.js` e `organizar.js` |

O maior arquivo do motor hoje tem 444 linhas, e o maior da interface, 285. O limite continua em 800.

## Portões

**Segurança**
- Avaliações e textos colados são dados. Nunca viram código nem HTML.
- As respostas certas que entram no prompt do LLM vão marcadas como exemplos. Só vão para o Ollama local, e só com a opção ligada.
- O arquivo `.arqueia` ganha um nome novo na lista do que pode conter. Os limites de tamanho valem para ele.
- O rascunho de arquitetura passa pelos mesmos limites de tamanho e memória antes de qualquer conta.

**Desempenho**
- O tempo previsto considera a receita e as camadas, e aparece antes do treino.
- Os fios retos são refeitos só quando algo muda. Meta: até 16 ms com 60 blocos. Se passar disso, os fios ficam curvos durante o movimento.
- A conferência dos dados olha uma amostra quando o arquivo é grande e diz isso.

**Experiência**
- Quem não mexer em nada vê o mesmo caminho de três passos. O que é novo começa recolhido, menos o guia dos dados.
- Todo valor fora do recomendado tem marca e volta com um clique.
- Teclado, os dois temas e os doze tamanhos de tela, como nas versões anteriores.

**Modularização**
- Uma técnica nova da receita é um registro, com nome, explicação, limites e padrão.
- O traçado dos fios só faz contas e é testado sem a tela.

## Riscos

| Risco | O que fazer |
|---|---|
| A receita recomendada deixar de dar o mesmo resultado da 0.2.1 | Guardar os pesos de um treino da 0.2.1 antes de mexer e comparar número por número |
| Poucas avaliações para dizer se melhorou | Abaixo de 10 pedidos reservados, a tela mostra a contagem e diz que ainda é cedo para concluir |
| Instruções reais serem mais difíceis que as do experimento | O teste com e sem prompt roda nos dados da pessoa, e a tela mostra a nota dela |
| Abrir na 0.2.1 um projeto salvo na 0.2.2 | Conferir o que acontece. Se não abrir, a mensagem precisa dizer que o arquivo é de uma versão mais nova |
