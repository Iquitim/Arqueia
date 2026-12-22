# Tarefas 006: Arqueia 0.2.2

Status: **aprovado** em 2026-12-22 junto com o [plano](plan.md)

| Nº | Tarefa | Requisitos | Prova |
|---|---|---|---|
| T72 | Guardar a referência da 0.2.1: pesos de um treino, projetos e versões | RF-616 | `test_receita.py` |
| T73 | Entradas declaradas no motor, modelos para baixar e conferência dos dados | RF-641 a 645 | `test_entradas.py` |
| T74 | Guia no passo 2, escrever ou colar e “Como ele vai ler” | RF-641 a 644 | `tests/tela/guia-dados.mjs` |
| T75 | Coluna instrução: treino, uso, teste com e sem, programa exportado | RF-631, 632, 634, 635 | `test_instrucoes.py` |
| T76 | Prompt de sistema na tela do SLM, com os avisos, e exemplo pronto | RF-631 a 636 | `tests/tela/receita.mjs` |
| T77 | Receita no motor: técnicas, limites, assinatura e retomada | RF-611, 612, 616 | `test_receita.py` |
| T78 | Receita editável, avisos e volta ao recomendado | RF-611 a 614 | `tests/tela/receita.mjs` |
| T79 | Comparar duas versões: receita, desenho, curvas e notas | RF-615, 624 | `tests/tela/receita.mjs` |
| T80 | Controle de camadas, de 1 a 8 | RF-627 | `tests/tela/slm.mjs` |
| T81 | Personalizar no diagrama, com rascunho, conferência e pontos de partida | RF-621 a 626 | `test_rascunho.py`, `tests/tela/personalizar.mjs` |
| T82 | Experimento: quanto vale um “Gostei” | RF-604 | `pesquisa.md` |
| T83 | Avaliações no motor: guardar, reservar, levar para o treino, antes e depois | RF-601 a 607 | `test_avaliacoes.py` |
| T84 | Gostei, Não gostei e a aba Avaliações | RF-601 a 607 | `tests/tela/avaliacoes.mjs` |
| T85 | Respostas certas como exemplos no prompt do LLM | RF-605 | `test_agente.py` |
| T86 | Menu Exibir, com preferências deste computador | RF-651, 654, 655, 658, 659 | `tests/tela/exibir.mjs` |
| T87 | Fios retos e Organizar o fluxo | RF-652, 653 | `tests/tela/exibir.mjs` |
| T88 | Contador de tokens e aviso ao terminar o treino | RF-656, 657 | `test_agente.py`, `tests/tela/exibir.mjs` |
| T89 | Projetos antigos, tamanhos de tela e os dois temas | CA-80 | `test_projetos_antigos.py`, `tests/tela/tamanhos.mjs` |
| T90 | Manual, guia, README e pacotes 0.2.2, sem publicar | | conferência visual e pacote aberto |
