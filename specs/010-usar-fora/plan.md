# Plano 010: usar os modelos fora da Arqueia

Status: **aprovado** em 2026-12-22 · Responde à [spec 010](spec.md) e à [pesquisa](pesquisa.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| ONNX | Escrito por nós com a biblioteca `onnx`, opset 21 e `ai.onnx.ml` 5, em precisão dupla nas tabelas | Respostas iguais nas provas. Os conversores comuns partem do scikit-learn, que não é o nosso formato |
| Conferência | `onnxruntime` dentro do pacote. Compara 1.000 casos antes de entregar | RF-1017. Custa cerca de 21 MB no download, com o `onnx` |
| Empates do Vizinhos | Distância arredondada, e desempate pela ordem da linha | Eram a única diferença |
| SLM em GGUF | Só nos desenhos que cabem. **Personalizar** ganha o modelo pronto “Compatível com Ollama” | O recomendado de hoje, com GELU, não cabe |
| Desenho recomendado | Não muda | Os SLMs prontos e os da pessoa continuam valendo |
| Fine-tuning | Unido ao original por um leitor de GGUF próprio, em NumPy, com a atenção guardada em 8 bits. O adaptador separado só serve ao llama.cpp | O Ollama 0.40 deixou de aceitar adaptadores. A união não pede o PyTorch |
| Serviço local | Um segundo servidor, em outra porta, com chave própria | A porta da interface nunca fica exposta |
| MCP e A2A | Escritos por nós, como os clientes de hoje, e provados com os clientes oficiais | Sem dependência nova no pacote |
| API de textos | O formato da OpenAI, com o raciocínio controlado pela Arqueia | Os frameworks não sabem desligá-lo |

## Módulos

`exportar/onnx_tabela.py`, `onnx_texto.py`, `gguf_texto.py`, `conferir.py` e `ficha.py`. Pacote novo `servir/`: `porta.py`, `chaves.py`, `api.py`, `mcp.py`, `a2a.py` e `registro.py`. Na tela: `web/js/usar-fora/`.

## Portões

- **Segurança:** só 127.0.0.1, chave obrigatória, `Origin` e `Host` conferidos, limite por minuto e desligado por padrão. A chave não vai para o projeto nem para o registro.
- **Desempenho:** exportar e conferir um modelo de tabela em até 5 segundos.
- **Experiência:** a pergunta é “onde você vai usar?”, e nunca o formato.
- **Modularização:** `exportar/` recebe ficha e pesos, sem saber de projeto. `servir/` só chama serviços existentes.

## Riscos

| Risco | O que fazer |
|---|---|
| O arquivo passar aqui e falhar em outro programa | Provar em um programa que não seja Python (CA-102) |
| O Ollama recusar o GGUF que o llama.cpp aceita | Só prometer Ollama depois do teste real |
