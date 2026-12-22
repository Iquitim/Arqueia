/* Painel de baixo: conversa com o agente, treino ao vivo e versões. */
(() => {
  const { $, $$, esc, ic, num, P } = ARQ, T = ARQ.treinos;
  const F = ARQ.fluxo, st = { aba: "resultado", aberta: false, exec: false, falas: [], ocupado: false, cap: null };
  const ABAS = [["resultado", "Resultado"], ["conversa", "Conversa"], ["treino", "Treino"], ["versoes", "Versões"]];
  let el;
  const espera = (ms) => new Promise((r) => setTimeout(r, ARQ.semMovimento() ? 0 : ms));
  const capAtual = () => { const n = P.sel && P.no(P.sel), c = n && (P.familia(n) ? n.id : n.pai); if (c) st.cap = c; if (!st.cap || !P.no(st.cap)) st.cap = P.capsulas()[0]?.id || null; return T.algum() || st.cap; };
  const agente = () => { const n = P.sel && P.no(P.sel); return n && n.tipo === "agente" ? n : P.nos.find((q) => q.tipo === "agente"); };

  /* Conversa */
  const SUGESTOES = ["O pedido 1002 vai atrasar?", "Monte o plano de hoje", "Escreva o aviso do pedido 1003", "Quantas pessoas preciso amanhã?", "Me chamo…"];
  const fala = (f) => {
    if (f.eu) return `<div class="fala eu">${esc(f.eu)}</div>`;
    if (f.resposta) return `<div class="fala ele"><p>${esc(f.resposta)}</p>${f.citacao ? `<blockquote>${esc(f.citacao)}</blockquote>` : ""}${f.fonte ? `<small>Fonte: ${esc(f.fonte)}</small>` : ""}${f.discorda ? `<button class="botao" data-investigar='${JSON.stringify(f.discorda)}'>${ic("dentro")}Ver por que o modelo errou</button>` : ""}</div>`;
    return `<div class="passo-agente"><button data-ver="${f.no}">${ic(P.no(f.no) ? P.bloco(P.no(f.no)).icone : "menos")}<b>${esc(f.titulo)}</b></button><span>${esc(f.texto)}</span>${f.pede ? `<span class="linha"><button class="botao principal" data-permite="1">Permitir uma vez</button><button class="botao" data-permite="0">Não permitir</button></span>` : ""}</div>`;
  };
  function conversa(c) {
    const a = agente();
    if (!a) { c.innerHTML = `<div class="d-vazio"><p>Este fluxo ainda não tem um agente. Arraste um da lista e ligue seus modelos a ele.</p></div>`; return; }
    c.innerHTML = `<div class="conversa"><div class="falas" id="falas" aria-live="polite">${st.falas.map(fala).join("") || `<p class="sec">Pergunte algo ao <b>${esc(P.nome(a))}</b>. Ele só sabe o que você ligar a ele.</p>`}</div>
      <div class="sugestoes">${(P.ligados(a.id).some((n) => ["plano", "avisos", "equipe"].includes(n.tipo)) ? SUGESTOES : ["O que você sabe fazer?", "Conte uma história de um macaco"]).map((s) => `<button data-sugestao="${esc(s)}">${esc(s)}</button>`).join("")}</div>
      <form id="fala-form"><input type="text" id="fala" placeholder="Escreva para ${esc(P.nome(a))}" aria-label="Mensagem" maxlength="300" autocomplete="off"><button class="botao principal" ${st.ocupado ? "disabled" : ""}>Enviar</button></form></div>`;
    const f = $("#falas", c), i = $("#fala", c);
    f.scrollTop = f.scrollHeight;
    $("#fala-form", c).onsubmit = (e) => { e.preventDefault(); if (i.value.trim()) perguntar(i.value.trim(), true); };
    $$("[data-sugestao]", c).forEach((b) => { b.onclick = () => { if (b.dataset.sugestao.endsWith("…")) { i.value = "Me chamo "; i.focus(); } else perguntar(b.dataset.sugestao); }; });
    $$("[data-ver]", f).forEach((b) => { b.onclick = () => { if (P.no(b.dataset.ver)) { P.sel = b.dataset.ver; P.selFio = null; ARQ.mudouSelecao(); } }; });
    $$("[data-permite]", f).forEach((b) => { b.onclick = () => { const r = st.permite; st.permite = null; if (r) r(b.dataset.permite === "1"); }; });
    $$("[data-investigar]", f).forEach((b) => { b.onclick = () => { const d = JSON.parse(b.dataset.investigar); ARQ.teste.caso = d.caso; P.sel = d.no; P.selFio = null; ARQ.mudouSelecao(); ARQ.recado("Veja no mapa: o modelo só olha distância e itens. Ele não conhece reagendamentos."); }; });
  }
  async function perguntar(texto, focar) {
    const a = agente();
    mostrar("conversa");
    if (!a || st.ocupado) return;
    st.ocupado = true;
    st.falas.push({ eu: texto });
    const g = ARQ.condutor.conversar(a.id, texto), pinta = () => { if (st.aba === "conversa") pintar(); };
    let r = g.next(), n = 0;
    ARQ.canvas.pulsar(a.id); pinta();
    while (!r.done) {
      const p = r.value;
      if (p.resposta) { await espera(250); st.falas.push(p); break; }
      if (++n > a.params.limite) { st.falas.push({ resposta: `Parei no limite de ${a.params.limite} passos antes de terminar. Aumente o limite nos ajustes do agente.` }); break; }
      ARQ.canvas.pulsar(p.no);
      st.falas.push(p); pinta();
      let sim;
      if (p.pede) { sim = await new Promise((ok) => { st.permite = ok; }); p.pede = false; } else await espera(850);
      if (p.grava) p.grava();
      ARQ.canvas.pulsar(p.no, false);
      r = g.next(sim);
    }
    ARQ.canvas.semPulso();
    st.ocupado = false;
    ARQ.conseguiu("conversa");
    if (P.no(P.sel)?.tipo === "memoria") ARQ.painel.pintar();
    pinta();
    if (focar) $("#fala", el)?.focus();
  }

  /* Treino */
  function leitura(q, vivo) {
    const f = q.feitos / q.total, [, erro] = q.prova.at(-1), melhor = Math.min(...q.prova.map((p) => p[1])), est = q.estudo.slice(-20).reduce((a, b) => a + b, 0) / Math.max(1, Math.min(20, q.estudo.length));
    if (f < 0.12 && vivo) return ["", "Começando", "Ele ainda chuta. O erro deve cair depressa."];
    if (erro > q.referencia) return ["aviso", "Pior que a referência", vivo ? "Olhar só o pedaço anterior ainda erra menos." : "Olhar só o pedaço anterior erra menos que este modelo. Talvez falte uma peça que olhe para trás, ou mais passos."];
    if (erro > melhor * 1.12) return ["aviso", "Pode estar decorando", "O erro na prova voltou a subir. Tente menos passos ou um modelo menor."];
    if (erro > est * 1.35 && !vivo) return ["aviso", "Vai melhor no estudo que na prova", "Parte do que ele aprendeu não vale para textos novos."];
    return ["bom", vivo ? "Aprendendo" : "Aprendeu bem", "Erra menos que a referência em histórias que nunca viu."];
  }
  function treino(c) {
    const cap = capAtual(), n = cap && P.no(cap);
    if (!n) { c.innerHTML = `<div class="d-vazio"><p>Acrescente um modelo para treinar.</p></div>`; return; }
    const vivo = T.andamento(cap), v = T.emUso(cap), q = vivo || v?.curva, nome = esc(P.nome(n));
    if (!q) { c.innerHTML = v ? `<div class="d-vazio"><p><b>${nome}</b> aprende em ${v.ms < 1 ? "menos de 1" : num(v.ms)} ms. Ele é rápido e se atualiza sozinho a cada mudança. Veja o resultado no painel à direita.</p></div>` : `<div class="d-vazio"><p><b>${nome}</b> ainda não aprendeu nada.</p><button class="botao principal" data-treinar ${P.problemas(cap).length ? "disabled" : ""}>${ic("tocar")}Treinar</button></div>`; const b = $("[data-treinar]", c); if (b) b.onclick = () => ARQ.treinar(cap); return; }
    c.innerHTML = `<div class="treino"><div><div class="linha entre"><b>${nome}${vivo ? "" : `, versão ${v.n}`}</b><span class="legenda"><span><i style="background:var(--serie-1)"></i>Estudo</span><span><i style="background:var(--serie-2)"></i>Prova</span><span>menor é melhor</span></span></div><div data-curva></div></div>
      <div class="aprendizado"><div class="linha"><span data-leitura></span>${vivo ? `<span class="sec" data-pct></span><button class="botao" data-pausa></button><button class="botao" data-parar>${ic("parar")}Parar</button>` : ""}</div><p class="sec" data-frase></p><h3>O que ele escreve depois de “${esc(q.inicio)}”</h3><ol class="escritos" data-escritos></ol></div></div>`;
    encher(c, q, !!vivo);
    if (vivo) { $("[data-pausa]", c).onclick = () => { vivo.pausa = !vivo.pausa; encher(c, vivo, true); }; $("[data-parar]", c).onclick = () => T.parar(cap); }
  }
  /* Durante o treino só isto muda, para os botões não sumirem sob o clique. */
  function encher(c, q, vivo) {
    const [k, t, x] = leitura(q, vivo), l = q.escritos;
    $("[data-curva]", c).innerHTML = ARQ.curvaTreino(q, Math.max(360, $("[data-curva]", c).clientWidth), 200);
    $("[data-leitura]", c).innerHTML = `<span class="selo ${k}">${t}</span>`;
    $("[data-frase]", c).textContent = x;
    $("[data-escritos]", c).innerHTML = l.filter((_, i) => (vivo ? i >= l.length - 4 : [0, 1, Math.floor(l.length / 2), l.length - 1].includes(i))).reverse().map(([p, s]) => `<li><small>passo ${p}</small><span>${esc(s || "(nada)")}</span></li>`).join("");
    if (!vivo) return;
    $("[data-pct]", c).textContent = `${num((q.feitos / q.total) * 100)}%`;
    const b = $("[data-pausa]", c), r = q.pausa ? "Continuar" : "Pausar";
    if (b.textContent !== r) b.innerHTML = `${ic(q.pausa ? "tocar" : "pausa")}${r}`;
  }
  function passo(cap) { const c = $(".d-corpo", el), q = T.andamento(cap); if (st.aberta && st.aba === "treino" && q && c && $("[data-pct]", c)) encher(c, q, true); }

  /* Versões */
  function versoes(c) {
    const cap = capAtual(), n = cap && P.no(cap), vs = cap ? T.versoes(cap) : [], uso = cap && T.emUso(cap), fam = n && P.familia(n);
    if (!vs.length) { c.innerHTML = `<div class="d-vazio"><p>Cada treino vira uma versão, para você comparar e voltar.</p></div>`; return; }
    const maior = Math.max(1, ...vs.map((v) => ARQ.vereditos.barra(fam, v))), usada = T.noFluxo(cap);
    c.innerHTML = `<div class="versoes"><div class="linha entre"><b>${esc(P.nome(n))}</b><small class="sec">O fluxo e o agente usam só a versão que você escolher.</small></div><div class="rolavel"><table><thead><tr><th>Versão</th><th>O que mudou</th><th>${fam === "serie" ? "Erro médio" : "Resultado"}</th><th></th><th>Comparada à do fluxo</th><th></th></tr></thead><tbody>
      ${[...vs].reverse().map((v) => { const x = v !== usada && ARQ.vereditos.contra(fam, v, usada); return `<tr class="${v === usada ? "em-uso" : ""}"><td><b>${v.n}</b></td><td>${esc(v.mudou)}</td><td><span class="medidor"><i style="width:${(ARQ.vereditos.barra(fam, v) / maior) * 100}%"></i></span></td><td><b>${ARQ.vereditos.placar(fam, v)}</b></td><td>${x ? `<span class="contra ${x.quem}">${x.texto}</span>` : `<span class="selo bom">em uso no fluxo</span>`}</td><td><span class="linha">${x ? `<button class="botao" data-usar="${v.n}">Usar no fluxo</button>` : ""}${v === uso && T.estado(cap) === "pronto" ? "" : `<button class="botao leve" data-voltar="${v.n}">Abrir este desenho</button>`}</span></td></tr>`; }).join("")}</tbody></table></div></div>`;
    $$("[data-usar]", c).forEach((b) => { b.onclick = () => ARQ.usar(cap, Number(b.dataset.usar)); });
    $$("[data-voltar]", c).forEach((b) => { b.onclick = () => { T.voltarPara(cap, Number(b.dataset.voltar)); ARQ.mudou(); ARQ.recado(`O canvas mostra de novo o desenho da versão ${b.dataset.voltar}.`); }; });
  }

  function pintar() {
    if (!el) return;
    const digitado = $("#fala", el)?.value, focado = document.activeElement?.id === "fala";
    el.classList.toggle("fechada", !st.aberta);
    el.innerHTML = `<div class="d-topo"><div class="abas" role="tablist">${ABAS.map(([i, t]) => `<button role="tab" data-aba="${i}" aria-selected="${st.aberta && i === st.aba}">${t}</button>`).join("")}</div><button class="icone" data-dobrar aria-label="${st.aberta ? "Recolher" : "Abrir"} painel" data-dica="${st.aberta ? "Recolher" : "Abrir"}">${ic(st.aberta ? "recolhe" : "abre")}</button></div>${st.aberta ? `<div class="d-corpo"></div>` : ""}`;
    $$("[data-aba]", el).forEach((b) => { b.onclick = () => mostrar(b.dataset.aba); });
    $("[data-dobrar]", el).onclick = () => { st.aberta = !st.aberta; pintar(); };
    if (st.aberta) ({ resultado: (c) => ARQ.resultado.quadro(c, st.exec), conversa, treino, versoes })[st.aba]($(".d-corpo", el));
    if (digitado && $("#fala", el)) $("#fala", el).value = st.ocupado ? "" : digitado;
    if (focado) $("#fala", el)?.focus();
  }
  function mostrar(aba, focar) { st.aba = aba; st.aberta = true; pintar(); if (focar) $("#fala", el)?.focus(); }
  ARQ.doca = { executando: (q) => { st.exec = q; if (st.aba === "resultado") pintar(); }, montar: (e) => { el = e; pintar(); }, pintar, passo, mostrar, perguntar, aba: () => st.aba, limpar: () => { st.exec = false; st.falas = []; st.cap = null; }, ocupado: () => st.ocupado };
})();
