/* Espaço Dados: abertura "Comece por aqui" e inspeção da fonte. */
(() => {
  const { $, $$, esc, ic, num } = ARQ;
  let aba = "geral", frase = "Às vezes, a vovó contava histórias pra gente no São João.";

  let criar = "modelo";
  const TIPOS = {
    modelo: ["atencao", "Um modelo", "Aprende com dados e faz uma tarefa, como prever, classificar ou escrever.", "Dados → Arquitetura → Laboratório"],
    agente: ["agente", "Um agente", "Usa modelos, memória e ferramentas para resolver pedidos, dentro dos seus limites.", "Montagem → Conhecimento → Execução"],
  };
  const INICIOS = [["arvore", "Com um modelo meu", "Ele vira o especialista do agente"], ["agente", "Do zero", "Canvas vazio, para quem já sabe o que quer"], ["ferramenta", "A partir de uma ferramenta", "Servidor MCP neste computador ou na rede"]];
  const cartao = (dado, icone, nome, frase, selo) => `<button class="escolha" ${dado}><span class="linha entre"><span style="color:var(--acao)">${ic(icone)}</span>${selo ? `<span class="selo">${esc(selo)}</span>` : ""}</span><b>${esc(nome)}</b><span class="sec">${esc(frase)}</span></button>`;
  const secao = (titulo, itens) => `<section class="pilha"><h2>${titulo}</h2><div class="grade">${itens.join("")}</div></section>`;
  const opcoes = {
    modelo: () => secao("Explorar um modelo pronto", Object.entries(ARQ.projetos).map(([id, p]) => cartao(`data-exemplo="${id}"`, p.icone, p.nome, p.frase, p.familia)))
      + secao("Usar meus dados ou um modelo aberto", ARQ.origens.map(([i, t, f], k) => cartao(`data-origem="${k}"`, i, t, f))),
    agente: () => secao("Explorar um agente pronto", Object.entries(ARQ.agentes).map(([id, a]) => {
      const n = a.nos.filter((q) => q.modelo).length;
      return cartao(`data-agente="${id}"`, "agente", a.nome, a.frase, `${n} ${n === 1 ? "modelo próprio" : "modelos próprios"}`);
    })) + secao("Criar um agente", INICIOS.map(([i, t, f], k) => cartao(`data-inicio="${k}"`, i, t, f))),
  };
  function abertura(el) {
    const r = ARQ.estado.recente, nome = r && (r.tipo === "agente" ? ARQ.agentes : ARQ.projetos)[r.id].nome;
    el.innerHTML = `<div class="miolo" style="height:100%"><div class="abertura">
      <div class="boas-vindas"><img src="../../../marca/Arqueia-simbolo.svg" alt=""><div><h1>Comece por aqui</h1><p class="sec">O que você quer criar? Tudo fica neste computador.</p></div></div>
      ${r ? `<div class="cartao linha entre"><div><b>${esc(nome)}</b><p class="sec">Continue de onde parou.</p></div><button class="botao principal" data-continuar>Continuar</button></div>` : ""}
      <div class="tipos">${Object.entries(TIPOS).map(([t, [i, n, f, etapas]]) => `<button class="tipo" data-criar="${t}" aria-pressed="${t === criar}">${ic(i)}<b>${n}</b><span>${f}</span><span class="etapas sec">${etapas}</span></button>`).join("")}</div>
      ${opcoes[criar]()}</div></div>`;
    if (r) $("[data-continuar]", el).onclick = () => (r.tipo === "agente" ? ARQ.abrirAgente(r.id) : ARQ.abrirProjeto(r.id));
    $$("[data-criar]", el).forEach((b) => { b.onclick = () => { criar = b.dataset.criar; ARQ.atualizar(); $(`[data-criar="${criar}"]`, el).focus(); }; });
    $$("[data-exemplo]", el).forEach((b) => { b.onclick = () => ARQ.abrirProjeto(b.dataset.exemplo); });
    $$("[data-agente]", el).forEach((b) => { b.onclick = () => ARQ.abrirAgente(b.dataset.agente); });
    $$("[data-origem]", el).forEach((b) => {
      b.onclick = () => {
        const [, t, f, cria] = ARQ.origens[b.dataset.origem];
        ARQ.dialogo(t, `<p><b>O que você poderá criar:</b> ${esc(cria)}</p><p><b>O que é preciso:</b> ${esc(f)}.</p><p class="sec">Nesta maquete, a importação não funciona. Abra um dos exemplos para continuar.</p>`);
      };
    });
    $$("[data-inicio]", el).forEach((b) => {
      b.onclick = () => (b.dataset.inicio === "0" ? ARQ.criarAgente() : ARQ.dialogo(INICIOS[b.dataset.inicio][1], `<p>Nesta maquete, este começo não funciona. Use um modelo seu ou abra o agente pronto.</p>`));
    });
  }

  /* Corte didático por sílabas aproximadas: não é um tokenizador real. */
  const cortar = (t) => (t.match(/\s?[\p{L}]+|\s?\d|\s?[^\s\p{L}\d]/gu) || []).flatMap((p) => (p.trim().length <= 4 ? [p] : p.match(/\s?.{1,4}(?=.{2,}|$)|.+/gsu) || [p]));
  const codigo = (t) => [...t].reduce((a, c) => (a * 31 + c.codePointAt(0)) % 4093, 7);
  function tokens() {
    const ts = cortar(frase);
    return `<div class="tokens">${ts.map((t) => `<span data-dica="Número ${codigo(t)}${t.startsWith(" ") ? " · começa com espaço" : ""}">${esc(t.replace(/^ /, "·"))}</span>`).join("")}</div>
      <p class="sec" style="margin-top:8px">${num([...frase].length)} caracteres viraram <b>${ts.length} pedaços</b>. O ponto “·” marca um espaço. Passe o mouse para ver o número de cada um.</p>`;
  }

  function corpo(p) {
    if (aba === "tokens") return `<div class="cartao pilha"><h2>Como o modelo vê o seu texto</h2><div class="campo"><label for="frase">Escreva uma frase</label><input id="frase" type="text" value="${esc(frase)}" maxlength="160"></div><div id="cortes">${tokens()}</div><span><span class="selo estimado">corte ilustrativo</span></span></div>`;
    if (aba === "divisao") {
      const tempo = ARQ.estado.projeto === "serie";
      return `<div class="cartao pilha"><h2>O que é para estudar e o que é para a prova</h2><div class="divisao"><i style="width:80%"></i><i style="width:10%"></i><i style="width:10%"></i></div>
        <div class="legenda"><span><i style="background:var(--serie-1)"></i>Treino 80%: o modelo estuda</span><span><i style="background:var(--serie-2)"></i>Validação 10%: acompanha o treino</span><span><i style="background:var(--cat-processamento)"></i>Teste 10%: só na avaliação final</span></div>
        <p>${tempo ? "Os dias ficam em ordem: o teste é sempre o período mais recente." : "Itens repetidos ficam sempre no mesmo grupo, para a prova não vazar para o treino."}</p></div>`;
    }
    return `<div class="grade"><div class="cartao numero"><span class="sec">${esc(p.unidade[0].toUpperCase() + p.unidade.slice(1))}</span><strong>${p.total}</strong></div><div class="cartao numero"><span class="sec">Licença</span><strong>Exemplo fictício</strong></div><div class="cartao numero"><span class="sec">Origem</span><strong>Incluída na maquete</strong></div></div>
      <div class="grade larga"><div class="cartao pilha"><h2>Prévia</h2><div class="rolavel"><table><thead><tr>${p.colunas.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${p.previa.map((l) => `<tr>${l.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div></div>
      <div class="cartao pilha"><h2>Qualidade</h2>${p.qualidade.map(([n, v]) => `<div><div class="linha entre"><span>${esc(n)}</span><span class="mono">${v}%</span></div><div class="progresso"><i style="width:${v}%"></i></div></div>`).join("")}</div></div>`;
  }

  ARQ.vistas.dados = {
    acao: null,
    montar(el) {
      const id = ARQ.estado.projeto;
      if (!id) { abertura(el); return; }
      const p = ARQ.projetos[id];
      if (id !== "slm" && aba === "tokens") aba = "geral";
      el.innerHTML = `<div class="duas"><aside class="lateral pilha"><div class="linha entre"><h2>Seus dados</h2><button class="botao" data-novo>${ic("mais")}Adicionar</button></div>
        <button class="item" aria-current="true"><b>${esc(p.fonte)}</b><small>${p.total} ${esc(p.unidade)}</small><span class="selo bom">✓ pronto</span></button></aside>
        <section class="miolo pilha"><div class="linha entre"><div><h1>${esc(p.fonte)}</h1><p class="sec">Usada em ${esc(p.nome)}</p></div><button class="botao principal" data-seguir>Ir para a Arquitetura</button></div>
        ${ARQ.abas([["geral", "Visão geral"], ...(id === "slm" ? [["tokens", "Tokenização"]] : []), ["divisao", "Treino e teste"]], aba, "aba")}<div class="pilha">${corpo(p)}</div></section></div>`;
      $$("[data-aba]", el).forEach((b) => { b.onclick = () => { aba = b.dataset.aba; ARQ.atualizar(); }; });
      $("[data-seguir]", el).onclick = () => ARQ.ir("arquitetura");
      $("[data-novo]", el).onclick = () => ARQ.fecharProjeto();
      const campo = $("#frase", el);
      if (campo) campo.oninput = () => { frase = campo.value; $("#cortes", el).innerHTML = tokens(); };
    },
  };
})();
