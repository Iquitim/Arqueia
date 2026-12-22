/* Espaço Conhecimento do agente: memória editável e grafo de relações FICTÍCIO. */
(() => {
  const { $, $$, esc, ic } = ARQ;
  const st = { aba: "memoria", pergunta: 0, apagada: null };
  const NOS = {
    pedido: ["Pedido 1002", 150, 120, "entrada"], cliente: ["Cliente Norte", 400, 70, "representacao"], itens: ["5 itens", 100, 300, "saida"],
    rota: ["Rota de 40 km", 620, 150, "processamento"], agenda: ["Reagendado", 340, 235, "saida"], outro: ["Pedido 0987", 600, 330, "entrada"], transp: ["Transportadora", 400, 385, "processamento"],
  };
  const FIOS = [["pedido", "cliente", "é do"], ["pedido", "itens", "tem"], ["cliente", "rota", "recebe pela"], ["pedido", "agenda", "foi"], ["agenda", "transp", "avisado pela"], ["outro", "transp", "entregue pela"], ["outro", "rota", "usou a"]];
  const PERGUNTAS = [
    ["Qual é a distância do pedido 1002?", ["pedido", "cliente", "rota"], "O pedido é do Cliente Norte, que recebe pela rota de 40 km."],
    ["Quem avisou do reagendamento?", ["pedido", "agenda", "transp"], "O pedido foi reagendado, e o aviso veio da Transportadora."],
    ["O que os dois pedidos têm em comum?", ["pedido", "cliente", "rota", "outro"], "Os dois usam a mesma rota de 40 km."],
  ];
  const ag = () => ARQ.agenteAtual();

  function memoria(el) {
    const ms = ag().memorias;
    const linha = (m, i) => `<div class="lembranca"><div class="campo"><label for="mem-${i}"><span>${esc(m.tipo)}</span><small>${esc(m.origem)}</small></label><input type="text" id="mem-${i}" data-mem="${i}" maxlength="120" value="${esc(m.texto)}"></div><button class="botao" data-apagar="${i}" aria-label="Apagar: ${esc(m.texto)}">Apagar</button></div>`;
    el.innerHTML = `<div class="duplo"><div class="cartao pilha"><div class="linha entre"><h2>O que ele lembra</h2><span class="selo">só neste computador</span></div>
      ${ms.map(linha).join("") || `<p class="sec">Nenhuma lembrança guardada.</p>`}
      ${st.apagada ? `<div class="explica"><div class="linha entre"><span>Lembrança apagada.</span><button class="botao" data-desfazer>Desfazer</button></div></div>` : ""}</div>
      <div class="explica"><b>Como ele usa</b><span>Antes de responder, o agente procura lembranças ligadas ao pedido. Mude ou apague a preferência e execute de novo: o passo da memória muda.</span></div></div>`;
    $$("[data-mem]", el).forEach((c) => { c.oninput = () => { ms[c.dataset.mem].texto = c.value; }; });
    $$("[data-apagar]", el).forEach((b) => { b.onclick = () => { const i = Number(b.dataset.apagar); st.apagada = [ag(), i, ms.splice(i, 1)[0]]; memoria(el); $("[data-desfazer]", el).focus(); }; });
    const volta = $("[data-desfazer]", el);
    if (volta) volta.onclick = () => { const [a, i, m] = st.apagada; a.memorias.splice(i, 0, m); st.apagada = null; memoria(el); };
  }

  function desenho(rota) {
    const passo = (a, b) => rota.findIndex((r, i) => i > 0 && ((rota[i - 1] === a && r === b) || (rota[i - 1] === b && r === a)));
    const linha = (a, b, classe, extra = "") => `<line class="${classe}" ${extra} x1="${NOS[a][1]}" y1="${NOS[a][2]}" x2="${NOS[b][1]}" y2="${NOS[b][2]}"/>`;
    const fios = FIOS.map(([a, b, t]) => {
      const p = passo(a, b), sel = p > 0 ? linha(rota[p - 1], rota[p], "relacao sel", `pathLength="1" style="animation-delay:${(p - 1) * 0.6}s"`) : "";
      return `${linha(a, b, "relacao")}${sel}<text x="${(NOS[a][1] + NOS[b][1]) / 2}" y="${(NOS[a][2] + NOS[b][2]) / 2 + 4}" text-anchor="middle">${t}</text>`;
    }).join("");
    const nos = Object.entries(NOS).map(([id, [n, x, y, cor]]) => {
      const i = rota.indexOf(id);
      return `<g class="entidade${i >= 0 ? " sel" : ""}"><circle cx="${x}" cy="${y}" r="21" style="fill:var(--cat-${cor})"/>${i >= 0 ? `<text class="ordem" x="${x}" y="${y + 5}" text-anchor="middle">${i + 1}</text>` : ""}<text class="nome" x="${x}" y="${y + 40}" text-anchor="middle">${n}</text></g>`;
    }).join("");
    return `<svg class="grafico relacoes" viewBox="20 30 700 410" role="img" aria-label="Caminho: ${rota.map((r) => NOS[r][0]).join(", ")}">${fios}${nos}</svg>`;
  }
  function grafo(el) {
    const [, rota, resposta] = PERGUNTAS[st.pergunta];
    el.innerHTML = `<div class="duplo"><div class="cartao pilha"><div class="linha entre"><h2>Quem se liga a quem</h2><span class="selo estimado">dados fictícios</span></div>${desenho(rota)}</div>
      <div class="pilha"><div class="cartao pilha"><h2>Faça uma pergunta</h2>${PERGUNTAS.map(([t], i) => `<button class="item" data-pergunta="${i}" ${i === st.pergunta ? 'aria-current="true"' : ""}>${t}</button>`).join("")}<p aria-live="polite"><b>Resposta:</b> ${resposta}</p></div>
      ${ARQ.limites("por quais relações o agente passou para chegar à resposta.", "que as relações estejam certas. Um dado errado no grafo leva a uma resposta errada.")}</div></div>`;
    $$("[data-pergunta]", el).forEach((b) => { b.onclick = () => { st.pergunta = Number(b.dataset.pergunta); grafo(el); $(`[data-pergunta="${st.pergunta}"]`, el).focus(); }; });
  }

  ARQ.abrirConhecimento = (aba) => { st.aba = aba; ARQ.ir("conhecimento"); };
  ARQ.vistas.conhecimento = {
    montar(el) {
      if (st.apagada && st.apagada[0] !== ag()) st.apagada = null;
      const cabeca = `<div><h1>O que o agente sabe</h1><p class="sec">Tudo o que ele consulta além dos modelos.</p></div>`;
      if (!ag().relacoes) {
        el.innerHTML = `<div class="miolo pilha" style="height:100%">${cabeca}<div class="cartao pilha vazio"><span style="color:var(--acao)">${ic("memoria")}</span><h2>Ainda sem memória nem grafo</h2><p class="sec">Este agente usa só o modelo. Veja o exemplo Atendimento de entregas para conhecer os dois.</p><button class="botao" data-exemplo-agente>Abrir o exemplo</button></div></div>`;
        $("[data-exemplo-agente]", el).onclick = () => ARQ.abrirAgente("entregas", "conhecimento");
        return;
      }
      el.innerHTML = `<div class="miolo pilha" style="height:100%">${cabeca}${ARQ.abas([["memoria", "Memória"], ["grafo", "Grafo de conhecimento"]], st.aba, "saber")}<div id="saber" class="pilha"></div></div>`;
      $$("[data-saber]", el).forEach((b) => { b.onclick = () => { st.aba = b.dataset.saber; ARQ.atualizar(); }; });
      ({ memoria, grafo })[st.aba]($("#saber", el));
    },
  };
})();
