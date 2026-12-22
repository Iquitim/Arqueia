# Spec 001: Fundação da Arqueia

Status: **aprovada** em 2026-12-19, com o acréscimo de distribuição pedido na aprovação · Versão 1.2.0

Emendas em 2026-12-19:
- **1.1.0:** RF-161 e CA-10, sem modos separados.
- **1.2.0:** projetos de modelo e de agente (RF-106 a RF-108 e CA-14).
- **Em 2026-12-21:** emendada pela seção 7 da spec 003 (canvas único com cápsulas).

## 1. Contexto

As três camadas da Arqueia (Modelos, Laboratório e Harness) precisam da mesma base: guardar projetos, descrever blocos, validar grafos, executar trabalhos longos, versionar resultados e conter o que não é confiável.

Esta spec define essa base. As capacidades de cada família ficam nas specs 002 a 010 (ver [visão do produto](../../docs/visao-do-produto.md)). Escolhas de tecnologia ficam para o `plan.md`.

## 2. Histórias de usuário

- **H1. Analista:** quero abrir um projeto, montar um grafo e saber se ele funciona antes de esperar por um treino.
- **H2. Analista:** quero continuar usando o computador durante um treino, e pausar sem perder o trabalho.
- **H3. Pesquisador:** quero saber exatamente o que gerou um resultado e repeti-lo.
- **H4. Pesquisador:** quero acrescentar um bloco meu sem alterar a Arqueia.
- **H5. Qualquer pessoa:** quero abrir um projeto recebido sem risco de ele executar algo escondido.

## 3. Conceitos

| Conceito | Definição |
|---|---|
| Projeto | Pasta do usuário com grafos, referências a dados, experimentos e artefatos. É de **modelo** ou de **agente** |
| Bloco | Unidade declarativa com portas, parâmetros, validação, custo e visualização |
| Grafo | Blocos ligados. Pode ser de arquitetura, de preparo e treino ou de execução de agente |
| Família | Conjunto de blocos e capacidades de um tipo de modelo |
| Execução | Trabalho com estado, recursos, eventos e resultado |
| Experimento | Grafo, dados, configuração e semente, com suas execuções e métricas |
| Artefato | Resultado imutável, identificado pelo conteúdo: modelo, tokenizador, checkpoint, relatório |

## 4. Requisitos funcionais

### A. Projetos

| ID | Requisito |
|---|---|
| RF-101 | Criar, abrir, duplicar, renomear e excluir projetos. Excluir mostra o que será apagado e pede confirmação |
| RF-102 | O projeto fica numa pasta escolhida pelo usuário, em formatos documentados e versionados |
| RF-103 | Alterações são salvas automaticamente. Após uma queda, o trabalho é recuperado |
| RF-104 | Projeto de versão anterior é migrado com cópia de segurança. De versão mais nova, abre só para leitura ou é recusado com explicação |
| RF-105 | Exportar e importar projetos inteiros. A exportação deixa escolher se dados e checkpoints vão junto |
| RF-106 | Todo projeto declara o seu tipo, modelo ou agente, e os dois seguem o mesmo contrato de armazenamento, versão e execução |
| RF-107 | Um agente referencia cada modelo por uma versão aprovada e imutável. Uma nova versão só entra no agente com a confirmação da pessoa |
| RF-108 | Se um modelo referenciado faltar, o agente abre, aponta o que falta e não executa essa parte. A exportação do agente permite levar os modelos junto |

### B. Blocos e grafos

| ID | Requisito |
|---|---|
| RF-111 | Cada bloco declara em um só lugar identidade, versão, portas, parâmetros, validação, estimativa de custo, visualização e textos didáticos |
| RF-112 | As portas têm tipo e, quando aplicável, dimensões. Ligações incompatíveis são recusadas com motivo e sugestão |
| RF-113 | A validação ocorre enquanto a pessoa edita e aponta o bloco e o parâmetro com problema |
| RF-114 | O grafo aceita blocos compostos, que podem ser abertos e reutilizados |
| RF-115 | Ciclos só são aceitos em tipos de grafo que os declaram, com limite obrigatório de passos, tempo e recursos |
| RF-116 | Editar o grafo tem desfazer e refazer |
| RF-117 | Antes de executar, o programa informa se o modelo pode ser treinado, inspecionado e exportado, e o que falta |

### C. Famílias

| ID | Requisito |
|---|---|
| RF-121 | Uma família declara as capacidades que oferece: treinar, ajustar, prever, gerar, inspecionar, exportar |
| RF-122 | A interface só oferece o que a família declara, e explica o que não se aplica |
| RF-123 | Uma nova família é acrescentada sem alterar o núcleo |
| RF-124 | O contrato é provado, antes de ser congelado, com cinco casos: SLM, árvore de decisão, LEBRE, GNN e regras |

### D. Execução

| ID | Requisito |
|---|---|
| RF-131 | Trabalhos pesados rodam fora do processo da interface. A falha de um deles não derruba o programa |
| RF-132 | Estados: na fila, executando, pausando, pausado, cancelando, cancelado, concluído e falhou |
| RF-133 | Cancelar vale para todo trabalho. Pausar e retomar valem para os que declaram suporte |
| RF-134 | Checkpoints são gravados de forma atômica. Uma queda durante a gravação preserva o anterior |
| RF-135 | O usuário define limites de processador, memória, disco e prioridade |
| RF-136 | Antes de trabalhos longos, há estimativa de tempo, memória e disco com faixa de incerteza, refinada por teste curto quando possível |
| RF-137 | Progresso e métricas vêm de eventos reais. Sem total conhecido, o programa não mostra porcentagem |

### E. Versões e reprodutibilidade

| ID | Requisito |
|---|---|
| RF-141 | Cada execução registra versões de dados, grafo, blocos, configuração, semente, dependências, sistema e hardware |
| RF-142 | Artefatos são imutáveis e conferidos por resumo criptográfico ao carregar |
| RF-143 | Qualquer artefato mostra sua origem completa, do dado ao resultado |
| RF-144 | Repetir um experimento informa se o resultado foi idêntico, dentro da tolerância ou diferente |
| RF-145 | Aprovar, substituir e reverter uma versão são ações explícitas e registradas |

### F. Segurança

| ID | Requisito |
|---|---|
| RF-151 | Abrir projeto, modelo ou pacote não executa código. Formatos que exigem execução são recusados com explicação |
| RF-152 | Caminhos de pacotes ficam confinados ao destino. Tamanho, quantidade e expansão têm limites |
| RF-153 | Código de extensão só roda após aprovação do conteúdo exato naquele computador, em processo separado. Se mudar, pede nova aprovação |
| RF-154 | A tela de aprovação diz claramente o que o isolamento **não** impede |
| RF-155 | Acesso à rede só por ação do usuário, com destino e finalidade. Há um modo que bloqueia toda conexão iniciada pela Arqueia |
| RF-156 | Segredos ficam no cofre do sistema e nunca em projetos, registros ou exportações |
| RF-157 | Serviços locais só aceitam conexões do próprio computador, com autenticação e verificação de origem |

### G. Experiência comum

| ID | Requisito |
|---|---|
| RF-161 | Não há modos separados por tipo de usuário. Todo detalhe técnico é alcançável a partir do elemento a que pertence |
| RF-162 | Todo erro diz o que houve, a causa provável e como corrigir, com detalhes técnicos à parte |
| RF-163 | Toda ação do canvas tem alternativa por teclado, e o grafo tem visão em lista |
| RF-164 | Medições, estimativas e simulações têm identificação visual distinta, que não depende só de cor |

### H. Distribuição

| ID | Requisito |
|---|---|
| RF-171 | Cada versão para Windows é publicada em dois formatos: **instalável** e **portátil**, com as mesmas funções |
| RF-172 | O instalável funciona sem administrador, aparece na lista de aplicativos e pode ser removido. Projetos são preservados, salvo escolha explícita |
| RF-173 | O portátil roda ao ser descompactado, guarda dados e configurações na própria pasta e não altera o registro do Windows |
| RF-174 | Se a pasta do portátil não permitir gravação, o programa avisa e pede outro local. Nunca grava em outro lugar em silêncio |
| RF-175 | Projetos são intercambiáveis entre os dois formatos. O portátil avisa que segredos não acompanham a pasta |
| RF-176 | Cada arquivo publicado tem SHA-256 e lista de componentes com licenças |
| RF-177 | Versões estáveis são assinadas por certificado reconhecido pelo Windows. Versões sem assinatura são identificadas como de teste |
| RF-178 | A atualização só é buscada a pedido do usuário, confere a integridade antes de instalar e preserva os projetos |
| RF-179 | Componentes pesados e opcionais, como suporte a GPU, são separados do pacote principal e também podem ser instalados por arquivo local |

Opções e estratégia de assinatura: [distribuição](../../docs/distribuicao.md).

## 5. Requisitos não funcionais

Os números são **propostas a confirmar por medição**. O alvo é um notebook de 4 núcleos, 8 GB de RAM, sem GPU.

Como não há acesso a uma máquina assim, a validação é feita em três níveis:

| Nível | Onde | O que permite afirmar |
|---|---|---|
| 1. Ambiente limitado | Máquina virtual no computador de desenvolvimento, com 4 núcleos, 8 GB e sem GPU | Se **cabe e funciona**. Não comprova velocidade, pois o processador é mais rápido |
| 2. Automático | Servidores de teste do repositório público | Se uma mudança **piorou** o desempenho em relação à versão anterior |
| 3. Computadores reais | Voluntários executam um teste curto e enviam o relatório manualmente, após ver o conteúdo | Velocidade real em notebooks comuns |

Sem resultados do nível 3, nenhuma meta de velocidade é divulgada como garantida. Proposta: ao menos 5 notebooks, de modelos diferentes. O teste não envia nada sozinho e não coleta identificação pessoal.

| ID | Requisito | Meta proposta |
|---|---|---|
| RNF-01 | Abrir o programa até poder interagir | Até 5 s |
| RNF-02 | Resposta visual a uma ação comum, mesmo com treino em andamento | Até 100 ms em 95% dos casos |
| RNF-03 | Validar a edição de um grafo de 200 blocos | Até 200 ms em 95% dos casos |
| RNF-04 | Mover o canvas com 500 blocos | 30 quadros por segundo ou mais |
| RNF-05 | Memória do programa parado, com projeto aberto | Até 500 MB |
| RNF-06 | Parar um trabalho cancelado | Até 5 s. Depois disso, encerramento forçado é oferecido |
| RNF-07 | Custo da observação padrão sobre o treino | Até 5% do tempo |
| RNF-08 | Funcionamento offline | Todo o fluxo principal, com rede desligada |
| RNF-09 | Acessibilidade | WCAG 2.2 nível AA onde aplicável |
| RNF-10 | Tamanho de arquivo de código | Nenhum acima de 800 linhas, com bloqueio automático |
| RNF-11 | Portabilidade | Núcleo testado em Windows e Linux. Interface primeiro em Windows |
| RNF-12 | Idioma | Textos em pt-BR, fora do código. Caminhos e dados com acentos funcionam |

## 6. Módulos e fronteiras

| Módulo | Responsabilidade | Não pode conhecer |
|---|---|---|
| Domínio | Projeto, bloco, grafo, experimento, artefato | Todos os demais |
| Motor | Validar, estimar e coordenar | Interface, rede |
| Famílias | Blocos e capacidades de cada tipo de modelo | Interface e outras famílias |
| Execução | Processos, fila, limites, checkpoints | Interface |
| Armazenamento | Projetos, artefatos, migrações | Interface e famílias |
| Observação | Eventos, métricas, inspeções | Interface |
| Segurança | Permissões, aprovação, segredos, confinamento | Interface e famílias |
| Integrações | Ollama, MCP, A2A, Desata | Detalhes internos do motor |
| Interface | Canvas, telas, didática | Detalhes internos dos demais: usa só contratos |

Um módulo fala com outro apenas pelo contrato publicado. O `plan.md` pode refinar esta divisão, sem quebrar as proibições.

## 7. Critérios de aceite

| ID | Cenário | Requisitos |
|---|---|---|
| CA-01 | **Dado** um grafo com dimensões incompatíveis, **quando** a pessoa liga os blocos, **então** vê o motivo e uma sugestão, e nada é executado | RF-112, RF-113 |
| CA-02 | **Dado** um trabalho longo, **quando** seu processo é encerrado à força, **então** o programa continua aberto e retoma do último checkpoint íntegro | RF-131, RF-134 |
| CA-03 | **Dado** um projeto com código de extensão não aprovado, **quando** é aberto, **então** nenhum código roda e a aprovação é oferecida | RF-151, RF-153 |
| CA-04 | **Dado** um pacote com caminho que tenta sair da pasta, **quando** é importado, **então** é recusado sem gravar fora dela | RF-152 |
| CA-05 | **Dado** um artefato alterado em um byte, **quando** é carregado, **então** é recusado com explicação | RF-142 |
| CA-06 | **Dado** um computador sem rede, **quando** o fluxo da fundação é percorrido, **então** tudo funciona sem erro de conexão | RF-155, RNF-08 |
| CA-07 | **Dados** os cinco casos de família, **quando** são acrescentados, **então** nenhum arquivo do núcleo muda | RF-123, RF-124 |
| CA-08 | **Dado** um experimento concluído, **quando** é repetido, **então** o programa classifica a diferença e mostra o que mudou no ambiente | RF-141, RF-144 |
| CA-09 | **Dado** um arquivo de código com 801 linhas, **quando** as verificações rodam, **então** a mudança é bloqueada | RNF-10 |
| CA-10 | **Dado** qualquer parâmetro de um bloco, **quando** a pessoa o procura, **então** o encontra no próprio bloco em até dois cliques | RF-161 |
| CA-11 | **Dado** um Windows limpo e um usuário comum, **quando** instala, cria um projeto e desinstala, **então** nada pede administrador e o projeto continua no computador | RF-172 |
| CA-12 | **Dada** a pasta portátil movida para outro computador, **quando** é aberta, **então** projetos e configurações estão presentes, e os segredos são pedidos de novo | RF-173, RF-175 |
| CA-13 | **Dado** um pacote estável, **quando** um byte é alterado, **então** a verificação de integridade falha e a atualização é recusada | RF-176 a RF-178 |
| CA-14 | **Dado** um agente que usa a v3 de um modelo, **quando** a v4 é aprovada, **então** o agente continua na v3 até a pessoa confirmar a troca | RF-107 |

## 8. Estratégia de testes

- **Contratos:** a mesma bateria roda contra todo bloco e toda família.
- **Falhas:** queda de processo, disco cheio, memória insuficiente e gravação interrompida.
- **Segurança:** pacotes maliciosos, arquivos corrompidos, entradas aleatórias e acesso indevido ao serviço local.
- **Desempenho:** medições repetidas, com máquina e condições registradas.
- **Arquitetura:** direção das dependências, ciclos e tamanho dos arquivos.
- **Distribuição:** os dois formatos em Windows 10 e 11 limpos, sem rede e em pastas com acentos, espaços e sem permissão de gravação.
- **Experiência:** proposta de 5 analistas sem experiência em IA. Meta: ao menos 4 montam e corrigem um grafo simples sem ajuda.

## 9. Riscos

| Risco | Resposta |
|---|---|
| Contrato genérico demais, que não serve bem a ninguém | Provar com os cinco casos antes de congelar |
| Escopo amplo deixa tudo raso | Régua de família pronta, no princípio X da constituição |
| Canvas livre confunde o iniciante | Modelos prontos, validação contínua e teste com analistas |
| Isolamento de extensões entendido como garantia total | Aviso claro do limite, no RF-154 |
| Limite de 800 linhas gera fragmentação artificial | Revisão por responsabilidade e verificação de ciclos |
| Aviso do Windows afasta usuários iniciantes | Assinatura nas versões estáveis e orientação clara nas de teste |
| Componente proprietário impede a assinatura gratuita | Verificar licenças na escolha da tecnologia |
| Metas dependem de hardware não disponível | Três níveis de validação e nenhuma promessa sem medição real |
| 8 GB de RAM não comportam o conjunto | Medir cedo e carregar famílias só quando usadas |

## 10. Fora desta spec

- Blocos completos de cada família.
- Identidade visual e telas finais (spec 002).
- Memória, MCP, A2A e grafos de agentes (spec 009). Aqui só ficam os contratos que os tornam possíveis.
- Escolha de linguagem, bibliotecas e ferramenta de empacotamento.
- Loja de extensões. A primeira versão aceita blocos próprios e arquivos importados manualmente, com aprovação.

## 11. Questões abertas

- Q1. Assinatura: SignPath Foundation, certificado pago ou Microsoft Store como canal adicional.
- Q2. Como recrutar os voluntários do nível 3.
