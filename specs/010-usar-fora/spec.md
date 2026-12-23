# Spec 010: usar os modelos fora da Arqueia

Status: **aprovada** em 2026-12-22 · Versão 1.0.0 · 2026-12-22 · Entra na 0.2.3

## 1. Contexto

| Modelo | Hoje |
|---|---|
| SLM, tabela e série | Um zip com `modelo.json`, `pesos.npz` e um programa em Python |
| Fine-tuning de LLM aberto | Um adaptador GGUF guardado pela Arqueia, sem botão para levar |
| Agente | Não sai |

O zip atende quem programa em Python. Falta atender quem usa outra linguagem, outro programa ou outro agente.

## 2. Requisitos

### A. Uma tela por destino
| ID | Requisito |
|---|---|
| RF-1001 | O botão **Usar fora** de cada versão pergunta onde o modelo será usado, e não o formato: em um programa, no Ollama, em outro agente, em um site ou em Python |
| RF-1002 | Só aparecem destinos que servem àquele modelo. Os outros dizem por que não servem |
| RF-1003 | Cada destino traz instruções curtas e um trecho pronto para copiar, com o nome e as colunas do modelo da pessoa |

### B. Arquivos
| ID | Requisito |
|---|---|
| RF-1011 | **ONNX** para os modelos de tabela, com o preparo das colunas dentro do arquivo: quem usa manda os valores como estão na tabela |
| RF-1012 | **ONNX** para o SLM de textos, com o tokenizador ao lado, se o experimento passar |
| RF-1013 | **Ollama e llama.cpp:** o fine-tuning sai como adaptador ou já unido ao modelo original, com o `Modelfile` pronto |
| RF-1014 | **SLM próprio em GGUF:** só se o experimento mostrar respostas iguais. A tela diz quais desenhos podem sair assim |
| RF-1015 | **Python:** o zip de hoje continua e passa a ter uma função para importar, e não só um comando |
| RF-1016 | As séries, com a LEBRE entre elas, saem em Python e pelo serviço local. ONNX não guarda bem um modelo que se atualiza a cada dado |
| RF-1017 | Antes de entregar, a Arqueia abre o arquivo e compara as respostas com as do modelo original. Se diferirem além da margem declarada, não entrega e explica |

### C. Serviço local
| ID | Requisito |
|---|---|
| RF-1021 | **Ligar serviço** oferece os modelos e agentes escolhidos a outros programas deste computador. Começa desligado e fecha com a Arqueia |
| RF-1022 | Atende por API HTTP com descrição OpenAPI, por **MCP**, como ferramenta para outros agentes, e por **A2A**, para agentes e equipes |
| RF-1023 | Os modelos que escrevem textos atendem também no formato da API da OpenAI, que a maioria dos frameworks aceita |
| RF-1024 | Só escuta em 127.0.0.1, exige chave e recusa pedido com `Origin` ou `Host` estranho. A chave pode ser trocada |
| RF-1025 | A tela mostra quem chamou, o quê e quando, com pausa em um clique. Um limite por minuto evita travar o computador |
| RF-1026 | Um agente atendendo de fora nunca usa sozinho uma ferramenta que pede permissão: o pedido aparece na Arqueia |

### D. Ir com a verdade junto
| ID | Requisito |
|---|---|
| RF-1031 | Todo pacote leva a ficha do modelo: para que serve, dados de treino, como foi medido, limites, versão e licença dos dados e do modelo original |
| RF-1032 | A tela avisa quando o arquivo carrega dados da pessoa. O método Vizinhos guarda as próprias linhas de treino, e um SLM pode repetir trechos do que estudou |
| RF-1033 | Nenhum pacote usa pickle ou executa código ao ser aberto |

## 3. Aceite

| ID | Cenário |
|---|---|
| CA-101 | Os sete métodos de tabela saem em ONNX e dão a mesma resposta em 1.000 casos, com valores vazios e categorias nunca vistas |
| CA-102 | Um ONNX roda em um programa que não é Python, sem nada da Arqueia |
| CA-103 | Um fine-tuning exportado conversa em um Ollama real, com respostas equivalentes |
| CA-104 | Um cliente MCP real encontra e usa um modelo de tabela |
| CA-105 | Uma página aberta no navegador não consegue chamar o serviço sem a chave |
| CA-106 | Com o serviço desligado, nenhuma porta nova é aberta |

## 4. Experimentos antes de prometer

1. **SLM em GGUF.** O SLM da Arqueia já pode ter RMSNorm, posição rotativa e SwiGLU, peças da família Llama. Diferem, ao menos, os vieses e o tokenizador. Verificar se um desenho inteiro cabe, com respostas iguais.
2. **SLM em ONNX**, incluindo os que geram imagens, sons e vídeos.
3. **Tamanho.** Quanto as bibliotecas de ONNX pesam no pacote. Se for muito, viram complemento baixado à parte.

## 5. Fora desta spec

Abrir o serviço para a rede ou a internet, publicar no Hugging Face, rodar em celular e importar modelos ONNX.
