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

![Um Transformer aberto: o diagrama com as peças à esquerda, a atenção entre os pedaços da frase no centro e as chances do próximo pedaço à direita](docs/guia/img/transformer.png)

## Cada método com o seu desenho

Nem tudo é modelo de linguagem. Árvore, floresta, vizinhos, Bayes, regressão, rede neural e previsão de séries têm, cada um, o seu desenho e a sua fórmula, preenchida com os números do caso.

| Árvore de decisão | Rede neural |
|---|---|
| ![As perguntas da árvore, com o caminho do caso em roxo](docs/guia/img/arvore.png) | ![Os neurônios e os pesos de uma rede neural](docs/guia/img/rede.png) |
| **Mapa de respostas** | **Previsão de séries** |
| ![A resposta do modelo para muitos casos de uma vez](docs/guia/img/mapa.png) | ![O passado, os próximos dias e a faixa provável](docs/guia/img/previsao.png) |

## Da previsão à decisão

Prever é metade do caminho. Outros blocos filtram, calculam e resumem tabelas, decidem por regras, escolhem o que cabe no orçamento, formam pares, dividem o trabalho e montam rotas. Funcionam com qualquer tabela, com ou sem modelo.

![O exemplo Clientes que podem sair: o modelo dá a chance e as regras dizem o que fazer com cada cliente](docs/guia/img/decidir.png)

## O que dá para fazer

| | |
|---|---|
| **Modelos de texto** | Treinar um pequeno Transformer do zero, acompanhar, pausar e continuar depois |
| **Desenhos, sons e vídeos** | O mesmo Transformer, criando peças bem pequenas |
| **Modelos de tabela e de série** | Ensinar com CSV ou Excel e comparar sempre com a resposta mais simples possível |
| **Decisões** | Trabalhar a tabela, aplicar regras e otimizar; a tela diz se a resposta é comprovadamente a melhor |
| **Agentes** | Conversar com o seu fluxo, com memória, conhecimento, ferramentas MCP, outros agentes A2A e modelos do Ollama |
| **Levar o trabalho** | Salvar o projeto inteiro em um arquivo `.arqueia`, ou baixar o modelo com um programa em Python que o usa sem a Arqueia |

Onze exemplos já vêm prontos para mexer. Os dados deles são inventados.

## Instalar

Windows 10 (versão 1809 ou mais nova) ou Windows 11, de 64 bits. Na [página da versão mais recente](https://github.com/Iquitim/Arqueia/releases/latest), escolha:

- **Instalador:** não pede senha de administrador, cria atalhos e abre arquivos `.arqueia` com dois cliques.
- **Portátil:** extraia o zip inteiro e abra `Arqueia.exe`. Os dados ficam na mesma pasta.

O programa ainda não tem assinatura digital, então o Windows pode mostrar o aviso "O Windows protegeu o computador". Para continuar, clique em **Mais informações** e em **Executar assim mesmo**. O [guia](docs/guia/Guia%20da%20Arqueia.pdf) ensina a conferir o arquivo pelo `SHA256.txt` da versão.

## Privacidade

Seus dados e modelos ficam no seu computador, e a Arqueia não coleta estatísticas de uso. Algo só sai dele se você ligar uma ferramenta ou um agente de fora e permitir. Antes, a tela mostra o comando ou o endereço e o que será enviado.

## Limites

- Os modelos criados aqui são pequenos. Imitam bem um assunto, mas não conversam sobre tudo como os grandes.
- Ainda não há ajuste fino de modelos abertos nem uso de placa de vídeo.
- Só há versão para Windows.

## Rodar a partir do código

Requer Windows, Python 3.14 e [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run arqueia                                     # abre o programa
uv run pytest -n 4                                 # testes do motor
node tests/tela/uso.mjs                            # testes de tela (Node 22 e Chrome)
node tests/tela/treino.mjs
node tests/tela/explorar.mjs central,metodos
node tests/tela/blocos.mjs                         # salvar, regras e condições
node tests/tela/tamanhos.mjs claro 1               # monitores, em três partes: 1, 2 e 3
node docs/guia/gerar.mjs                           # prints e guia em PDF
uv run --group build python empacotar/montar.py    # portátil, instalador e SHA-256 em dist/
```

O instalador precisa do [Inno Setup 6](https://jrsoftware.org/isinfo.php). Para usar outra pasta de dados, defina `ARQUEIA_DADOS`.

| Pasta | O que tem |
|---|---|
| `src/arqueia` | Motor em Python e, em `web/`, a interface |
| `specs`, `docs/decisoes.md` | Especificações e decisões do projeto |
| `empacotar` | Portátil e instalador |
| `ferramentas` | Treino dos exemplos que vão prontos |
| `docs/guia` | O guia, em HTML e PDF, e o programa que tira os prints |
| `docs/maquetes` | Maquetes usadas antes do código |
| `marca` | Logo e símbolo originais |
| `build`, `dist` | Gerados: o caminho e o resultado do empacotamento |

## Licença

Código sob [Apache 2.0](LICENSE). O nome e o logo da Arqueia não são cedidos pela licença.
