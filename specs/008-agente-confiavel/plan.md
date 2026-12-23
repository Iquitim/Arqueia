# Plano 008: um agente em que dá para confiar

Status: **aprovado** em 2026-12-22 · Responde à [spec 008](spec.md) e à [pesquisa](pesquisa.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Fora do assunto | Opção nova no Decisor e trava de palavras do projeto | Juntas, deixaram passar no máximo 6 em 60. Nenhuma basta sozinha |
| Vocabulário da trava | Palavras dos exemplos, mais nomes de blocos, colunas e valores. A pessoa pode acrescentar | Diminui a recusa de pedidos legítimos |
| Pedido recusado | Sem palavras do assunto: “não sei”. Com algumas: mostra as opções | A pessoa nunca fica sem saída |
| Decisor | Comitê de três sementes, guardado como uma versão só | Média de 90 para 96 em 108, com menos oscilação |
| Comparar versões | Mesma prova, pedido a pedido, contando só onde discordam | Duas notas soltas enganam: a diferença pode ser sorteio |
| Projetos antigos | Decisor de uma rede continua valendo e não aparece como mudado | Nada do que a pessoa treinou se perde |
| Datas dos exemplos | Somar semanas inteiras ao criar o projeto | O dia da semana e os pesos prontos continuam certos |
| Onde rodar um LLM | Medir placa e processador no primeiro uso e guardar o melhor | O modelo pequeno foi mais rápido no processador |

## Módulos

`familias/texto/decidir.py` (opção e comitê), novo `familias/texto/assunto.py` (trava), `agente/exemplos.py` (moldes gerais), `agente/conversa.py` (três respostas), `servico/avaliacoes.py` (comparação), `exemplos/dados.py` (datas), `abertos/maquina.py` (onde rodar). Listas escritas à mão em `tests/referencia/pedidos/`, nunca lidas pelo treino.

## Portões

- **Segurança:** o relatório de problemas mostra o texto inteiro antes de copiar, sem nomes de pasta nem dados do projeto.
- **Desempenho:** treinar o Decisor da Central leva até 30 segundos no processador. Decidir continua imediato.
- **Experiência:** “não sei”, “em dúvida” e “sei” têm textos e cores próprios, e cor nunca é o único sinal.
- **Modularização:** a trava não conhece a tela nem o agente: recebe textos e devolve o motivo.

## Riscos

| Risco | O que fazer |
|---|---|
| Recusar pedidos legítimos | Lista escrita à mão por exemplo, com ao menos 40 pedidos. Sem passar nela, o Decisor não sai |
| Listas que eu mesmo escrevo parecem comigo, e não com quem usa | Trocar parte delas pelos pedidos reais que você quiser ceder |
