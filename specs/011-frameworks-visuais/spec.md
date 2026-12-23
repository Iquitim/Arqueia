# Spec 011: frameworks de agentes, de forma visual

Status: **aprovada** em 2026-12-22 · Versão 1.0.0 · 2026-12-22 · Entra na 0.2.3

## 1. Contexto

LangChain, Strands, CrewAI e outros resolvem o mesmo problema com palavras diferentes. Quem quer aprender ou escolher precisa ler várias documentações.

A ideia: **um desenho, vários frameworks**. A equipe da spec 009 é o desenho. A pessoa vê o código de cada framework ao lado, entende o que muda, roda e leva embora. Também traz um projeto que já existe e o vê desenhado.

A pesquisa está em `pesquisa.md`, com o que já existe no mercado.

## 2. Requisitos

### A. Ver
| ID | Requisito |
|---|---|
| RF-1101 | Na equipe, a vista **Código** mostra o desenho de um lado e o projeto do outro. Um seletor troca de framework |
| RF-1102 | Clicar em um bloco destaca as linhas que ele gera, e clicar em uma linha destaca o bloco. Mudar o desenho muda o código na hora |
| RF-1103 | **Comparar** põe dois frameworks lado a lado e liga as partes equivalentes: quem decide, como se passa a conversa, onde fica a memória |
| RF-1104 | Cada framework usa as próprias palavras no código, com a tradução para as da Arqueia. Exemplo: agente e tarefa no CrewAI, nó e aresta no LangGraph |
| RF-1105 | O que um framework não faz do mesmo jeito aparece antes de gerar: **igual**, **parecido**, com a diferença explicada, ou **não dá** |

### B. Gerar
| ID | Requisito |
|---|---|
| RF-1111 | Frameworks: LangGraph com LangChain, Strands, CrewAI, OpenAI Agents SDK, Google ADK, Microsoft Agent Framework, Pydantic AI, LlamaIndex Workflows, AG2, Agno, Haystack e smolagents |
| RF-1112 | Um framework só aparece como pronto se passar nos testes da seção 3. Os que não passarem ficam fora da versão, com o motivo escrito |
| RF-1113 | O código é o que uma pessoa experiente escreveria naquele framework: legível, comentado em português, sem biblioteca da Arqueia escondida |
| RF-1114 | O projeto sai completo: código, versões fixas, licenças, instruções, um teste e um arquivo de ambiente sem segredos |
| RF-1115 | Os modelos da pessoa vão junto, como na spec 010, ou são chamados na Arqueia aberta, por MCP. A pessoa escolhe e vê a diferença |
| RF-1116 | Um bloco que não pode sair da Arqueia é avisado antes, com a saída possível |
| RF-1117 | Também exporta a equipe em **Agent Spec**, o formato aberto |

### C. Rodar
| ID | Requisito |
|---|---|
| RF-1121 | **Rodar aqui** prepara um ambiente separado, baixado só quando pedido, com tamanho e origem ditos antes. Pode ser removido |
| RF-1122 | Cada framework tem o seu ambiente e o seu Python. O CrewAI, que não aceita o 3.14, usa o 3.13 |
| RF-1123 | A conversa roda no framework, e o canvas acende os blocos como na spec 009. A mesma pergunta em dois frameworks mostra resposta, passos, tokens e tempo |
| RF-1124 | Por padrão usa o LLM aberto da Arqueia. Usar um serviço pago exige a chave da pessoa, que não vai para o projeto exportado |
| RF-1125 | A telemetria dos frameworks fica desligada, tanto ao rodar aqui quanto no projeto gerado |

### D. Importar
| ID | Requisito |
|---|---|
| RF-1131 | Abre uma pasta, um zip ou um arquivo de um framework da lista, ou um Agent Spec, e cria o desenho |
| RF-1132 | **Importar nunca executa o código.** Ele é só lido, como texto |
| RF-1133 | O que foi entendido vira bloco. O que não foi vira um bloco **Código não traduzido**, com o trecho e o motivo. Nada some em silêncio |
| RF-1134 | Antes de criar, mostra o que virou desenho, o que ficou de fora e o que falta para rodar |
| RF-1135 | Ferramentas em Python vêm desligadas. Ligar uma exige ver o código e autorizar, e ela roda no ambiente separado |
| RF-1136 | Chaves e senhas encontradas não entram no projeto. A tela avisa onde estavam |
| RF-1137 | O projeto original não é alterado |

## 3. Quando um framework está pronto

1. Gera as quatro formas de equipe, ou diz quais não faz.
2. O projeto instala do zero no Windows e o teste dele passa.
3. Conversa com um LLM local da Arqueia e usa um modelo treinado aqui.
4. Um projeto gerado e importado de volta dá o mesmo desenho.
5. Importa três projetos públicos de exemplo do próprio framework, com licença que permita o uso no teste, e o que não entendeu está à vista.

## 4. Aceite

| ID | Cenário |
|---|---|
| CA-107 | A mesma equipe roda em todos os frameworks prontos, sem mudar o desenho |
| CA-108 | Clicar em qualquer bloco destaca as linhas certas, em todos |
| CA-109 | O projeto exportado roda em outro computador, sem a Arqueia |
| CA-110 | Importar um projeto que apagaria um arquivo ao ser executado não apaga nada |
| CA-111 | Um projeto com uma chave de API escrita no código é importado sem ela |
| CA-112 | Sem **Rodar aqui**, nada é baixado e nenhum framework é instalado |

## 5. Ondas

| Onda | Frameworks | Por quê |
|---|---|---|
| 1 | LangGraph com LangChain, Strands e CrewAI | Os que você citou, e três jeitos bem diferentes de pensar |
| 2 | OpenAI Agents SDK, Google ADK e Microsoft Agent Framework | Grandes, ativos e com ideias próximas das da onda 1 |
| 3 | Pydantic AI, LlamaIndex Workflows, AG2, Agno, Haystack e smolagents | Ampliam o alcance. Entram os que passarem |

As três ondas são da 0.2.3. Gerar, rodar e importar andam juntos em cada framework.

## 6. Limites que a tela vai dizer

- Código livre pode montar agentes de modos que não dá para saber sem executar. Nesses casos, o desenho fica incompleto, e a tela mostra onde.
- A mesma equipe pode responder diferente em cada framework, porque cada um escreve o prompt do seu jeito.
- Os frameworks mudam rápido. Cada versão da Arqueia vale para as versões testadas, que ficam à vista.

## 7. Fora desta spec

Frameworks que não são em Python, editar o código e ver o desenho acompanhar, publicar em nuvem, importar por endereço da internet e executar projeto importado sem revisão.
