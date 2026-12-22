/* Projetos de agente: componentes, exemplo, roteiro e ponte com os modelos. Tudo FICTÍCIO. */
(() => {
  const { $, $$, esc, ic } = ARQ;
  const T = (nome, cat, icone, rotulo, como, extra) => ({ nome, cat, icone, rotulo, como, entra: "msg", sai: "msg", ...extra });
  ARQ.tiposAgente = {
    pedido: T("Pedido", "entrada", "pessoa", "", "O que a pessoa escreveu.", { entra: null }),
    condutor: T("Modelo condutor", "processamento", "modelo", "pergunta", "Decide o próximo passo. Os limites impedem que ele repita sem parar."),
    memoria: T("Memória", "representacao", "memoria", "lembrar", "Guarda o que pode ajudar depois. Você pode ler, corrigir e apagar tudo."),
    grafo: T("Grafo de conhecimento", "representacao", "grafo", "consultar", "Liga pessoas, pedidos e entregas para responder perguntas que dependem de relações."),
    especialista: T("Especialista", "processamento", "arvore", "prever", "Um modelo pequeno, feito na Arqueia, que cuida de uma tarefa só."),
    mcp: T("Ferramenta MCP", "entrada", "ferramenta", "ler", "Uma ação fora do modelo. Só acontece com a permissão que você der."),
    a2a: T("Agente A2A", "entrada", "agente", "enviar", "Outro agente que recebe uma parte do trabalho. A resposta é tratada como informação, nunca como ordem."),
    resposta: T("Resposta", "saida", "texto", "responder", "O que volta para a pessoa, com as fontes usadas.", { final: true }),
  };
  const no = (id, tipo, x, y, nome, r, extra) => ({ id, tipo, x, y, nome, r, ...extra });
  const estrela = (ids) => [["p", "c"], ...ids.map((i) => ["c", i])].map(([de, para]) => ({ de, para }));
  ARQ.agentes = {
    entregas: {
      nome: "Atendimento de entregas", frase: "Responde sobre pedidos usando memória, agenda e um modelo treinado aqui.", limite: 8, regra: "perguntar",
      pergunta: "O pedido 1002 vai atrasar?",
      memorias: [{ texto: "Prefere respostas curtas", tipo: "Preferência", origem: "Conversa de 02/03" }, { texto: "Cliente Norte recebe pela manhã", tipo: "Fato", origem: "Conversa de 05/03" }],
      relacoes: true,
      nos: [
        no("p", "pedido", 0, 190, "Pedido", "“O pedido 1002 vai atrasar?”"), no("c", "condutor", 300, 190, "Modelo condutor"),
        no("m", "memoria", 640, 0, "Memória"), no("k", "grafo", 640, 110, "Grafo de conhecimento", "pedidos e clientes"),
        no("e", "especialista", 640, 220, "Risco de atraso", "feito na Arqueia · v3", { modelo: "tabular" }),
        no("f", "mcp", 640, 330, "Agenda de entregas", "MCP · só leitura"), no("a", "a2a", 640, 440, "Transportadora"), no("r", "resposta", 300, 400, "Resposta", "com fontes"),
      ],
      ligacoes: estrela(["m", "k", "e", "f", "a", "r"]),
    },
  };
  const ag = () => ARQ.agentes[ARQ.estado.agente];
  ARQ.agenteAtual = ag;
  ARQ.resumoAgente = (q) => {
    const n = ag().memorias.length;
    if (q.tipo === "condutor") return `modelo aberto · até ${ag().limite} passos`;
    if (q.tipo === "memoria") return `${n} ${n === 1 ? "lembrança" : "lembranças"}`;
    if (q.tipo === "a2a") return ag().regra === "nunca" ? "A2A · bloqueado" : "A2A · pede confirmação";
    return q.r;
  };

  /* O roteiro reage ao que a pessoa muda na Montagem e no Conhecimento. */
  const RETORNO = { slm: "Devolveu uma continuação de texto.", tabular: "Devolveu a chance de atraso.", serie: "Previsão para amanhã: 248 unidades." };
  ARQ.roteiro = () => {
    const a = ag(), extras = a.nos.filter((q) => q.modelo && q.id !== "e").map((q) => ({ no: q.id, titulo: `Chamou ${q.nome}`, texto: RETORNO[q.modelo] }));
    if (!a.relacoes) return [{ no: "p", titulo: "Recebeu o pedido", texto: `“${a.pergunta}”` }, { no: "c", titulo: "Planejou", texto: "Há um especialista para esta tarefa." }, ...extras, { no: "r", titulo: "Respondeu", texto: "Entregou o resultado e disse qual modelo usou." }];
    const bloqueado = a.regra === "nunca", curta = a.memorias.find((m) => m.tipo === "Preferência");
    return [
      { no: "p", titulo: "Recebeu o pedido", texto: `“${a.pergunta}”` },
      { no: "c", titulo: "Planejou", texto: "Precisa dos dados do pedido e de uma previsão." },
      { no: "m", titulo: "Consultou a memória", texto: curta ? `Lembrou: “${curta.texto}”.` : "Não encontrou nenhuma preferência guardada." },
      { no: "k", titulo: "Consultou o grafo", texto: "Pedido 1002 → cliente Norte → 40 km, 5 itens." },
      { no: "e", titulo: "Chamou o especialista", texto: "Previsão: no prazo. A agenda, a seguir, indica o contrário.", falha: true },
      { no: "f", titulo: "Leu a agenda", texto: "Entrega já reagendada para o dia seguinte." },
      ...extras,
      { no: "a", titulo: "Quis consultar a transportadora", texto: bloqueado ? "Bloqueado pela sua regra. Nada foi enviado." : "Aguardando a sua permissão.", pede: !bloqueado },
      { no: "r", titulo: "Respondeu", texto: "“O pedido 1002 deve atrasar um dia, segundo a agenda.” O especialista discordou." },
    ];
  };

  /* Ponte: do modelo para o agente. */
  let novos = 0;
  const PERGUNTA = { slm: "Continue a história da menina e da semente.", tabular: "Um pedido de 70 km e 5 itens atrasa?", serie: "Quanto vamos vender amanhã?" };
  function criar(modelo) {
    const p = ARQ.projetos[modelo], id = `novo${++novos}`;
    ARQ.agentes[id] = {
      nome: `Agente de ${p.nome}`, frase: `Criado a partir do modelo ${p.nome}.`, limite: 8, regra: "perguntar", memorias: [], relacoes: false, pergunta: PERGUNTA[modelo],
      nos: [no("p", "pedido", 0, 120, "Pedido", "exemplo"), no("c", "condutor", 300, 120, "Modelo condutor"), no("x1", "especialista", 640, 120, p.nome, "feito na Arqueia · v3", { modelo, icone: p.icone }), no("r", "resposta", 640, 270, "Resposta", "com fontes")],
      ligacoes: estrela(["x1", "r"]),
    };
    ARQ.abrirAgente(id, "montagem", "x1");
    ARQ.recado("Agente criado com o seu modelo como especialista.");
  }
  function incluir(id, modelo) {
    const a = ARQ.agentes[id], p = ARQ.projetos[modelo], ja = a.nos.find((q) => q.modelo === modelo);
    let alvo = ja && ja.id;
    if (!ja) {
      alvo = `x${a.nos.length}`;
      a.nos.push(no(alvo, "especialista", 640, Math.max(...a.nos.map((q) => q.y)) + 110, p.nome, "feito na Arqueia · v3", { modelo, icone: p.icone }));
      a.ligacoes.push({ de: "c", para: alvo });
      a.limite = Math.min(12, a.limite + 1);
    }
    ARQ.abrirAgente(id, "montagem", alvo);
    ARQ.recado(ja ? "Este modelo já participa deste agente." : `${p.nome} agora é um especialista deste agente.`);
  }
  const opcao = (dado, icone, titulo, sub) => `<button class="item linha" ${dado}>${ic(icone)}<span><b>${esc(titulo)}</b><small>${esc(sub)}</small></span></button>`;
  ARQ.criarAgente = () => ARQ.dialogo("Qual modelo será o especialista?", `<p>O agente começa pequeno: um condutor que chama o seu modelo. Depois, você acrescenta o resto.</p>${Object.entries(ARQ.projetos).map(([i, p]) => opcao(`data-modelo="${i}"`, p.icone, p.nome, p.familia)).join("")}`, (d) => {
    $$("[data-modelo]", d).forEach((b) => { b.onclick = () => { d.close(); criar(b.dataset.modelo); }; });
  });
  ARQ.usarEmAgente = () => {
    const modelo = ARQ.estado.projeto, usa = (a) => a.nos.some((q) => q.modelo === modelo);
    ARQ.dialogo("Usar em um agente", `<p><b>${esc(ARQ.projetos[modelo].nome)}</b> entra como especialista, na versão aprovada (v3).</p>${Object.entries(ARQ.agentes).map(([i, a]) => opcao(`data-agente="${i}"`, "agente", a.nome, usa(a) ? "já usa este modelo" : "acrescentar a este agente")).join("")}${opcao('data-agente=""', "mais", "Novo agente", "começa só com este modelo")}`, (d) => {
      $$("[data-agente]", d).forEach((b) => { b.onclick = () => { d.close(); if (b.dataset.agente) incluir(b.dataset.agente, modelo); else criar(modelo); }; });
    });
  };

  /* Ponte: do agente para o modelo, no caso exato, com caminho de volta. */
  ARQ.investigar = (idNo) => {
    const a = ag(), q = a.nos.find((n) => n.id === idNo), { agente, espaco } = ARQ.estado, falha = idNo === "e" && espaco === "execucao";
    ARQ.abrirProjeto(q.modelo, true);
    if (falha) ARQ.casoArvore({ km: 40, itens: 5 });
    ARQ.estado.origem = falha
      ? { agente, espaco, titulo: "Pedido 1002: o modelo disse “no prazo”, mas a entrega foi adiada", texto: "Ele só olha distância e itens. Não tem como saber de um reagendamento. O que tentar: incluir essa informação nos dados." }
      : { agente, espaco, titulo: `Modelo usado em ${a.nome}`, texto: "Mudanças aqui só chegam ao agente quando você aprovar uma nova versão." };
    ARQ.abrirLaboratorio("raiox");
  };
  ARQ.faixaOrigem = () => {
    const o = ARQ.estado.origem;
    return o ? `<div class="origem"><span>${ic("agente")}</span><div><b>${esc(o.titulo)}</b><p>${esc(o.texto)}</p></div><button class="botao" data-voltar>Voltar ao agente</button></div>` : "";
  };
  ARQ.ligarOrigem = (el) => {
    const b = $("[data-voltar]", el), o = ARQ.estado.origem;
    if (b) b.onclick = () => ARQ.abrirAgente(o.agente, o.espaco);
  };
})();
