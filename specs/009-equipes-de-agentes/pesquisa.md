# Pesquisa 009: onde uma equipe pequena erra

Experimento de 2026-12-22. Um chefe e dois especialistas, um pedido só: “Um pedido a 22 km com 6 itens e chuva atrasa? E quantos entregadores preciso amanhã?”. Temperatura 0, LLMs do catálogo. Uma execução por linha: mostra o tipo de erro, e não uma taxa de acerto.

| Como o chefe repassa | Framework | Granite 4.2 3B | Granite 4.2 8B |
|---|---|---|---|
| Com as próprias palavras | LangChain | Errou: usou hoje no lugar de amanhã | não testado |
| Instruído a repassar a pergunta inteira | LangChain | Errou: o especialista não soube o dia | Errou: usou hoje |
| Instruído a repassar a pergunta inteira | Strands | Errou: **inventou** 2 entregadores | Errou: usou hoje |
| A equipe anexa o pedido original | LangChain | **Acertou** | não testado |
| A equipe anexa o pedido original | Strands | **Acertou** | não testado |

Na sequência do CrewAI, em que cada tarefa já recebe o pedido inteiro, os dois modelos acertaram quando a ferramenta passou a aceitar só “hoje” ou “amanhã”. Antes disso, o de 3 bilhões escreveu a chamada da ferramenta como texto.

**O que muda no desenho**
1. O pedido original acompanha toda chamada entre agentes. Quem faz isso é a equipe, e não o prompt.
2. Uma ferramenta diz os valores que aceita, em lista, sempre que forem poucos.
3. Se um especialista devolve um número que nenhuma ferramenta disse, a linha do tempo marca: “sem fonte”.
4. Um modelo maior não corrige um repasse ruim.

## Medidas da implementação

### CA-98: quando a equipe vence e quando perde

Medido em 2026-12-22 com a aba Prova. Granite 4.2 3B na RTX 5070, temperatura 0, dados inventados, seis pedidos por linha. O chefe usa o LLM, e os especialistas usam regras. O outro lado é um agente só, com o mesmo LLM e tudo o que a equipe usa.

| Cenário | Equipe | Um agente só | Tempo da equipe |
|---|---|---|---|
| 9 tabelas, pedidos que juntam duas | 4 de 6 | **6 de 6** | 1,8 vez |
| 9 tabelas, pedidos simples | 6 de 6 | 5 de 6 | quase igual |
| 32 tabelas, pedidos simples | **5 de 6** | 0 de 6 | não se compara |
| 32 tabelas, pedidos que juntam duas | 2 de 6 | 0 de 6 | não se compara |

Com 32 tabelas, o agente sozinho nem começa: só a descrição das ferramentas passa dos 8.192 tokens que o motor lê. É a razão mais forte para dividir. Com poucas ferramentas, um agente só acerta mais e responde antes. Seis pedidos são poucos: a tela avisa que as diferenças pequenas podem ser acaso.

O teste automático repete o contraste só com SLM, sem LLM: a equipe Central acerta 4 de 4, e o agente Entregas sozinho, 2. No assunto dele, os dois empatam.

### O que a medida revelou e foi corrigido
1. O modelo pequeno às vezes **escreve** a chamada ao colega no meio do texto, com a marca errada. A Arqueia passou a reconhecê-la, desde que a ferramenta exista e o trecho não tenha vindo de outro agente. Antes disso, a equipe acertava 1 de 6 no primeiro cenário.
2. Às vezes ele só anuncia que vai consultar e para. A equipe pede, uma única vez, que ele chame a ferramenta.
3. “Quantas trocas no Norte?” contava as linhas da tabela. Agora lê a coluna.
4. Quando ninguém responde, a mensagem diz o motivo.
