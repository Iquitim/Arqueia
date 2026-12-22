# Plano 007: modelos e dados abertos

Status: **aprovado** em 2026-12-22 · Responde à [spec 007](spec.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Motor | `llama-server` b13605 com Vulkan, dentro do pacote, com o SHA-256 conferido ao montar | Um arquivo só serve para placas de vários fabricantes e para o processador |
| Acesso ao motor | Só em 127.0.0.1, porta livre e chave nova por sessão. Fecha com o programa | Outra página ou programa não conversa com ele |
| Catálogo | Lista fechada no código, com revisão e SHA-256 de cada arquivo | O que a pessoa baixa é o que foi testado |
| Downloads | Um arquivo parcial, retomado do ponto em que parou e só renomeado depois de conferido | Um arquivo pela metade nunca é usado |
| Selos | Conta simples: arquivo, conversa e folga do Windows. A velocidade medida substitui a estimativa | Dá para mostrar a conta inteira na página |
| Fine-tuning | PyTorch, PEFT e transformers em um Python próprio, instalado pelo `uv` com hashes travados | O pacote principal não muda de tamanho nem ganha dependências |
| Erro do treino | Só nas posições da resposta, em pedaços de até 1.024 tokens | O pico de memória caiu de 30 para menos de 10 GB |
| Resultado | Adaptador LoRA em GGUF, ligado e desligado por pedido | O original não muda, e a comparação usa o mesmo motor |
| Dados | Linhas em JSON do Hugging Face, CSV da UCI e JSON do Banco Central | Nenhuma biblioteca nova |

## Módulos

| Parte | Motor | Interface |
|---|---|---|
| B, C | `abertos/` (`baixar`, `maquina`, `motor`, `fichas`, `modelos`), `agente/llm.py` | `abertos/` (`casca`, `modelos`, `baixas`, `bloco`) |
| D | `abertos/complemento.py`, `abertos/ajuste.py`, `abertos/treino/` | `abertos/ajuste.js`, `resultado-ajuste.js` |
| E | `abertos/bases.py`, `abertos/dados.py`, `servico/abertos.py` | `abertos/dados.js`, `fonte.js` |

## Portões

**Segurança**
- Nenhum modelo baixado traz código: GGUF e safetensors, com `trust_remote_code` desligado e sem pickle.
- O que vem de fora é lido como dado, com limite de tamanho, também depois de aberto.
- Os pedidos à internet não levam nada da pessoa nem do projeto.

**Desempenho**
- O catálogo abre sem rede. Prévia e download só com um clique.
- O treino roda em outro processo. A conversa libera a placa antes.

**Experiência**
- Os dois catálogos usam a mesma tela, no desenho do Desata.
- Quem chega por um bloco volta a ele com o que escolheu.

## Riscos

| Risco | O que fazer |
|---|---|
| Uma origem mudar de endereço ou formato | Mensagem clara, e o catálogo mostra a data da conferência |
| Placa que falha | O motor volta para o processador e avisa |
| Computador muito diferente do testado | O selo é estimativa até haver medição, e diz isso |
