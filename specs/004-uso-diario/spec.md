# Spec 004: uso no dia a dia (0.2)

Status: **autorizada** pelo pedido de 2026-12-21 · Versão 1.0.0 · Emenda a spec 003

## 1. Contexto

Pedidos, depois do primeiro uso da 0.1: conferir a tela em monitores de tamanhos diversos; ter um salvar de verdade, com a extensão da Arqueia, e abrir por ela; decisões que não pareçam feitas só para entregas; e pasta do projeto limpa.

O que a conferência da 0.1 mostrou:
- **Telas:** nada saía da tela, mas em notebook pequeno o canvas ficava com 30% de aproximação, em 4K sem escala tudo ficava miúdo e, abaixo de 980 pontos, o botão Executar sumia.
- **Salvar:** havia só o salvamento automático e um Exportar. O Windows não conhecia a extensão.
- **Decisões:** os nomes falavam de equipe, tarefas e entregas, e faltavam operações básicas, como filtrar, calcular e decidir por regra.

## 2. Requisitos

### A. Arquivo do projeto
| ID | Requisito |
|---|---|
| RF-401 | **Salvar** (Ctrl+S) grava o projeto em um arquivo `.arqueia`. Na primeira vez, pergunta onde; depois, grava no mesmo. **Salvar como** (Ctrl+Shift+S) sempre pergunta |
| RF-402 | O salvamento automático continua, como rede de segurança. O topo diz se há mudança que ainda não está no arquivo, e fechar com mudança pergunta se quer salvar |
| RF-403 | **Abrir arquivo**, dois cliques no Windows e soltar sobre o programa abrem um `.arqueia`. Com a Arqueia já aberta, ele abre na mesma janela |
| RF-404 | Se o arquivo mudou fora da Arqueia, ela avisa antes de substituir. Nenhum caminho abre ou grava sem a pessoa ter escolhido |
| RF-405 | O caminho do arquivo nunca vai dentro do pacote. O instalador registra a extensão e o ícone; o portátil não mexe no Windows |

### B. Decisões para qualquer área
| ID | Requisito |
|---|---|
| RF-411 | Três grupos: **Usar modelos**, **Trabalhar a tabela** e **Decidir** |
| RF-412 | Novos blocos: filtrar e ordenar, calcular coluna, resumir por grupo, decidir por regras e formar pares |
| RF-413 | **Escolher com limite** também gasta o mínimo para atingir uma meta, limita a quantidade e a quantidade por grupo |
| RF-414 | **Calcular quantos** e **Dividir por igual** deixam dizer o que se conta (pessoas, caixas, leitos) e aceitam qualquer tabela |
| RF-415 | A fórmula é lida por um interpretador próprio, só com contas. Nenhum texto da pessoa vira código |
| RF-416 | Projetos da 0.1 abrem e dão o mesmo resultado. Dois exemplos novos fora do mundo das entregas |

### C. Telas
| ID | Requisito |
|---|---|
| RF-421 | De 760 × 480 até 3840 × 2160 pontos, em pé ou deitada, nenhum botão some, sai da tela ou fica coberto |
| RF-422 | Enquanto a pessoa não arruma os painéis, o arranjo se ajusta ao tamanho da janela |
| RF-423 | Tamanho da interface ajustável (Ctrl +, Ctrl −, Ctrl 0) e lembrado. Em 4K sem escala, começa maior |

## 3. Aceite

| ID | Cenário | Prova |
|---|---|---|
| CA-41 | Salvar, mudar, salvar de novo e abrir em outra pasta de dados devolve o mesmo projeto, com modelos | `test_arquivo_projeto.py` |
| CA-42 | Arquivo mudado por fora não é substituído sem aviso; aberto de novo, vira projeto novo e o antigo fica | `test_arquivo_projeto.py` |
| CA-43 | Dois cliques em um `.arqueia` com o programa fechado e com ele aberto | janela real, depois de instalar |
| CA-44 | Cada decisão nova bate com a força bruta em casos pequenos | `test_decisao.py` |
| CA-45 | Fórmula com texto malicioso, funda demais ou com coluna errada recebe mensagem clara | `test_tabela_contas.py` |
| CA-46 | Doze tamanhos de tela, dois temas, sem botão perdido e com canvas utilizável | `tests/tela/tamanhos.mjs` |
| CA-47 | Instalar cria a associação, e desinstalar a remove e mantém os projetos | instalador silencioso |

## 4. Fora desta versão

Assinatura digital, atualização automática, vários projetos abertos ao mesmo tempo e registro da extensão pelo portátil.
