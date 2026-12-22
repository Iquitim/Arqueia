# Arqueia: visão do produto

Status: **rascunho para revisão** · Versão 0.2.0 · 2026-12-19

## 1. O que é

A Arqueia é um ambiente visual e local para **desenvolver inteligência artificial**: projetar a arquitetura de um modelo, treiná-lo, enxergar como funciona, melhorá-lo com evidência e colocá-lo para agir dentro de um sistema.

Ela cobre modelos de linguagem pequenos (SLMs), IA clássica e agentes, em português brasileiro e sem exigir programação ou GPU.

**Tese:** quem consegue ver e modificar cada parte de um modelo aprende mais e constrói melhor do que quem só aperta "treinar".

## 2. Para quem

| Público | O que precisa | Como é atendido |
|---|---|---|
| **Analista** (principal) | Construir e entender sem programar | Próximo passo sugerido e explicações sobre o próprio projeto |
| **Pesquisador** | Controle, reprodutibilidade e comparação | Todos os detalhes no próprio elemento, na mesma interface |
| Estudante e professor | Ver o conceito acontecer | Exemplos locais e lições |

Há uma experiência só. A didática é a primeira camada do mesmo instrumento, e não um modo simplificado.

## 3. As três camadas

### Camada 1: Modelos

| Família | Exemplos do que se projeta |
|---|---|
| SLM | Atenção, recorrência, espaço de estados, especialistas, híbridos, tokenizador |
| Redes neurais clássicas | MLP, CNN, RNN |
| Redes neurais de grafos (GNN) | Classificação de nós, previsão de ligações, propriedades de grafos |
| ML tabular | Regressão, árvores, ensembles, agrupamento |
| Séries temporais | Modelos clássicos e LEBRE |
| Texto clássico | N-gramas, Naive Bayes, classificadores |
| IA simbólica | Regras, busca, sistemas especialistas |

**Dois pontos de partida para SLMs:**
- **Do zero:** pesos aleatórios e arquitetura projetada pela pessoa.
- **De um modelo aberto:** abrir, entender, ajustar e comparar um modelo já treinado.

### Camada 2: Laboratório

O ciclo comum a todas as famílias: **projetar → prever → treinar → enxergar → diagnosticar → modificar → comparar**.

- **Arquitetura viva:** mudar um bloco atualiza na hora dimensões, parâmetros, memória e tempo estimado.
- **Raio X:** inspecionar o interior do modelo, do zero ou aberto. Cada família tem a sua visão: ativações e atenção, fronteiras de decisão, divisões, resíduos.
- **Evolução por evidência:** cada mudança é um experimento, e o programa separa melhora real de acaso.

### Camada 3: Agente (harness)

O agente é um **projeto próprio**, separado do projeto de modelo, porque pode reunir vários modelos. Tem três espaços: Montagem, Conhecimento e Execução.

O harness é o sistema em volta do modelo, que lhe dá contexto, memória, ferramentas e limites. Também é projetado num canvas e observado passo a passo.

| Componente | Papel |
|---|---|
| Memória | De conversa, de episódios e de conhecimento, sempre visível e editável |
| Grafos | Grafo de conhecimento como memória e grafo de execução com desvios e laços controlados |
| MCP | Usar ferramentas externas e oferecer modelos da Arqueia como ferramenta |
| A2A | Conversar com outros agentes |
| Modelos | Qualquer família, inclusive várias juntas no mesmo sistema |
| Avaliação | Medir tarefas completas, e não só respostas isoladas |

**O que une as camadas:** quando um agente falha, a pessoa desce da execução até a chamada, o modelo e o seu interior. Ali decide se corrige o harness, os dados, o ajuste ou a arquitetura, e mede se melhorou.

## 4. Limites que o produto assume

- **Modelo pequeno do zero não vira agente generalista.** Na faixa prevista para treino em CPU, ele serve a domínios e tarefas estreitos. No harness, modelos abertos maiores tendem a conduzir, e os criados na Arqueia atuam como especialistas. O programa testa a aptidão antes de recomendar um papel.
- **Ollama executa, não treina.** Sua documentação cobre importar e executar modelos e adaptadores treinados em outro lugar. Na Arqueia, ele seria fonte de execução e destino do resultado. O ajuste fino partiria, em regra, dos pesos originais do modelo, e não da cópia quantizada.
- **Ver por dentro depende do acesso aos pesos.** Um modelo acessado só por API permite observar entradas, saídas e tempo, não o interior.
- **Ajuste fino em CPU é limitado.** Com 8 GB de RAM, só modelos abertos bem pequenos devem ser viáveis. A faixa será medida.
- **Cada modelo aberto tem licença própria.** O programa a mostra antes do download e do compartilhamento.
- **"Fronteira"** significa técnicas atuais e a melhor qualidade para o hardware da pessoa, não igualar modelos comerciais gigantes.

## 5. Posicionamento

Levantamento inicial de 2026-12-19, por buscas na web, não exaustivo:

| Grupo | Exemplo | O que já oferece |
|---|---|---|
| Ajuste fino sem código | [Unsloth Studio](https://unsloth.ai/docs/new/studio) | Treino, execução e exportação locais. A documentação consultada indica que, só com CPU, não há treino |
| Construção visual de agentes | [Langflow](https://docs.langflow.org/mcp-server) | Fluxos visuais com MCP e, segundo resultado de busca, A2A |
| Treino visual de redes | [Projeto independente](https://dev.to/zainaml/i-built-a-visual-drag-and-drop-ml-trainer-no-code-required-free-open-source-3e50) | Canvas de treino com exportação para PyTorch |

As partes existem separadas. Não encontramos uma ferramenta que reúna arquitetura, IA clássica, interior do modelo e harness, com treino em CPU e foco em pt-BR. É uma **hipótese de diferencial**, a confirmar com análise mais ampla antes de uso público.

## 6. Ecossistema

| Projeto | Papel |
|---|---|
| **Desata** | Prepara dados e aplica modelos dentro de fluxos. Mantém seu ML tabular rápido |
| **Arqueia** | Projeta, entende, compara e versiona modelos e harnesses |
| **LEBRE** | Família de séries temporais na Arqueia e inspiração para a evolução por evidência |

Cada um funciona sozinho. Como o Desata só chama endereços internos previamente autorizados por um administrador, o primeiro caminho proposto de volta é um pacote de modelo em arquivo.

## 7. Plataforma

- Windows primeiro, com núcleo portável.
- Referência mínima: notebook de 4 núcleos, 8 GB de RAM, sem GPU.
- GPU opcional.
- Código aberto. Licença Apache 2.0.
- Distribuição em instalável e portátil.

## 8. Escopo e ordem de construção

Todas as famílias e camadas pertencem ao produto desde o início. A ordem segue só dependências técnicas:

1. Contratos comuns, projeto e motor de execução
2. Famílias de modelo e canvas de arquitetura
3. Observação, comparação e modelos abertos
4. Harness, memória, grafos, MCP e A2A
5. Pacotes, serviço local e integração com o Desata

Interface, didática, segurança e testes acompanham todas as etapas.

## 9. Mapa de specs proposto

| Spec | Tema |
|---|---|
| 001 | Fundação: projeto, contratos, execução e versões |
| 002 | Experiência: navegação, profundidade progressiva, didática e identidade visual |
| 003 | Canvas e arquitetura viva |
| 004 | Dados e tokenização |
| 005 | SLM do zero |
| 006 | IA clássica e LEBRE |
| 007 | Modelos abertos e ajuste fino |
| 008 | Laboratório: Raio X, avaliação e evolução por evidência |
| 009 | Harness: memória, grafos, MCP e A2A |
| 010 | Exportação, serviço local e Desata |
