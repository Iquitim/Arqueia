# Plano 009: equipes de agentes

Status: **aprovado** em 2026-12-22 · Responde à [spec 009](spec.md) e à [pesquisa](pesquisa.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Contrato da equipe | Um formato próprio e neutro, com agentes, relações, condições e limites, conferido por esquema | É a base da tela, do motor, da spec 011 e do Agent Spec |
| Execução | Uma máquina de passos única para as quatro formas. Cada passo é gravado antes do próximo | Permite parar, mostrar, continuar e rodar de novo de um ponto |
| Repasse | O pedido original vai junto em toda chamada, posto pela equipe | Foi o que corrigiu os erros medidos |
| Número sem fonte | Comparar os números da resposta com o que as ferramentas devolveram | O modelo pequeno inventou uma quantidade |
| Paralelo | Fila por modelo carregado | O motor responde um pedido por vez |
| Permissões | A chave guarda agente, ferramenta e destino | Um colega nunca herda |
| Condições | Lista fechada: contém, igual, maior, menor, opção do SLM | Sem código dentro do projeto |
| Projetos antigos | O agente sozinho continua igual | CA-100 |

## Módulos

Pacote novo `equipe/`: `contrato.py`, `verificar.py`, `passos.py`, `formas.py`, `linha.py` (linha do tempo) e `prova.py`. `agente/conversa.py`, com 446 linhas, só passa a chamar a equipe. Na tela: `web/js/equipe/` com `canvas.js`, `linha.js`, `ficha.js` e `prova.js`.

## Portões

- **Segurança:** limites de passos, tempo e tokens sempre ligados. A fala de um agente entra no outro marcada como dado.
- **Desempenho:** a equipe gasta menos de 50 ms por passo fora do modelo. A linha do tempo guarda até 500 passos por conversa.
- **Experiência:** começa por três equipes prontas. A estimativa de chamadas aparece antes de enviar.
- **Modularização:** `equipe/` não importa a interface nem a rede. Recebe os agentes por contrato.

## Riscos

| Risco | O que fazer |
|---|---|
| Equipe de LLMs pequenos errar mais do que um agente só | A prova da equipe compara e diz isso à pessoa |
| O canvas ficar confuso | A equipe é uma cápsula que se abre, como os modelos |
