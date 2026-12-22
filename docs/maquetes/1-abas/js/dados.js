/* Dados FICTÍCIOS da maquete. Nada aqui foi medido ou produzido por um modelo. */
window.ARQ = { estado: {}, vistas: {} };

ARQ.categorias = {
  entrada: "Entrada", representacao: "Representação", processamento: "Aprendizado", saida: "Saída",
};

ARQ.icones = {
  texto: "M5 4h14M5 9h14M5 14h9M5 19h6", token: "M4 7h6v10H4zM14 7h6v4h-6zM14 14h6v3h-6z",
  emb: "M4 18 9 8l4 6 3-5 4 9", atencao: "M5 6h.01M5 12h.01M5 18h.01M19 12h.01M7 6l10 5M7 12h10M7 18l10-5",
  recorrente: "M17 4l3 3-3 3M20 7H9a5 5 0 0 0 0 10h7", norm: "M4 12h16M7 7l-3 5 3 5M17 7l3 5-3 5",
  saida: "M5 19V11M12 19V5M19 19v-5", tabela: "M4 5h16v14H4zM4 10h16M10 5v14",
  arvore: "M12 4v5M12 9l-6 5M12 9l6 5M6 14v5M18 14v5", serie: "M3 15l4-6 4 4 4-8 6 9",
  lebre: "M4 17c4 0 4-9 8-9s4 5 8 5M12 8V4M12 20v-4", filtro: "M4 5h16l-6 8v6l-4-2v-4z",
  pessoa: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M4 21c1-5 4-7 8-7s7 2 8 7", modelo: "M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4",
  memoria: "M5 6c0-3 14-3 14 0v12c0 3-14 3-14 0zM5 6c0 3 14 3 14 0M5 12c0 3 14 3 14 0", grafo: "M6 6h.01M18 8h.01M9 18h.01M7 7l10 1M7 8l2 9M17 9l-7 8",
  ferramenta: "M14 6a4 4 0 0 0 5 5l-9 9-4-4 9-9zM14 6l3-2", agente: "M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6M17 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6M10 10l5 4",
  lupa: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M16 16l5 5", tema: "M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10", ajuda: "M9 9a3 3 0 1 1 4 3c-1 .6-1 1-1 2M12 18h.01",
  tocar: "M7 4l12 8-12 8z", pausa: "M8 5v14M16 5v14", parar: "M6 6h12v12H6z", desfazer: "M8 5L4 9l4 4M4 9h10a5 5 0 0 1 0 10h-3",
  refazer: "M16 5l4 4-4 4M20 9H10a5 5 0 0 0 0 10h3", mais: "M12 5v14M5 12h14", menos: "M5 12h14", ajustar: "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
  lista: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01", foco: "M8 3H3v5M16 3h5v5M21 16v5h-5M3 16v5h5",
};

const P = (chave, nome, min, max, passo, ajuda, avancado) => ({ chave, nome, min, max, passo, ajuda, avancado });
ARQ.tipos = {
  texto: { nome: "Textos", cat: "entrada", sai: "texto", params: {}, campos: [], como: "Traz os textos de treino. Os textos de avaliação ficam guardados à parte, para o modelo nunca estudar a prova." },
  token: { nome: "Tokenizador", cat: "representacao", entra: "texto", sai: "ids", params: { vocab: 4096 }, campos: [P("vocab", "Tamanho do vocabulário", 1024, 16384, 1024, "Mais pedaços conhecidos encurtam o texto, mas aumentam o modelo.")], como: "Corta o texto em pedaços e dá um número a cada um. “Casinha” pode virar “cas” + “inha”." },
  emb: { nome: "Embedding", cat: "representacao", entra: "ids", sai: "vetor", params: { d: 160 }, campos: [P("d", "Números por pedaço", 64, 512, 32, "Quanto cada pedaço de texto pode carregar de significado.")], como: "Troca cada número por uma lista de valores que o modelo ajusta enquanto aprende. Pedaços usados de modo parecido tendem a ficar próximos." },
  atencao: { nome: "Atenção", cat: "processamento", entra: "vetor", sai: "vetor", params: { d: 160, cabecas: 4, repetir: 2, expansao: 4 }, campos: [P("repetir", "Camadas", 1, 8, 1, "Mais camadas permitem relações mais elaboradas e custam mais tempo."), P("d", "Números por pedaço", 64, 512, 32, "Precisa ser igual ao do bloco anterior."), P("cabecas", "Cabeças de atenção", 1, 16, 1, "Quantas relações diferentes observar ao mesmo tempo.", true), P("expansao", "Expansão interna", 1, 8, 1, "Tamanho da rede interna em relação à entrada.", true)], como: "Em cada pedaço, o modelo pesa quais pedaços anteriores ajudam a prever o próximo." },
  recorrente: { nome: "Recorrência", cat: "processamento", entra: "vetor", sai: "vetor", params: { d: 160, repetir: 1 }, campos: [P("repetir", "Camadas", 1, 8, 1, "Cada camada lê o texto em ordem."), P("d", "Números por pedaço", 64, 512, 32, "Precisa ser igual ao do bloco anterior.")], como: "Lê um pedaço por vez e leva adiante um resumo do que já leu. Gasta pouca memória, mas pode esquecer o começo." },
  norm: { nome: "Normalização", cat: "processamento", entra: "vetor", sai: "vetor", params: {}, campos: [], como: "Mantém os valores numa faixa estável, para o treino não disparar nem travar." },
  saida: { nome: "Próximo pedaço", cat: "saida", entra: "vetor", final: true, params: {}, campos: [], como: "Dá uma probabilidade a cada pedaço do vocabulário ser o próximo." },
  tabela: { nome: "Tabela", cat: "entrada", sai: "tabela", params: {}, campos: [], como: "Cada linha é um caso, e cada coluna, uma característica." },
  preparo: { nome: "Seleção de variáveis", cat: "representacao", entra: "tabela", sai: "tabela", params: { colunas: 2 }, campos: [P("colunas", "Colunas usadas", 1, 8, 1, "Menos colunas deixam o modelo mais fácil de explicar.")], como: "Escolhe quais características o modelo pode olhar." },
  arvore: { nome: "Árvore de decisão", cat: "processamento", entra: "tabela", sai: "previsao", params: { profundidade: 3 }, campos: [P("profundidade", "Perguntas em sequência", 1, 6, 1, "Mais perguntas captam detalhes, mas podem decorar os dados.")], como: "Aprende uma sequência de perguntas de sim ou não. Dá para ler o caminho de cada decisão." },
  serie: { nome: "Série temporal", cat: "entrada", sai: "serie", params: {}, campos: [], como: "Valores em ordem no tempo. A avaliação usa sempre o futuro em relação ao treino." },
  lebre: { nome: "LEBRE", cat: "processamento", entra: "serie", sai: "previsao", params: { alfa: 5 }, campos: [P("alfa", "Rigor da evidência (%)", 1, 10, 1, "Valores menores exigem evidência mais forte para mudar a estrutura. Controle ilustrativo.")], como: "Prevê um passo à frente e só muda a própria estrutura quando a evidência acumulada justifica." },
  avaliar: { nome: "Avaliação", cat: "saida", entra: "previsao", final: true, params: {}, campos: [], como: "Compara as previsões com casos que o modelo nunca viu e com uma referência simples." },
};

const no = (id, tipo, x, y, params, nome) => ({ id, tipo, x, y, nome, params: { ...ARQ.tipos[tipo].params, ...params } });
const fios = (...ids) => ids.slice(1).map((para, i) => ({ de: ids[i], para }));
ARQ.projetos = {
  slm: {
    nome: "Contos curtos", familia: "SLM do zero", icone: "atencao", frase: "Um pequeno modelo que aprende a continuar histórias.",
    fonte: "contos_curtos.jsonl", unidade: "textos", total: "12.400", qualidade: [["Textos sem problema", 97], ["Únicos", 94], ["Em português", 99]],
    previa: [["1", "A menina guardou a semente no bolso e foi até o rio."], ["2", "Seu João abriu a padaria antes de o sol nascer."], ["3", "O cachorro latiu duas vezes, mas ninguém acordou."]], colunas: ["#", "texto"],
    nos: [no("n1", "texto", 0, 40), no("n2", "token", 270, 40), no("n3", "emb", 540, 40), no("n4", "atencao", 810, 40), no("n5", "atencao", 0, 230), no("n6", "norm", 270, 230), no("n7", "saida", 540, 230)],
    ligacoes: fios("n1", "n2", "n3", "n4", "n5", "n6", "n7"),
    metrica: "Erro ao prever o próximo pedaço", inicio: 8.2, fim: 2.45, ref: 3.3, refNome: "N-gramas",
  },
  tabular: {
    nome: "Risco de atraso", familia: "IA clássica · árvore", icone: "arvore", frase: "Uma árvore que explica por que um pedido pode atrasar.",
    fonte: "pedidos.csv", unidade: "pedidos", total: "8.000", qualidade: [["Preenchidos", 98], ["Únicos", 100], ["Na faixa esperada", 95]],
    previa: [["1001", "12", "4", "não"], ["1002", "40", "5", "sim"], ["1003", "40", "2", "não"]], colunas: ["pedido", "distância (km)", "itens", "atrasou"],
    nos: [no("n1", "tabela", 0, 120), no("n2", "preparo", 270, 120), no("n3", "arvore", 540, 120), no("n4", "avaliar", 810, 120)],
    ligacoes: fios("n1", "n2", "n3", "n4"),
    metrica: "Erro de classificação (%)", inicio: 42, fim: 13, ref: 24, refNome: "Dizer sempre não",
  },
  serie: {
    nome: "Demanda diária", familia: "Séries temporais · LEBRE", icone: "serie", frase: "Uma previsão que se adapta quando o padrão muda.",
    fonte: "demanda.csv", unidade: "dias", total: "1.095", qualidade: [["Dias presentes", 99], ["Sem repetição", 100], ["Na faixa esperada", 97]],
    previa: [["01/03/2026", "214"], ["02/03/2026", "230"], ["03/03/2026", "198"]], colunas: ["dia", "demanda"],
    nos: [no("n1", "serie", 0, 120), no("n2", "lebre", 290, 120), no("n3", "avaliar", 580, 120)],
    ligacoes: fios("n1", "n2", "n3"),
    metrica: "Erro médio da previsão", inicio: 31, fim: 11, ref: 16, refNome: "Repetir ontem",
  },
};

ARQ.origens = [
  ["texto", "Textos", "TXT, JSONL, CSV ou Parquet", "Gerar, classificar ou extrair informação de textos."],
  ["tabela", "Tabela", "CSV ou Parquet", "Prever uma categoria ou um número, ou agrupar casos."],
  ["serie", "Série temporal", "Valores com data", "Prever os próximos períodos, inclusive com a LEBRE."],
  ["grafo", "Grafo", "Nós e ligações", "Classificar nós ou prever novas ligações com uma GNN."],
  ["filtro", "Pacote do Desata", "Dados já preparados", "Qualquer família, mantendo a origem dos dados."],
  ["modelo", "Modelo aberto", "Arquivo local ou Ollama", "Olhar por dentro, ajustar e comparar um modelo pronto."],
];
