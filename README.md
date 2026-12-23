<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/Arqueia-logo-horizontal-fundo-escuro.svg">
    <img src="marca/Arqueia-logo-horizontal.svg" alt="Arqueia" width="360">
  </picture>
</p>

<p align="center">
  <strong>Um laboratório visual de inteligência artificial, no seu computador, sem programar.</strong><br>
  Monte modelos com blocos, ensine com os seus dados e veja cada conta que eles fazem.
</p>

<p align="center">
  <a href="https://github.com/Iquitim/Arqueia/releases/latest"><strong>⬇ Baixar para Windows</strong></a>
  &nbsp;·&nbsp;
  <a href="docs/guia/Guia%20da%20Arqueia.pdf">📘 Guia (PDF)</a>
  &nbsp;·&nbsp;
  <a href="#rodar-a-partir-do-código">⚙ Rodar a partir do código</a>
</p>

![O canvas da Arqueia com o exemplo Central de entregas: dados à esquerda, modelos no meio, decisões e um agente à direita, e os resultados embaixo](docs/guia/img/central.png)

## Por que existe

Usar inteligência artificial ficou fácil. Entender como ela chega a uma resposta, nem tanto. Quem quer aprender costuma escolher entre um texto cheio de fórmulas e uma ferramenta que treina o modelo e esconde o resto.

Na Arqueia, o modelo fica aberto. Você vê as peças, muda uma, treina de novo e compara. Depois liga o modelo a uma decisão de verdade: quem atender primeiro, quanto comprar, que rota fazer.

Tudo roda no seu computador, em português, sem conta e sem placa de vídeo.

## O Transformer por dentro

O diagrama clássico, montado com as peças do modelo que você treinou. Clique em uma peça para ver o que ela faz, desligue-a para ver a falta que faz e abra a conta com os números reais.

![Um Transformer aberto: o diagrama com as peças à esquerda, a atenção entre os tokens da frase no centro e as chances do próximo token à direita](docs/guia/img/transformer.png)

O **espaço vetorial** também está lá: cada token é um ponto, e os que o modelo usa de modo parecido ficam próximos. Compare o antes e o depois do treino, e veja os tokens saírem do acaso e se reorganizarem. A similaridade de cosseno aparece ao lado.

Em **Personalizar**, o diagrama vira um rascunho: acrescente, copie ou remova camadas, troque a posição, a normalização e a ativação, e veja na hora os parâmetros e o tempo de treino.

![Personalizar o Transformer: o desenho com as camadas à esquerda, os ajustes da peça no centro e o custo à direita](docs/guia/img/personalizar.png)

Para gerar texto, os controles são os mesmos dos modelos grandes: **temperatura**, **top-k** e **top-p**. O programa mostra na hora quais tokens cada corte tira do sorteio.

![O espaço vetorial: a palavra coruja ligada aos tokens mais próximos, com a similaridade de cada um ao lado](docs/guia/img/espaco.png)

## Cada método com o seu desenho

Nem tudo é modelo de linguagem. Árvore, floresta, vizinhos, Bayes, regressão, rede neural e previsão de séries têm, cada um, o seu desenho e a sua fórmula, preenchida com os números do caso.

| Árvore de decisão | Rede neural |
|---|---|
| ![As perguntas da árvore, com o caminho do caso em roxo](docs/guia/img/arvore.png) | ![Os neurônios e os pesos de uma rede neural](docs/guia/img/rede.png) |
| **Mapa de respostas** | **Previsão de séries** |
| ![A resposta do modelo para muitos casos de uma vez](docs/guia/img/mapa.png) | ![O passado, os próximos dias e a faixa provável](docs/guia/img/previsao.png) |

Nas séries, uma mesma prova compara os métodos comuns, como Holt-Winters e ARIMA, com a [LEBRE](https://github.com/Iquitim/lebre), que muda a própria estrutura só quando as provas se acumulam e registra cada decisão.

## Ver e editar os dados

Todo bloco de dados abre uma janela com tudo o que há nele, de uma tabela com um milhão de linhas a cada imagem de um conjunto. Dá para procurar, mudar e salvar ali mesmo. O arquivo original não é alterado.

![A janela de dados, com uma célula mudada em amarelo e uma linha riscada para excluir](docs/guia/img/dados.png)

## Da previsão à decisão

Prever é metade do caminho. Outros blocos filtram, calculam e resumem tabelas, decidem por regras, escolhem o que cabe no orçamento, formam pares, dividem o trabalho e montam rotas. Funcionam com qualquer tabela, com ou sem modelo.

![O exemplo Clientes que podem sair: o modelo dá a chance e as regras dizem o que fazer com cada cliente](docs/guia/img/decidir.png)

## Um agente com núcleo à vista

O agente conversa com o seu fluxo e escolhe qual bloco responde a cada pedido. Quem decide é o **núcleo**: um SLM que você treina em segundos ou um LLM aberto. A conversa mostra a chance de cada opção. Na dúvida, ele pergunta. Mesmo sem LLM, entende datas como “amanhã”, “sexta” ou “24/12” e responde com a linha daquele dia.

![A conversa com o agente: a chance de cada opção, a resposta e, ao lado, o núcleo e o prompt de sistema](docs/guia/img/agente.png)

Marque **Gostei** ou **Não gostei** em cada resposta e diga qual seria a certa. As avaliações ficam em uma aba própria, para rever e editar, e só vão para o treino quando você mandar. Uma parte fica reservada, para medir se o agente melhorou com pedidos de verdade.

![A aba Avaliações, com os pedidos, o que o agente fez e o certo](docs/guia/img/avaliacoes.png)

O prompt de sistema do agente vale para o LLM aberto. O SLM que decide não o lê: ele muda pelos exemplos. Já um SLM de textos pode aprender a seguir instruções, desde que elas estejam nos dados.

## Equipes de agentes

Vários agentes respondem juntos a um pedido, cada um com o próprio núcleo. São quatro formas: **supervisor**, **passagem** (handoff), **sequência** e **grafo**, com condições e voltas com limite. O canvas acende quem está trabalhando, e a linha do tempo guarda o que cada um recebeu, usou e devolveu.

![Uma equipe em grafo: a Análise calcula o risco, e o pedido segue para a Oferta ou para o Acompanhamento](docs/guia/img/equipe.png)

## O desenho em doze frameworks

O mesmo desenho vira código em LangGraph, Strands Agents, CrewAI, OpenAI Agents SDK, Google ADK, Microsoft Agent Framework, Pydantic AI, LlamaIndex Workflows, AG2, Agno, Haystack e smolagents. Clique em um bloco para ver as linhas dele. A tela diz o que fica igual e o que muda, compara dois frameworks e roda a equipe em um ambiente separado.

![O código da equipe em LangGraph e em CrewAI, com as linhas do agente escolhido em destaque](docs/guia/img/codigo-comparar.png)

O caminho contrário também existe: **Importar projeto de agentes** lê uma pasta, um zip ou um arquivo [Agent Spec](https://github.com/oracle/agent-spec) e monta o desenho. Nada do projeto é executado. As ferramentas em Python vêm desligadas, para você ler antes de usar.

## Usar fora da Arqueia

O que você treina serve para outros programas: em ONNX, em GGUF para o Ollama ou em Python. Com a Arqueia aberta, um **serviço local** atende modelos, agentes e equipes por HTTP, MCP e A2A, só neste computador e com uma chave.

![Usar fora: a pergunta é onde o modelo vai ser usado, e o exemplo de código já vem com as colunas da tabela](docs/guia/img/usar-fora.png)

## Modelos abertos, sem instalar mais nada

O **Catálogo** traz 14 LLMs abertos, de 350 milhões a 27 bilhões de parâmetros, todos com licença Apache 2.0 ou MIT. A Arqueia lê o seu computador e diz quais **rodam bem**, quais **rodam devagar** e quais **não são recomendados**, com a conta à vista. Um clique baixa, outro liga o modelo ao agente. O motor já vem no programa.

![O catálogo de modelos abertos: filtros à esquerda, cartões com o selo do computador no meio e a página do modelo à direita](docs/guia/img/abertos-modelos.png)

Quatro deles aceitam **fine-tuning** ali mesmo: traga pares de pedido e resposta, treine com LoRA ou QLoRA e compare as respostas de antes e de depois em pedidos que o modelo não estudou.

![O fim de um fine-tuning: o erro na prova e as respostas de antes e de depois, lado a lado](docs/guia/img/ajuste-fim.png)

O mesmo catálogo tem 26 **bases de dados abertas**, com prévia, colunas explicadas, licença em linguagem simples e a citação pronta. Uma base vira bloco com um clique.

![O catálogo de dados abertos, com a prévia da base de vinhos](docs/guia/img/abertos-dados.png)

## O que dá para fazer

| | |
|---|---|
| **SLMs em três passos** | Diga o que ele vai criar (textos, imagens, sons, vídeos ou decisões), escolha os dados e treine, do zero ou por fine-tuning de um SLM seu. Um guia mostra como devem ser os dados |
| **Receita editável** | Otimizador, taxa, agenda, camadas e outras técnicas, com o que esperar de cada mudança. Duas versões podem ser comparadas lado a lado |
| **Modelos de tabela e de série** | Ensinar com CSV ou Excel e comparar sempre com a resposta mais simples possível |
| **Decisões** | Trabalhar a tabela, aplicar regras e otimizar; a tela diz se a resposta é comprovadamente a melhor |
| **Agentes** | Conversar com o seu fluxo. O núcleo que decide é um SLM treinado por você, ou um LLM aberto, do catálogo ou do seu Ollama, com prompt de sistema, memória, grafo de conhecimento, servidores MCP e outros agentes por A2A |
| **Equipes** | Juntar agentes em quatro formas, ver cada passo e provar com pedidos de resposta conhecida |
| **Código e importação** | Levar um agente ou uma equipe a doze frameworks, e trazer projetos feitos neles |
| **Modelos e dados abertos** | Baixar um LLM que rode no seu computador, fazer fine-tuning dele e treinar os seus modelos com bases abertas |
| **Levar o trabalho** | Salvar o projeto inteiro em um arquivo `.arqueia`, ou usar o modelo em outro programa, em um site, no Ollama ou em outro agente |

Dezesseis exemplos já vêm prontos para mexer. Os dados deles são inventados.

## Instalar

Windows 10 (versão 1809 ou mais nova) ou Windows 11, de 64 bits. Na [página da versão mais recente](https://github.com/Iquitim/Arqueia/releases/latest), escolha:

- **Instalador:** não pede senha de administrador, cria atalhos e abre arquivos `.arqueia` com dois cliques.
- **Portátil:** extraia o zip inteiro e abra `Arqueia.exe`. Os dados ficam na mesma pasta.

O programa ainda não tem assinatura digital, então o Windows pode mostrar o aviso "O Windows protegeu o computador". Para continuar, clique em **Mais informações** e em **Executar assim mesmo**. O [guia](docs/guia/Guia%20da%20Arqueia.pdf) ensina a conferir o arquivo pelo `SHA256.txt` da versão.

## Privacidade

Seus dados e modelos ficam no seu computador, e a Arqueia não coleta estatísticas de uso. Algo só sai dele se você ligar uma ferramenta ou um agente de fora e permitir. Antes, a tela mostra o comando ou o endereço e o que será enviado. O catálogo e o **Rodar aqui** dos frameworks só usam a internet para baixar o que você pedir, sem enviar nada seu. A telemetria dos frameworks vai desligada. O serviço local vem desligado e não atende outros computadores.

## Limites

- Os modelos criados aqui são pequenos. Imitam bem um assunto, mas não conversam sobre tudo como os grandes.
- Os LLMs abertos usam a placa de vídeo, se houver. Os modelos criados aqui treinam só no processador.
- O fine-tuning de modelos abertos vale para quatro deles, de até 3 bilhões de parâmetros, e baixa à parte alguns GB de peças de treino. Só placas NVIDIA o aceleram: no processador, pode levar horas.
- LLMs pequenos erram. O agente mostra quais blocos usou, para você conferir.
- O código gerado para os frameworks pede um LLM. Um agente que aqui decide com um SLM ou por regras pode responder diferente lá.
- Importar lê bem projetos comuns. O que não tem bloco equivalente aparece na conferência, e não é convertido.
- Só há versão para Windows.

## Rodar a partir do código

Requer Windows, Python 3.14 e [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run python ferramentas/buscar_motor.py          # traz o motor dos modelos abertos (llama.cpp)
uv run arqueia                                     # abre o programa
uv run pytest -n 4                                 # testes do motor
node tests/tela/uso.mjs                            # testes de tela (Node 22 e Chrome)
node tests/tela/treino.mjs
node tests/tela/explorar.mjs central,metodos
node tests/tela/blocos.mjs                         # salvar, regras e condições
node tests/tela/canvas.mjs                         # lixeira, tema e métodos
node tests/tela/dados.mjs                          # janela de dados
node tests/tela/slm.mjs                            # SLM em três passos
node tests/tela/criar-midia.mjs                    # treinar imagem, som e vídeo
node tests/tela/nucleo.mjs                         # núcleo do agente
node tests/tela/foco.mjs                           # Resultados conforme o bloco
node tests/tela/receita.mjs                        # receita, camadas e prompt de sistema
node tests/tela/personalizar.mjs                   # personalizar o Transformer e comparar versões
node tests/tela/guia-dados.mjs                     # guia dos dados de um SLM
node tests/tela/avaliacoes.mjs                     # Gostei, Não gostei e a aba Avaliações
node tests/tela/abas.mjs                           # abas dos projetos
node tests/tela/catalogo.mjs                       # modelos e dados abertos, e fine-tuning
node tests/tela/equipe.mjs                         # equipes, linha do tempo e prova
node tests/tela/confianca.mjs                      # quando o agente responde, pergunta ou recusa
node tests/tela/usar-fora.mjs                      # Usar fora e serviço local
node tests/tela/codigo.mjs                         # código nos frameworks
node tests/tela/importar.mjs                       # importar projetos de agentes
node tests/tela/exibir.mjs                         # menu Exibir, fios e Organizar
node tests/tela/tamanhos.mjs claro 1               # monitores, em três partes: 1, 2 e 3
uv run python docs/guia/fonte/produto.py            # monta o guia.html a partir do texto
node docs/guia/equipes.mjs                         # prints de equipes, código e Usar fora
node docs/guia/gerar.mjs                           # demais prints e guia em PDF
uv run --group build python empacotar/montar.py    # portátil (em zip e já aberto), instalador e SHA-256 em dist/
```

O motor não fica no repositório: sem o segundo comando, a Arqueia abre, mas os LLMs do catálogo não rodam. O instalador e o portátil já o trazem.

O instalador precisa do [Inno Setup 6](https://jrsoftware.org/isinfo.php). Para usar outra pasta de dados, defina `ARQUEIA_DADOS`.

| Pasta | O que tem |
|---|---|
| `src/arqueia` | Motor em Python e, em `web/`, a interface |
| `specs`, `docs/decisoes.md` | Especificações e decisões do projeto |
| `empacotar` | Portátil e instalador |
| `ferramentas` | Treino dos exemplos que vão prontos, busca do motor e listas do catálogo de modelos e do fine-tuning |
| `docs/guia` | O guia, em HTML e PDF, o texto dele em `fonte/` e os programas que tiram os prints |
| `docs/maquetes` | Maquetes usadas antes do código |
| `marca` | Logo e símbolo originais |
| `build`, `dist` | Gerados: o caminho e o resultado do empacotamento |

## Licença

Código sob [Apache 2.0](LICENSE). O nome e o logo da Arqueia não são cedidos pela licença.
