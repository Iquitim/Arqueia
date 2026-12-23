# Pesquisa 011: frameworks de agentes

Consulta em 2026-12-22. Versão, licença e Python vêm do PyPI ou do repositório oficial.

## Frameworks

| Framework | Versão | Última publicação | Python | Licença |
|---|---|---|---|---|
| LangGraph | 1.3.6 | 2026-12-22 | 3.11 ou mais | MIT |
| LangChain | 1.7.1 | 2026-12-21 | 3.11 ou mais | MIT |
| Strands Agents | 1.70.0 | 2026-12-15 | 3.10 ou mais | Apache 2.0 |
| CrewAI | 1.15.54 | 2026-12-19 | 3.10 a 3.13 | MIT |
| OpenAI Agents SDK | 0.29.0 | 2026-12-21 | 3.10 ou mais | MIT |
| Google ADK | 2.17.1 | 2026-12-17 | 3.11 ou mais | Apache |
| Microsoft Agent Framework | 1.29.0 | 2026-12-18 | 3.11 ou mais | MIT |
| Pydantic AI | 2.83.0 | 2026-12-19 | 3.11 ou mais | MIT |
| LlamaIndex Workflows | 2.26.1 | 2026-10-21 | 3.10 ou mais | MIT |
| AG2 | 1.4.4 | 2026-12-18 | 3.11 ou mais | Apache 2.0 |
| Agno | 3.3.5 | 2026-12-18 | 3.9 ou mais | Apache |
| Haystack | 3.6.0 | 2026-12-10 | 3.11 ou mais | Apache 2.0 |
| smolagents | 1.26.1 | 2026-12-16 | 3.10 ou mais | Apache 2.0 |

Ainda não verificado em nenhum: se roda no Windows com modelo local e quais das quatro formas de equipe cada um expressa bem. É o primeiro experimento.

## Fora da lista

| Framework | Motivo |
|---|---|
| AutoGen | O repositório foi [arquivado](https://github.com/microsoft/autogen) e recomenda o Microsoft Agent Framework |
| Semantic Kernel | Ainda recebe código, mas a Microsoft já entra pelo Agent Framework |
| langgraph-supervisor | [Sem manutenção ativa](https://docs.langchain.com/oss/python/migrate/langgraph-supervisor). Usar agentes como ferramentas |
| CAMEL | Última publicação em 2026-03-22 |
| DSPy | Trata de otimizar prompts e programas, e não de desenhar equipes |
| Claude Agent SDK | Feito em torno do Claude Code, e não de modelos locais |

BeeAI e Deep Agents são ativos e podem entrar depois.

## Agent Spec

O [Open Agent Specification](https://github.com/oracle/agent-spec) descreve agentes e fluxos em JSON ou YAML, sem depender de framework. A biblioteca `pyagentspec` 26.3.1 aceita licença Apache 2.0 ou UPL 1.0 e traz adaptadores para LangGraph, CrewAI, OpenAI Agents SDK, Microsoft Agent Framework, AutoGen e WayFlow.

- **A favor:** um formato aberto para trocar equipes, em vez de criarmos outro.
- **Contra:** os adaptadores andam atrás dos frameworks. O do LangGraph pede versão menor que 1.3, e a atual é 1.3.6. Código gerado por adaptador também não é o que uma pessoa escreveria.
- **Conclusão:** serve para entrar e sair. O código mostrado na tela é gerado por nós, no jeito próprio de cada framework.

## O que já existe

- O [LangConfig](https://www.langconfig.com/) diz montar, testar e exportar fluxos de LangChain, LangGraph e Deep Agents.
- Uma [análise](https://vibecoding.app/blog/crewai-review) diz que o construtor visual do CrewAI exporta Python.
- O Agent Spec já leva uma mesma descrição a vários frameworks, por código.

Por isso, “inédito” não pode ser prometido para o conjunto. O que não encontramos em uma ferramenta só: o mesmo desenho lado a lado em vários frameworks, com o código ligado aos blocos, rodando no computador da pessoa com modelos que ela treinou. Não encontrar não prova que não existe.

## Configuração em arquivo

- CrewAI separa agentes e tarefas em `agents.yaml` e `tasks.yaml`.
- Google ADK tem [Agent Config](https://adk.dev/agents/config/) em YAML. Uma fonte secundária diz que é experimental e que só aceita Gemini: conferir.
- Microsoft Agent Framework tem [fluxos declarativos](https://learn.microsoft.com/en-us/agent-framework/workflows/declarative). A documentação diz que eles ainda não aceitam Python 3.14.

Esses arquivos são mais seguros e fáceis de importar do que código livre.

# Experimentos (2026-12-22)

## Onda 1 no Windows, com modelo local

LangGraph com LangChain, Strands e CrewAI foram instalados em ambientes separados, com Python 3.13, e conversaram com o motor da Arqueia pelo formato da API da OpenAI. Nos três, uma ferramenta usou um modelo de tabela treinado na Arqueia, em ONNX. **Os três funcionam.** Os erros de resposta vieram do repasse entre agentes (ver a pesquisa da spec 009).

| Framework | Espaço em disco | Tempo do pedido, na RTX 5070 |
|---|---|---|
| LangGraph e LangChain | 55 MB | 22 s |
| Strands | 103 MB | 21 s |
| CrewAI | 563 MB | 16 s |

O CrewAI rodou em sequência, e os outros com um chefe: os tempos não se comparam. Na placa AMD integrada, o LangChain passou de 150 segundos, porque o modelo raciocina antes de cada resposta. A Arqueia precisa mandar no raciocínio também quando atende um framework.

## Ondas 2 e 3

As nove bibliotecas têm um conjunto de dependências que se resolve para Windows com Python 3.13, de 20 a 86 pacotes. Nenhuma tinha sido executada nesta fase. Os resultados finais dos doze estão em [testado.md](../../docs/testado.md).

## Importar só lendo

O código de seis repositórios públicos foi lido com o `ast` do Python, sem executar nada. A conta diz quantos agentes têm cada parte escrita de um modo que dá para ler.

| Repositório | Agentes | Prompt | Ferramentas e colegas | Todos os ajustes |
|---|---|---|---|---|
| crewAI-examples | 71 | 100% | 75% | 56% |
| openai-agents-python | 165 | 94% | 92% | 72% |
| adk-samples | 95 | 79% | 91% | 35% |
| samples, do Strands | 131 | 71% | 71% | 40% |
| deepagents | 22 | 68% | 64% | 9% |
| langgraph-swarm-py | 4 | 50% | 100% | 50% |

- É uma sonda, e otimista: reconhece a forma do código, sem ainda montar o desenho.
- Conta só agentes criados pelas funções principais. Grafos do LangGraph montados nó a nó não entraram.
- 98 arquivos do deepagents não puderam ser lidos. A causa não foi investigada.

**Conclusão.** Ler sem executar traz a maior parte dos agentes, mas raramente todos os ajustes. O bloco **Código não traduzido** será comum, e a tela de conferência da importação é parte central, e não um detalhe.
