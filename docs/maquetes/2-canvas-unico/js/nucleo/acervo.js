/* Textos e pedidos FICTÍCIOS dos exemplos, todos gerados aqui. */
(() => {
  const T = ARQ.T;
  /* O cuidado depende do produto, e o recado, da situação: relações que o modelo precisa buscar longe. */
  const PRODUTOS = { queijo: "refrigerado", vidro: "embalado", flores: "com água", livros: "protegido", bolo: "na caixa", tinta: "bem fechado" };
  const CLIENTES = ["Norte", "Sul", "Leste", "Oeste", "Central", "Litoral"];
  const comeco = (situacao, cliente, produto) => `Situação: ${situacao}. Cliente: ${cliente}. Produto: ${produto}. Mensagem:`;
  function avisos() {
    const r = T.sorteador(11), um = (l) => l[r.ate(l.length)], l = [];
    for (let i = 0; i < 620; i++) {
      const c = um(CLIENTES), p = um(Object.keys(PRODUTOS)), s = um(["atraso", "prazo"]);
      l.push(`${comeco(s, c, p)} Olá, ${c}. ${s === "atraso" ? um([`O pedido de ${p} vai atrasar.`, `Seu pedido de ${p} vai atrasar.`]) : um([`O pedido de ${p} chega hoje.`, `Seu pedido de ${p} chega hoje.`])} Vai ${PRODUTOS[p]}. ${s === "atraso" ? um(["Pedimos desculpas.", "Desculpe o transtorno."]) : um(["Boa entrega!", "Até logo!"])}`);
    }
    return l.join("\n");
  }
  ARQ.acervos = {
    avisos: { nome: "Avisos de entrega", conta: "620 avisos", texto: avisos, inicio: comeco("atraso", "Norte", "queijo"), demo: "Produto: queijo. Mensagem: Olá, Norte. O pedido de", trocas: [["atraso", "prazo"], CLIENTES, Object.keys(PRODUTOS)] },
    historias: { nome: "Historinhas", conta: "620 historinhas", texto: () => ARQ.slm.historias(), inicio: "Bia tem um coelho. O coelho gosta de", demo: "Bia tem um coelho. O coelho gosta de", trocas: [["coelho", "gato", "cachorro", "passarinho", "macaco", "cavalo"], ["Bia", "Ana", "Caio", "Davi", "Eva", "Iara", "Leo", "Nina"]] },
  };
  ARQ.comecoDeAviso = comeco;

  /* Os pedidos de hoje, com o tempo que cada entrega ocupa. */
  const P = (id, cliente, produto, km, itens) => ({ id, cliente, produto, km, itens, min: Math.round((20 + km * 1.1 + itens * 3) / 5) * 5 });
  ARQ.HOJE = [P(1001, "Sul", "livros", 12, 4), P(1002, "Norte", "queijo", 40, 5), P(1003, "Leste", "flores", 78, 9), P(1004, "Oeste", "tinta", 22, 10), P(1005, "Central", "bolo", 8, 2), P(1006, "Litoral", "vidro", 66, 3), P(1007, "Norte", "livros", 35, 9), P(1008, "Sul", "queijo", 54, 6)];
})();
/* Conferência de um aviso: cliente, produto, cuidado e situação precisam bater com o pedido. */
(() => {
  const CUIDADO = { queijo: "refrigerado", vidro: "embalado", flores: "com água", livros: "protegido", bolo: "na caixa", tinta: "bem fechado" }, CLIENTES = ["Norte", "Sul", "Leste", "Oeste", "Central", "Litoral"];
  ARQ.confereAviso = (texto, situacao, cliente, produto) => texto.includes(`Olá, ${cliente}.`) && texto.includes(`pedido de ${produto} `) && texto.includes(`Vai ${CUIDADO[produto]}.`) && texto.includes(situacao === "atraso" ? "vai atrasar" : "chega hoje");
  /* 24 situações diferentes, sempre as mesmas, para comparar versões. */
  ARQ.casosDeAviso = () => Object.keys(CUIDADO).flatMap((p, i) => [0, 1, 2, 3].map((k) => [k % 2 ? "atraso" : "prazo", CLIENTES[(i + k) % 6], p]));
})();
