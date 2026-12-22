# Pesquisa da spec 007

Consultas e medições de 2026-12-22. As seções até “Dados candidatos” foram escritas antes de executar qualquer modelo. O que foi medido está em “Resultados”.

## Motor de execução

| Opção | A favor | Contra |
|---|---|---|
| **llama.cpp** (`llama-server`) | Licença MIT, versão pronta para Windows, pacote Vulkan de 29 MB para placas de vários fabricantes, aceita ferramentas e adaptadores LoRA | Muda depressa: a versão precisa ser fixada e testada |
| Exigir o Ollama | Já funciona hoje | É o que o pedido quer evitar |
| PyTorch também para conversar | Um motor só | Centenas de MB para todos |

Pacotes da compilação b13605: processador 26 MB, Vulkan 29 MB, CUDA 13.5 228 MB mais 406 MB de bibliotecas. Todos têm SHA-256 publicado. O Vulkan sozinho parece bastar. A diferença de velocidade para CUDA ainda precisa ser medida.

## Modelos candidatos

Todos com licença Apache 2.0, sem cadastro e com modelo de conversa que prevê ferramentas. Tamanho do arquivo no repositório.

| Modelo | Arquivo | Origem |
|---|---|---|
| Granite 4.0 350M | 0,22 GB (Q4_K_M) | ibm-granite |
| Qwen3.5 0.8B | 0,52 GB (Q4_0) | ggml-org |
| SmolLM3 3B | 1,78 GB (Q4_K_M) | ggml-org |
| Ministral 3 3B | 2,00 GB (Q4_K_M) | mistralai |
| Granite 4.2 3B | 2,09 GB (Q4_K_M) | ibm-granite |
| Gemma 4 E2B | 2,65 GB (Q4_0) | ggml-org |
| Qwen3.5 4B | 2,82 GB (Q4_K_M) | ggml-org |
| Gemma 4 E4B | 4,80 GB (Q4_0) | google |
| Ministral 3 8B | 4,84 GB (Q4_K_M) | mistralai |
| Granite 4.2 8B | 4,98 GB (Q4_K_M) | ibm-granite |
| Gemma 4 12B | 6,50 GB (Q4_0) | google |
| gpt-oss 20B | 11,28 GB (MXFP4) | ggml-org |
| Qwen3.8 27B | 18,07 GB (Q4_K_M) | ggml-org |

Falta testar em português e com ferramentas, um a um, antes de entrar na lista.

## Ler o computador

O campo comum do Windows (`AdapterRAM`) não serve: tem 32 bits e, no computador do teste, mostrou 4 GB para uma RTX 5070. A leitura precisa vir do DXGI.

## Fine-tuning

| Opção | Conclusão |
|---|---|
| **PyTorch e PEFT**, em um complemento à parte | Há pacotes para Windows e Python 3.14. O PyTorch 2.16 tem 126 MB só para processador e cerca de 550 MB com CUDA 13.2, sem contar as outras bibliotecas. O bitsandbytes, usado no QLoRA, publica pacote para Windows |
| Treino do próprio llama.cpp | O projeto o descreve como trabalho em andamento. O LoRA no processador ainda é uma proposta aberta |
| Motor próprio em NumPy | Serve aos SLMs da Arqueia. Não é realista para bilhões de parâmetros |

O treino usa os pesos originais do modelo, e não o GGUF de conversar: é outro download, maior. O adaptador é convertido por um script do llama.cpp e carregado junto do modelo.

Guias consultados divergem sobre a memória do QLoRA em modelos de 8 bilhões: de 6 a 14 GB. Por isso a spec pede medição no computador da pessoa.

**Experimento a fazer, com autorização:** treinar um modelo de até 1 bilhão com 100 pares, na placa e no processador, converter, carregar e comparar antes e depois. Passa se as respostas da prova mudarem como pedido e o ciclo couber em uma hora na placa.

## Dados candidatos

| Base | Uso | Licença |
|---|---|---|
| Aya | Instruções, com português | Apache 2.0 |
| OpenAssistant (oasst1) | Conversas, com português | Apache 2.0 |
| MASSIVE, intenções | Decidir, com português | Apache 2.0 |
| Tweet Sentiment Multilingual | Classificar, com português | CC BY 3.0 |
| FaQuAD | Perguntas em português | CC BY 4.0 |
| Wikipédia | Textos em português | CC BY-SA 3.0 |
| TinyStories | Histórias em inglês | CDLA-Sharing 1.0 |
| MNIST e Fashion-MNIST | Imagens pequenas | MIT |
| Speech Commands | Sons curtos | CC BY 4.0 |
| UCI: Iris, Adult, Wine Quality, Bank Marketing, Bike Sharing, Student Performance | Tabelas | **A conferir página a página**: a API não informa |

Ficam fora, por ora: HateBR e IMDB em português (sem licença declarada na página), ASSIN 2 (licença desconhecida) e Canarim (só uso não comercial).

O Hugging Face oferece as linhas em JSON sem conta, e a UCI entrega CSV direto. Nenhuma biblioteca nova parece necessária para ler as bases.

## Resultados

Medido em um computador com 16 núcleos lógicos, 62 GB de memória e uma placa NVIDIA de 12 GB. Em outros, os tempos mudam.

### Modelos

Os 14 modelos foram baixados e testados com 8 pedidos que exigem ferramentas e 6 perguntas em português. As notas ficam em `src/arqueia/abertos/medidas.json`. É uma peneira, e não uma avaliação de qualidade: serve para não recomendar a um agente quem não usa ferramentas. O Qwen3.8 27B acertou todas, mas faz só 2 tokens por segundo quando não cabe na placa.

### Fine-tuning

| Modelo | LoRA | QLoRA | Ferramentas, antes → depois (LoRA) |
|---|---|---|---|
| Qwen3 0.6B | 4.276 MB | 4.058 MB | 2 → 4 de 4 |
| Qwen3.5 0.8B | 6.098 MB | 5.724 MB | 3 → 4 de 4 |
| SmolLM3 3B | 9.814 MB | 3.934 MB | 0 → 0 de 4 |
| Granite 4.2 3B | 9.686 MB | 5.100 MB | 4 → 4 de 4 |

Pico de memória da placa com pares de tamanho comum, em 20 passos. Com 100 pares curtos e 60 a 80 passos, o Granite e o Qwen3.5 deram a resposta exata em 6 de 6 pedidos novos.

- Um treino curto apagava o uso de ferramentas. Por isso, antes do treino, o próprio modelo responde a 16 pedidos com ferramentas, e essas respostas entram em cerca de 20% do estudo. O Qwen3 0.6B com QLoRA ainda perdeu uma: foi de 2 para 1.
- **Só no processador:** o Qwen3 0.6B fez 20 passos em 2 min 37 s, cerca de 3,3 s por passo. Modelos de 3 bilhões não foram testados assim.

### O agente com LLM aberto

Com a descrição antiga das ferramentas, o Granite 4.2 3B chamou a mesma tabela seis vezes e respondeu uma visita de seis. A descrição passou a dizer o que há em cada coluna, a tabela passou a aceitar ordem, e o prompt leva a data de hoje. Nas cinco perguntas do teste, ele passou a responder as cinco com a ferramenta certa, errando uma vez a data de amanhã, o que levou a incluí-la também no prompt. O Ministral 3 3B ainda confundiu cliente com entregador em uma. Modelos pequenos erram, e a resposta sempre mostra que blocos foram usados.

### Dados

As 26 bases abriram, viraram bloco e treinaram um modelo. As maiores da UCI demoram: 14 a 66 s para chegar, e a tela avisa.

## Fontes

- [llama.cpp, versões](https://github.com/ggml-org/llama.cpp/releases) e [treino](https://github.com/ggml-org/llama.cpp/tree/master/examples/training)
- [LoRA no processador, proposta 31258](https://github.com/ggml-org/llama.cpp/pull/31258)
- [Conversão de adaptadores](https://huggingface.co/blog/ngxson/gguf-my-lora)
- [PyTorch](https://pypi.org/project/torch/) e [bitsandbytes](https://pypi.org/project/bitsandbytes/)
- [Hugging Face](https://huggingface.co) e [UCI](https://archive.ics.uci.edu)
