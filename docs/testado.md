# O que foi testado, onde e quando

O que não está aqui como testado não foi testado. O computador das provas é um só: Windows 11, Ryzen 7 8700G, 62 GB de memória, NVIDIA GeForce RTX 5070 e AMD Radeon 780M integrada.

| O quê | Como | Quando | Resultado |
|---|---|---|---|
| Servidor MCP por programa | Biblioteca oficial `mcp` 2.4.0, com `ferramentas/protocolos/provar.py` | 2026-12-22 | Passou |
| Servidor MCP por endereço | O mesmo | 2026-12-22 | Passou |
| Agente A2A, versões 1.0 e 0.3 | Biblioteca oficial `a2a-sdk` 1.4.1, com o mesmo roteiro | 2026-12-22 | Passou |
| MCP e A2A com senha ou identificação | | | Não testado: a Arqueia ainda não guarda senhas |
| Modelos abertos em placa NVIDIA | RTX 5070, por Vulkan | 2026-12-22 | Passou. Granite 3B a 103 tokens por segundo |
| Modelos abertos no processador | Granite 350M | 2026-12-22 | Passou. 186 tokens por segundo, mais que na placa |
| Modelos abertos em placa AMD | Só na integrada, Radeon 780M | 2026-12-22 | Passou. Granite 3B a 23 tokens por segundo |
| Placa AMD dedicada | | | Não testado |
| Placa Intel | | | Não testado |
| Computador com 8 GB de memória | Só imitado, com limite de memória no processo | 2026-12-22 | Não vale como teste |
| Projetos gerados nos 12 frameworks | `testar.py` de 8 equipes em cada um, com as versões travadas | 2026-12-22 | Passou: 96 de 96 |
| Telemetria dos 12 frameworks | Uma conversa em cada um, com todo endereço procurado anotado | 2026-12-22 | Passou: nenhum procurou endereço de fora |
| Conversa real nos frameworks | Granite 4.2 8B, com as equipes dos exemplos | 2026-12-22 | Passou em sequência e supervisor. No grafo, um LLM pequeno às vezes responde mal, e todos terminam |
| Agent Spec | Biblioteca oficial `pyagentspec` 26.3.1, com 8 equipes | 2026-12-22 | Passou. O arquivo é aceito; não foi rodado em outro programa |
| Ler projetos de outras pessoas | Exemplos públicos dos 12 frameworks, cerca de 3.000 arquivos, só lidos | 2026-12-22 | Nenhuma parada. O que não tem bloco igual vem como código, desligado |
| Ollama | 0.40.25, com o Granite 4.2 3B como núcleo de um agente e nas equipes geradas em LangGraph e CrewAI | 2026-12-22 | Passou, depois de três correções: limite de tamanho por resposta, raciocínio desligado e mais contexto quando o pedido não cabe. Um modelo deste tamanho ainda inventa em parte das equipes |
| Instalador | Neste computador: instalar a 0.2.2, atualizar para a 0.2.3, conferir, abrir um `.arqueia` pela associação e desinstalar | 2026-12-22 | Passou. A desinstalação tira o programa e a associação, e os dados continuam |
| Instalador e portátil em outro computador | | | Não testado |

Usa uma placa ou um computador que falta aqui? Em Catálogo, Modelos, o botão **Relatório** monta um texto que você pode ler, completar e copiar. Nada é enviado.
