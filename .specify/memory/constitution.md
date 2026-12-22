# Constituição da Arqueia

Status: **aprovada** · Versão 1.1.0 · Ratificada em 2026-12-19 · Emendada em 2026-12-19 (princípio II: uma experiência só, sem modo avançado, após a avaliação da maquete)

Princípios inegociáveis. Toda spec, plano e mudança deve respeitá-los. Para mudar um princípio, altera-se primeiro este arquivo, com justificativa.

## I. Especificação antes do código

- Toda mudança de comportamento começa por `spec.md` (o quê e o porquê), segue para `plan.md` (o como) e depois `tasks.md`, com cada tarefa ligada a um requisito.
- Nada é implementado antes da aprovação da spec correspondente.
- Recomendação não é decisão: só o que foi aprovado entra como requisito.

## II. A experiência é o produto

- O fluxo principal não exige terminal nem código.
- Há **uma experiência só**, com profundidade progressiva: o essencial aparece primeiro, e o detalhe fica no mesmo lugar, a um clique. Não existem modos separados por tipo de usuário.
- Toda tela ajuda a responder: o que aconteceu, por que, como corrigir e quanto vai custar.
- Cada família de modelo usa a representação visual que melhor a explica. Nenhuma é forçada a um desenho único.
- A interface continua respondendo durante tarefas longas, e elas podem ser canceladas.
- Teclado, contraste e temas claro e escuro são requisitos, não acabamento.

## III. CPU é caminho completo

- Projetar, treinar, avaliar, usar e exportar funcionam sem GPU em todas as famílias. O tamanho viável do modelo varia com a máquina.
- GPU é aceleração opcional.
- Antes de um treino longo, o programa estima tempo, memória e disco, e mostra a incerteza.
- Limites de desempenho prometidos ao público vêm de medições reprodutíveis.

## IV. Português brasileiro primeiro

- Interface, ensino, erros, exemplos e avaliação nascem em pt-BR.
- A avaliação de linguagem usa textos e tarefas brasileiros, não só traduções.

## V. Local, privado e do usuário

- O núcleo funciona offline, sem conta, nuvem ou telemetria.
- A rede só é usada por ação explícita, com destino e finalidade à vista.
- Dados, pesos, memórias de agentes e históricos pertencem ao usuário, que pode inspecionar, exportar e apagar.

## VI. Honestidade científica

- Medição, estimativa e simulação são sempre identificadas como tais.
- Métrica de qualidade usa dados separados do treino, e todo resultado tem uma referência simples de comparação.
- Uma melhoria só é anunciada quando a evidência a sustenta. Empate e piora também são mostrados.
- Visualizar pesos, ativações ou atenção não é apresentado como leitura do pensamento do modelo nem como prova de causa.
- O programa diz o que um modelo não sabe fazer.

## VII. Reprodutibilidade

- Cada execução registra versões de dados, arquitetura, configuração, semente, ambiente e artefatos, com resumo criptográfico.
- Quando a repetição exata não é possível, isso fica registrado.
- Um modelo aprovado nunca é trocado em silêncio, e toda troca pode ser desfeita.

## VIII. Segurança por padrão

- Abrir um projeto, modelo ou pacote nunca executa código.
- Código de extensões só roda com consentimento informado, em processo separado e com limites.
- Agentes começam sem permissões. Cada ferramenta, pasta ou conexão é concedida explicitamente, e ações com efeito externo pedem confirmação por padrão.
- Texto vindo de documentos, ferramentas ou outros agentes é dado, não ordem.
- Todo laço de agente tem limite de passos, tempo e recursos.
- Segredos não vão para projetos, pacotes ou registros.

## IX. Partes separadas por contratos

- Motor, armazenamento, execução, observabilidade, integrações e interface são desacoplados. O motor é utilizável sem a interface.
- Famílias de modelo e blocos são declarativos: descrevem portas, parâmetros, validação, custo e visualização.
- Nenhum fornecedor, biblioteca ou arquitetura é obrigatório para o conceito do produto.
- Desata e LEBRE se conectam por contratos versionados, sem banco compartilhado nem importações internas.

- Nenhum arquivo de código escrito à mão passa de **800 linhas**, inclusive testes, scripts e estilos. Uma verificação automática bloqueia o excesso, e a divisão é feita por responsabilidade.
- Não há ciclos entre módulos.

## X. Profundidade antes de quantidade

Uma família só é considerada pronta quando a pessoa consegue **projetar, treinar ou ajustar, enxergar, comparar, exportar e recarregar** seus modelos. Famílias sem etapa de treino, como regras, declaram o equivalente.

## XI. Desempenho é requisito

- Toda spec com impacto perceptível define orçamento de tempo, memória ou disco para a referência mínima de hardware.
- Otimização parte de medição, e regressão acima do limite definido bloqueia a mudança.
- Desempenho nunca é obtido removendo segurança ou escondendo informação do usuário.

## XII. Quatro portões

Nenhum plano é aprovado sem responder aos portões de **segurança, desempenho, experiência e modularização**, descritos em `docs/processo-sdd.md`.
