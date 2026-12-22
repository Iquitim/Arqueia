# Processo SDD da Arqueia

Status: **rascunho para revisão** · Versão 0.1.0 · 2026-12-19

## 1. Base escolhida

Recomendação: a estrutura do [GitHub Spec Kit](https://github.com/github/spec-kit) (constituição → spec → plano → tarefas), a mesma organização usada no Desata, com **portões próprios** de segurança, desempenho, UX e modularização.

| Opção | A favor | Contra |
|---|---|---|
| **Spec Kit adaptado** | Constituição no centro, feito para extensão e já familiar | Mais documentos por mudança |
| OpenSpec | Leve, bom para mudanças incrementais | Menos peso em princípios do projeto inteiro |
| Processo só nosso | Liberdade total | Teríamos de manter tudo |

Por ora usamos apenas a estrutura de arquivos. Instalar a ferramenta depende de aprovação.

## 2. O caminho de uma mudança

| Etapa | Documento | Responde | Só avança se |
|---|---|---|---|
| 1. Especificar | `spec.md` | O quê e por quê | Todo requisito é verificável e o usuário aprovou |
| 2. Experimentar, se houver dúvida técnica | `pesquisa.md` | O que foi medido | A hipótese tem resultado registrado |
| 3. Planejar | `plan.md` | Como | Os quatro portões foram respondidos e o usuário aprovou |
| 4. Dividir | `tasks.md` | Em que ordem | Cada tarefa aponta um requisito e um teste |
| 5. Construir | Código e testes | — | Verificações automáticas passam |
| 6. Conferir | Relatório de aceite | Funcionou? | Cada critério tem evidência |

Experimentos são descartáveis, ficam fora do produto e também precisam de autorização.

## 3. Os quatro portões

### Segurança
- Quais dados entram, de onde vêm e em que se pode confiar?
- O que acontece com um arquivo malicioso, corrompido ou enorme?
- Há código, rede, segredo ou ação externa envolvidos? Com qual consentimento?
- Existe teste para cada abuso previsto?

### Desempenho
- Qual é o orçamento de tempo, memória e disco nos ambientes de validação?
- Como ele é medido e qual regressão bloqueia a mudança?
- O trabalho pesado está fora da interface e pode ser cancelado?

### Experiência
- O analista conclui a tarefa sem ajuda externa?
- O pesquisador alcança os detalhes sem trocar de projeto?
- Estados vazio, carregando, erro, cancelado e concluído foram desenhados?
- Funciona por teclado, nos dois temas, com contraste adequado?

### Modularização
- Qual módulo é dono desta responsabilidade?
- Que contrato muda, e quem depende dele?
- Uma nova família ou bloco entra sem alterar o núcleo?
- Algum arquivo se aproxima do limite?

## 4. Regras de código verificadas automaticamente

| Regra | Limite |
|---|---|
| Tamanho de arquivo | Aviso acima de 500 linhas. **Bloqueio acima de 800** |
| Complexidade por função | Até 15 |
| Ciclos entre módulos | Nenhum |
| Direção das dependências | O núcleo não importa interface, rede nem integrações |
| Tipos e análise de segurança | Sem erros |
| Dependências | Versões travadas, licença compatível e sem vulnerabilidade conhecida não tratada |

**O limite de 800 linhas:**
- Conta o total de linhas do arquivo, com comentários e linhas em branco.
- Vale para código do produto, **testes, scripts, estilos e interface**.
- Só ficam de fora código gerado, código de terceiros e arquivos de dados, em lista explícita e revisada.
- Não há exceção por arquivo escrito à mão.
- Divide-se por **responsabilidade**. Arquivos como `parte2`, ou linhas espremidas para caber, são recusados na revisão.

## 5. Rastreabilidade

`Decisão (D) → Requisito (RF/RNF) → Tarefa (T) → Teste → Evidência de aceite`

Um requisito sem teste não está pronto. Um comportamento sem requisito volta para a spec.

## 6. Versões dos documentos

- Rascunho → Em revisão → Aprovada → Implementada.
- Spec aprovada só muda por emenda datada, com motivo.
- Número de desempenho permanece como **proposta** até ser medido.
