# Plano 011: frameworks de agentes, de forma visual

Status: **aprovado** em 2026-12-22 · Responde à [spec 011](spec.md) e à [pesquisa](pesquisa.md)

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Fonte única | O contrato da equipe (spec 009). Cada framework é um tradutor que o lê | Um desenho, vários códigos |
| Tradutor | Um pacote por framework: o que sabe fazer, gerar, ler, versões travadas e testes | Um framework que muda ou sai não afeta os outros |
| Código e blocos | Cada trecho gerado leva o bloco de origem. O mapa fica fora do arquivo exportado | Clicar funciona, e o código da pessoa sai limpo |
| Ambientes | Um por framework, com o `uv` e hashes travados, como no fine-tuning. Todos com Python 3.13 | O CrewAI não aceita o 3.14, e um Python só simplifica |
| Execução | Processo separado, com limites do Windows. Usa o LLM e os modelos pelo serviço local (spec 010) | O framework nunca entra no processo da Arqueia |
| Acompanhar | O projeto manda eventos ao serviço local pelos ganchos de cada framework | O canvas acende igual em todos |
| Importar | `ast` do Python e YAML ou JSON, sempre em um processo sem rede. Nunca `import` nem execução | Abrir não executa código |
| Agent Spec | Lido e escrito direto no formato, sem a biblioteca no pacote | Os adaptadores dela estão atrás das versões atuais |

## Módulos

Pacote novo `frameworks/`: `contrato.py`, `mapa.py`, `ambiente.py`, `rodar.py`, `ler.py`, `segredos.py`, `agent_spec.py` e uma pasta por framework. Na tela: `web/js/codigo/` com `vista.js`, `comparar.js`, `rodar.js` e `importar.js`.

## Portões

- **Segurança:** importar só lê. Ferramenta importada vem desligada. Telemetria desligada por variável de ambiente e conferida por teste de rede. Chaves procuradas ao importar e ao exportar.
- **Desempenho:** mudar o desenho atualiza o código em até 100 ms. O tamanho de cada ambiente é dito antes: de 55 a 563 MB nos três medidos.
- **Experiência:** a diferença entre frameworks aparece antes de gerar. A importação sempre passa pela tela de conferência.
- **Modularização:** nenhum arquivo fora da pasta de um framework cita o nome dele, além da lista.

## Riscos

| Risco | O que fazer |
|---|---|
| Doze tradutores são muito trabalho e muita manutenção | Ondas. A primeira define o contrato, e só depois vêm as outras |
| Framework mudar durante a construção | Versões travadas. A atualização é uma tarefa própria, com os testes |
| Limite do Windows não é isolamento completo | A tela diz que ferramenta importada roda com as permissões da pessoa, e mostra o código antes |
| Importação incompleta frustrar | Dizer a parte entendida antes de criar, com o motivo do resto |

## O que mudou ao construir

- **Modelos que ficam na Arqueia:** o código gerado os chama por HTTP, e não por MCP. São poucas linhas, iguais nos doze frameworks.
- **Passos de Rodar aqui:** vêm da ponte por onde passam as chamadas ao LLM e às ferramentas, e não dos eventos de cada framework.
- **YAML:** é lido com o PyYAML, no modo seguro, dentro do processo sem rede.
