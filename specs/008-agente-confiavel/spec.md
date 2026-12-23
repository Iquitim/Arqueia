# Spec 008: um agente em que dá para confiar

Status: **aprovada** em 2026-12-22 · Versão 1.1.0 · 2026-12-22 · Entra na 0.2.3

## 1. Contexto

| O que vimos na 0.2.2 | Parte |
|---|---|
| Com o SLM no núcleo, “Qual é a capital da França?” recebe a previsão de demanda | A |
| Na oficina, “quantas caixas eu preciso?” recebe “26 linhas” do bloco Por onde passar | A e B |
| Em Clientes que podem sair, “quais clientes vão sair?” deixa o Decisor em dúvida | B |
| Em um teste, treinar com poucas avaliações baixou os acertos de 85 para 79, em 108. A causa não foi investigada | C |
| A previsão da Central vai só até 27/12/2026. Depois disso, “amanhã” não está na tabela | D |
| Instalador, Ollama, MCP e A2A nunca foram usados de verdade | E |

As specs 009 a 011 dependem desta: uma equipe erra mais do que um agente se cada um já erra sozinho.

## 2. Requisitos

### A. Reconhecer o que não sabe
| ID | Requisito |
|---|---|
| RF-801 | Um pedido fora do assunto não é respondido por um bloco. O agente diz que não tem como responder e mostra o que sabe fazer |
| RF-802 | “Não sei”, “estou em dúvida” e “sei” são três situações diferentes na tela, cada uma com o seu motivo |
| RF-803 | O SLM que decide estuda também pedidos fora do assunto. A pessoa pode ver, editar e acrescentar outros |
| RF-804 | Um pedido cujas palavras o SLM não conhece nunca é respondido com confiança alta |
| RF-805 | Sem a informação pedida entre os blocos ligados, o agente diz isso, e não responde com outro número |

### B. Acertar o que é central
| ID | Requisito |
|---|---|
| RF-811 | Cada exemplo pronto com agente tem uma lista de pedidos centrais, escrita à parte e nunca usada no treino. Ela inclui as sugestões que a própria tela mostra |
| RF-812 | Os Decisores prontos só saem no pacote se passarem nessa lista |
| RF-813 | A melhora vale também para o Decisor que a pessoa cria: os moldes de exemplo ganham variedade, e não respostas decoradas dos exemplos prontos |

### C. Avaliações que não pioram o agente
| ID | Requisito |
|---|---|
| RF-821 | Antes de mudar o treino, descobrir por que os acertos caíram, em várias sementes, e registrar em `pesquisa.md` |
| RF-822 | Depois de Levar para o treino, a versão nova é comparada com a atual na mesma prova. Só entra em uso sozinha se não for pior |
| RF-823 | Se for pior, a atual continua. A tela mostra o que melhorou, o que piorou e deixa a pessoa decidir |
| RF-824 | Com poucos pedidos na prova, a tela diz que a diferença pode ser acaso |

### D. Exemplos com datas atuais
| ID | Requisito |
|---|---|
| RF-831 | Ao abrir um exemplo, as datas são calculadas a partir de hoje, mantendo os dias da semana. “Amanhã” sempre existe na previsão |
| RF-832 | Um projeto já criado nunca tem as datas mudadas |
| RF-833 | Nos testes e no guia, a data é fixa, para o resultado se repetir |

### E. Provar o que nunca foi provado
| ID | Requisito |
|---|---|
| RF-841 | Roteiro de instalação: instalar, abrir, abrir um `.arqueia` com dois cliques, atualizar por cima da 0.2.2 sem perder projetos e desinstalar sem apagar dados |
| RF-842 | Conversa com um Ollama real, um servidor MCP real por programa e por endereço, e um agente A2A real feito com a biblioteca oficial |
| RF-843 | Uma tabela no repositório diz o que foi testado, em qual computador e quando. O que não foi testado aparece como não testado, também nas notas da versão |
| RF-844 | Um relatório opcional, que a pessoa lê antes e copia se quiser, ajuda quem tiver placa AMD ou Intel, ou pouca memória, a contar o que aconteceu. Nada é enviado |

## 3. Aceite

As metas em número são propostas. O experimento da parte A diz se são alcançáveis, e qualquer mudança volta para aprovação.

| ID | Cenário |
|---|---|
| CA-88 | Em 60 pedidos fora do assunto, no máximo 6 recebem a resposta de um bloco |
| CA-89 | Em ao menos 40 pedidos do assunto por exemplo, escritos à mão, a parte A não derruba mais que 2 pontos dos acertos |
| CA-90 | Todos os pedidos centrais dos três exemplos com Decisor vão ao bloco certo |
| CA-91 | Em 10 sementes, levar avaliações ao treino nunca põe em uso uma versão pior na prova |
| CA-92 | Com o relógio em qualquer dia de 2027, “quantos entregadores preciso amanhã?” responde com a linha certa |
| CA-93 | Os roteiros da parte E passam, ou o que falhou está escrito nas notas da versão |

## 4. Fora desta spec

Assinatura digital, SLM que responde perguntas de conhecimento geral e envio automático de erros.

## 5. O que depende de você

- **Instalador:** o teste instala e desinstala a Arqueia em um computador de verdade. Pode ser no seu, com autorização, ou em outro.
- **Ollama:** precisa ser instalado para o teste.
- **Placas AMD e Intel, e pouca memória:** só com acesso a esses computadores.
