# Pesquisa 010: ONNX e GGUF

Experimentos de 2026-12-22. Os três que a spec pedia **passaram**.

## Modelos de tabela em ONNX

Os métodos foram escritos em ONNX com o preparo das colunas dentro, em precisão dupla. Cada um respondeu 1.000 casos sorteados, com vazios e categorias nunca vistas, contra a conta da Arqueia.

| Tarefa | Resultado |
|---|---|
| Duas respostas (atrasou) | Os 7 métodos com a mesma resposta em 1.000 de 1.000 |
| Várias respostas (clima) | 6 métodos iguais em 1.000; Vizinhos em 999 |
| Estimar um número (distância) | Árvore, floresta, sequência, regressão e rede iguais. Bayes não faz esta tarefa. Vizinhos difere em 24 de 1.000 |

As 24 diferenças do Vizinhos na estimativa são todas **empates** exatos de distância na última vaga. Cada programa desempata de um jeito. Solução: arredondar a distância e desempatar pela ordem da linha, nos dois lados.

Os arquivos têm de 1 a 101 KB.

## SLM em ONNX

Os nove SLMs prontos, de textos, estilos, imagens, sons, vídeos e decisões, fizeram a mesma escolha em todas as posições de 100 sequências sorteadas cada. A maior diferença nas notas foi 0,00002. O arquivo dá as notas do próximo token. O tokenizador e o laço que escreve vão ao lado.

A peça Vizinhança também foi escrita em ONNX e conferida.

## SLM em GGUF

Um SLM com o desenho da família Llama abriu no motor padrão (llama.cpp) e fez a mesma escolha do original em quatro textos de teste, com diferença de até 0,01 no logaritmo da chance.

**O que o desenho precisa ter:** posição rotativa, normalização antes, SwiGLU, atenção e densa alternadas, tokens por parte (BPE) e nenhum viés na saída. O viés não fez falta: o erro foi 0,3712 com ele e 0,3716 sem.

**O que não cabe:** o desenho recomendado hoje, com GELU e tokens por palavra; normalização depois; e a peça Vizinhança. Esses SLMs saem em ONNX e Python.

**Diferença conhecida:** palavras que misturam letras, números e sublinhado, como “a1” e “b_2”, são cortadas de outro modo.

**No Ollama 0.40.25:** um SLM da Arqueia foi criado com o `Modelfile` e escreveu. De 4 textos, 2 saíram idênticos. Um diferiu só na quebra de linha final, e outro mudou depois de cerca de 32 tokens. A causa provável, não confirmada, é o modo como cada programa descarta o começo quando o texto passa da janela de contexto.

## Peso no pacote

Para escrever e conferir ONNX: `onnx` (3,1 MB), `onnxruntime` (17,1 MB), `protobuf` e `ml-dtypes` (0,5 MB cada). São cerca de 21 MB comprimidos, todos com versão para o Python 3.14.

# Provas da construção (2026-12-22)

| O quê | Resultado |
|---|---|
| ONNX fora do Python (CA-102) | 6 métodos de estimativa no onnxruntime-web, em Node: iguais em 1.000 de 1.000 casos |
| Adaptador LoRA no Ollama 0.40.25 | **Recusado:** “LoRA adapters are no longer supported”. Por isso o ajuste sai unido ao original |
| Fine-tuning de verdade (CA-103) | Qwen3 0.6B, 133 pares, 100 passos. Unido e aberto no Ollama, deu 6 de 6 respostas idênticas às da Arqueia, com temperatura zero |
| Clientes oficiais (CA-99 e CA-104) | `mcp` 2.4.0, `a2a-sdk` 1.4.1 e `openai` acharam, usaram e mantiveram a conversa. Roteiro em `ferramentas/protocolos/provar_servico.py` |

**Limite da CA-103:** os pares do treino seguiam um molde simples. A prova mostra que o arquivo unido responde como na Arqueia, e não que o fine-tuning seja bom.
