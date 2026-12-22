# Plano 003: Arqueia 0.1

## Escolhas técnicas

| Tema | Escolha | Por quê |
|---|---|---|
| Linguagem do motor | Python 3.14, com `uv` | Mesmo caminho já provado no Desata |
| Redes de texto | NumPy, com ida e volta escritas por nós | Pacote pequeno, sem componente proprietário, e toda conta fica disponível para mostrar. Medido: 588 GFLOPS em float32 num Ryzen 7 8700G |
| Tabela | scikit-learn treina, formato próprio guarda e prevê | Treino confiável. Sem `pickle`, abrir modelo nunca executa código |
| Pesquisa operacional | SciPy, que inclui o HiGHS (MIT) | Ótimo comprovado, sem dependência nova |
| Servidor | FastAPI em 127.0.0.1, com chave por sessão | Interface e motor separados |
| Janela | pywebview com WebView2 | Já vem no Windows 11 |
| Interface | Módulos JS nativos, sem framework nem compilação | Menos dependências. MathML desenha as fórmulas sem biblioteca |
| Pacotes | PyInstaller em pasta e Inno Setup | Mesmo do Desata |

**Descartados:** PyTorch (pacote várias vezes maior e com MKL, que tem licença proprietária) e manter o motor da maquete em JS (lento para modelos maiores).

## Módulos

`dominio` (blocos, grafo, conferência) ← `familias` (texto, tabela, serie, midia) ← `execucao`, `decisao`, `agente` ← `servico` ← `api` ← `janela`. `armazenamento` só conhece `dominio`. Um teste impede importação na direção contrária e arquivo acima de 800 linhas.

## Portões

**Segurança**
- Servidor só em 127.0.0.1, com cookie de sessão, conferência de Host e Origin e CSP sem código externo.
- Modelos em JSON e NPZ com `allow_pickle=False`, conferidos por SHA-256.
- Importação: caminhos confinados, limites de quantidade, tamanho e expansão.
- MCP: comando exibido por inteiro e aprovado por resumo criptográfico neste computador. Um projeto importado não traz aprovações.
- Texto de ferramentas e agentes é dado. A decisão de permitir é sempre da pessoa.
- Rede: só Ollama local, MCP e A2A configurados pela pessoa.

**Desempenho**
- Treino de texto em processo próprio, com um núcleo livre para a interface.
- Tabelas grandes: estudo limitado a 50 mil linhas, com aviso. Recalcular ao vivo só quando o último cálculo levou menos de 1,5 s.

**Experiência**
- Todo estado vazio diz o próximo passo. Todo erro diz como corrigir.
- Um só lugar para ver por dentro: **Explorar**, com **Ver** e **Conta**.

**Modularização**
- O catálogo de blocos é declarado uma vez, no motor, e a interface o lê.
- Um método de tabela novo é um registro com treino, previsão e visão.
