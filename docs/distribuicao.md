# Distribuição e assinatura no Windows

Status: **proposta** · 2026-12-19 · Requisitos na [spec 001](../specs/001-fundacao-arqueia/spec.md), seção H

## Formatos

| | Instalável | Portátil |
|---|---|---|
| Arquivo | `Arqueia-<versão>-setup.exe` | `Arqueia-<versão>-portable.zip` |
| Administrador | Não exige | Não exige |
| Dados e configurações | Pasta de dados do usuário | Dentro da própria pasta |
| Altera o Windows | Menu Iniciar, desinstalação e, se aceito, associação de arquivo | Nada |
| Segredos | Cofre do Windows | Cofre do Windows: **não acompanham a pasta** para outro computador |

## O problema da assinatura

Sem assinatura reconhecida, o Windows pode mostrar "Editor desconhecido" ao abrir o programa. A assinatura identifica quem publicou e acusa alterações. Ela **não** elimina o aviso de imediato: downloads diretos também dependem de reputação, construída com o uso.

## Opções para um desenvolvedor no Brasil

| Opção | Custo | Situação |
|---|---|---|
| [SignPath Foundation](https://signpath.org/terms) | Grátis para código aberto | Exige candidatura, compilação automatizada a partir do repositório, autenticação em dois fatores e nenhum componente proprietário. O editor exibido é **SignPath Foundation** |
| [Microsoft Store, pacote MSIX](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) | Cadastro individual indicado como grátis no fluxo novo | A Microsoft assina o pacote. É um terceiro formato e não assina o instalador nem o portátil. Compatibilidade com processos e extensões a testar |
| Certificado OV comercial | Fontes citam de US$ 150 a 510 por ano | Mostra o nome do titular. Exige validação e proteção da chave |
| [Azure Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) | Cerca de US$ 10 por mês | **Não disponível**: pessoas físicas só nos EUA e Canadá |
| Certificado próprio | Grátis | Não serve ao público: o Windows não confia nele |

Custos e regras mudam: conferir na fonte antes de contratar ou se candidatar.

## Recomendação

1. **Desde o início:** compilação automatizada e reproduzível na medida do possível, só com componentes de licença aberta, para cumprir as exigências da SignPath.
2. **Primeiras versões de teste:** sem assinatura, identificadas como tal, com SHA-256 publicado e instruções honestas sobre o aviso.
3. **Assim que o projeto for elegível:** candidatura à SignPath. Há relatos de que é preciso já ter uma versão publicada.
4. **Em paralelo:** avaliar a Microsoft Store como canal adicional.
5. **Alternativa:** certificado OV, se a candidatura for recusada ou se for essencial exibir o próprio nome.

**Atenção na escolha de tecnologia:** bibliotecas de cálculo para CPU podem trazer componentes proprietários. A licença de tudo o que vai no pacote entra como critério no `plan.md`.

A chave de assinatura nunca fica no repositório nem em arquivo no computador de desenvolvimento.
