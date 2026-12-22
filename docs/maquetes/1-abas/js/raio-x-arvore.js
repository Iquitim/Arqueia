/* Raio X da árvore: o mapa de decisão e o caminho de um pedido. Cálculo real, pontos FICTÍCIOS. */
(() => {
  const { $, esc, num } = ARQ;
  const st = { prof: 3, caso: { km: 70, itens: 5 } };
  const W = 520, H = 330;
  const x = (k) => 44 + (k / 100) * (W - 54), y = (i) => H - 34 - (i / 12) * (H - 58);
  const pergunta = (q) => (q.eixo === "km" ? `A distância é de ${num(q.corte)} km ou mais?` : `São ${num(q.corte, 1)} itens ou mais?`);
  const curta = (q) => (q.eixo === "km" ? `${num(q.corte)} km ou mais?` : `${num(q.corte, 1)} itens ou mais?`);

  ARQ.mapaArvore = (arvore, caso) => {
    let fundo = "";
    (function pintar(no, a, b, c, d) {
      if (!no.eixo) { if (no.p >= 0.5) fundo += `<rect x="${x(a)}" y="${y(d)}" width="${x(b) - x(a)}" height="${y(c) - y(d)}"/>`; return; }
      if (no.eixo === "km") { pintar(no.nao, a, no.corte, c, d); pintar(no.sim, no.corte, b, c, d); } else { pintar(no.nao, a, b, c, no.corte); pintar(no.sim, a, b, no.corte, d); }
    })(arvore, 0, 100, 0, 12);
    const pontos = ARQ.arvore.treino.map((p) => (p.atrasou ? `<path d="M${x(p.km) - 4} ${y(p.itens) - 4}l8 8m0 -8l-8 8" stroke="var(--serie-2)" stroke-width="2" fill="none"/>` : `<circle cx="${x(p.km)}" cy="${y(p.itens)}" r="4" fill="var(--serie-1)" stroke="var(--painel)" stroke-width="1"/>`)).join("");
    const eixo = [0, 25, 50, 75, 100].map((k) => `<text x="${x(k)}" y="${H - 18}" text-anchor="middle">${k}</text>`).join("") + [0, 4, 8, 12].map((k) => `<text x="36" y="${y(k) + 4}" text-anchor="end">${k}</text>`).join("");
    const marca = caso ? `<g class="escolhido" style="transform:translate(${x(caso.km)}px,${y(caso.itens)}px)"><circle r="13" fill="none" stroke="var(--texto)" stroke-width="2"/><circle r="5" fill="var(--texto)"/></g>` : "";
    return `<svg class="grafico" id="mapa-arvore" viewBox="0 0 ${W} ${H}" role="img" aria-label="Pedidos por distância e itens, com a área em que o modelo prevê atraso"><rect x="${x(0)}" y="${y(12)}" width="${x(100) - x(0)}" height="${y(0) - y(12)}" fill="var(--painel-2)" opacity=".5"/><g fill="var(--serie-2)" opacity=".22">${fundo}</g>${pontos}${eixo}<text x="${W - 10}" y="${H - 3}" text-anchor="end">distância (km)</text><text x="4" y="10">itens</text>${marca}</svg>`;
  };

  /* Posiciona folhas lado a lado e cada pergunta no meio dos seus ramos. */
  function dispor(no, nivel, estado) {
    if (!no.eixo) return { no, nivel, x: estado.folha++ };
    const nao = dispor(no.nao, nivel + 1, estado), sim = dispor(no.sim, nivel + 1, estado);
    return { no, nivel, nao, sim, x: (nao.x + sim.x) / 2 };
  }
  function desenhoArvore(arvore, caso) {
    const estado = { folha: 0 }, raiz = dispor(arvore, 0, estado);
    let fundo = 0;
    (function medir(q) { fundo = Math.max(fundo, q.nivel); if (q.nao) { medir(q.nao); medir(q.sim); } })(raiz);
    const passo = 72, largura = Math.max(430, estado.folha * passo + 30), desvio = (largura - estado.folha * passo) / 2 + passo / 2;
    const px = (q) => desvio + q.x * passo, py = (q) => 26 + q.nivel * 78, rota = [];
    let q = raiz;
    while (q) { rota.push(q); q = q.no.eixo ? (caso[q.no.eixo] >= q.no.corte ? q.sim : q.nao) : null; }
    const usado = new Set(rota);
    let ramos = "", nos = "";
    (function desenhar(a) {
      for (const [nome, b] of [["não", a.nao], ["sim", a.sim]]) {
        if (!b) continue;
        const sel = usado.has(a) && usado.has(b);
        ramos += `<path class="ramo${sel ? " sel" : ""}" d="M${px(a)} ${py(a) + 16}C${px(a)} ${py(a) + 46} ${px(b)} ${py(b) - 46} ${px(b)} ${py(b) - 16}"/><text x="${(px(a) + px(b)) / 2}" y="${(py(a) + py(b)) / 2 + 4}" text-anchor="middle">${nome}</text>`;
        desenhar(b);
      }
      const cor = a.no.p >= 0.5 ? "var(--serie-2)" : "var(--serie-1)";
      nos += a.no.eixo ? `<g class="no-arvore${usado.has(a) ? " sel" : ""}"><rect x="${px(a) - 64}" y="${py(a) - 16}" width="128" height="32" rx="9"/><text x="${px(a)}" y="${py(a) + 4}" text-anchor="middle">${curta(a.no)}</text></g>`
        : `<g class="folha${usado.has(a) ? " sel" : ""}" data-dica="${num(a.no.p * 100)}% de atraso em ${a.no.n} pedidos"><circle cx="${px(a)}" cy="${py(a)}" r="18" fill="${cor}"/><text x="${px(a)}" y="${py(a) + 4}" text-anchor="middle">${num(a.no.p * 100)}%</text></g>`;
    })(raiz);
    const alto = 26 + fundo * 78 + 34;
    return { rota: rota.map((r) => [px(r), py(r)]), svg: `<div class="rolavel"><svg class="grafico arvore-viva" style="max-width:${largura * 1.15}px;min-width:${Math.min(largura * 0.8, 900)}px" viewBox="0 0 ${largura} ${alto}" role="img" aria-label="Árvore com o caminho do pedido destacado">${ramos}${nos}<circle id="bolinha" r="7" cx="${px(raiz)}" cy="${py(raiz)}"/></svg></div>` };
  }
  let quadro = 0;
  function rolar(el, rota) {
    cancelAnimationFrame(quadro);
    const b = $("#bolinha", el), fim = rota.at(-1), por = 420, t0 = performance.now();
    if (ARQ.semMovimento()) { b.setAttribute("cx", fim[0]); b.setAttribute("cy", fim[1] - 24); return; }
    (function andar(t) {
      if (!b.isConnected) return;
      const p = Math.max(0, (t - t0) / por), i = Math.min(rota.length - 2, Math.floor(p)), f = Math.min(1, p - i), s = f * f * (3 - 2 * f);
      if (rota.length < 2) return;
      b.setAttribute("cx", rota[i][0] + (rota[i + 1][0] - rota[i][0]) * s);
      b.setAttribute("cy", rota[i][1] + (rota[i + 1][1] - rota[i][1]) * s - (i === rota.length - 2 ? 24 * s : 0));
      if (p < rota.length - 1) quadro = requestAnimationFrame(andar);
    })(t0);
  }
  /* A moldura é desenhada uma vez. Só mapa, caminho e duelo mudam, para o controle poder ser arrastado. */
  function atualizar(el) {
    const a = ARQ.arvore.crescer(st.prof), d = desenhoArvore(a, st.caso), r = ARQ.arvore.prever(a, st.caso);
    const et = ARQ.arvore.erro(a, ARQ.arvore.treino), ev = ARQ.arvore.erro(a, ARQ.arvore.teste);
    const decorou = ev - et > 6;
    $("#rx-mapa", el).innerHTML = ARQ.mapaArvore(a, st.caso);
    $("#rx-caminho", el).innerHTML = d.svg;
    $("#rx-decisao", el).innerHTML = `<h2>${num(st.caso.km)} km e ${num(st.caso.itens)} ${st.caso.itens === 1 ? "item" : "itens"}: ${r.p >= 0.5 ? "deve atrasar" : "deve chegar no prazo"}</h2>
      <ol class="perguntas">${r.caminho.map((q, i) => `<li style="animation-delay:${i * 0.25}s"><span>${curta(q)}</span><b>${q.sim ? "sim" : "não"}</b></li>`).join("")}</ol>
      <p>Entre ${r.n} pedidos parecidos, ${num(r.p * 100)}% atrasaram.</p>`;
    $("#rx-prof-valor", el).textContent = st.prof;
    $("#rx-duelo", el).innerHTML = `<div class="duelo"><span>Pedidos estudados</span><i style="width:${et * 3}%;background:var(--serie-1)"></i><b>${num(et, 1)}% de erro</b><span>Pedidos novos</span><i style="width:${ev * 3}%;background:var(--serie-2)"></i><b>${num(ev, 1)}% de erro</b></div>
      <p><span class="selo ${decorou ? "aviso" : "bom"}">${decorou ? "! está decorando" : "✓ equilíbrio"}</span> ${decorou ? "Ela acerta o que já viu, mas erra mais no que é novo." : "Ela erra quase o mesmo no que já viu e no que é novo."}</p>`;
    rolar(el, d.rota);
    const mapa = $("#mapa-arvore", el);
    mapa.style.cursor = "crosshair";
    mapa.onclick = (ev) => {
      const c = mapa.getBoundingClientRect(), mx = ((ev.clientX - c.left) / c.width) * W, my = ((ev.clientY - c.top) / c.height) * H;
      const limita = (v, m) => Math.round(Math.max(0, Math.min(m, v)));
      st.caso = { km: limita(((mx - 44) / (W - 54)) * 100, 100), itens: limita(((H - 34 - my) / (H - 58)) * 12, 12) };
      atualizar(el);
    };
  }
  function pintar(el) {
    el.innerHTML = `<div class="linha entre"><p>Clique no mapa para soltar um pedido e acompanhe as perguntas que a árvore faz.</p><button class="botao principal" data-solto>Soltar outro pedido</button></div>
      <div class="grade larga"><div class="cartao pilha"><div class="linha entre"><h2>O mapa</h2><span class="selo estimado">cálculo real, dados fictícios</span></div><div id="rx-mapa"></div><div class="legenda"><span>● não atrasou</span><span>✕ atrasou</span><span>Área colorida: prevê atraso</span></div></div>
      <div class="pilha" style="align-content:start"><div class="cartao pilha" id="rx-decisao" aria-live="polite"></div><div class="cartao pilha"><div class="campo"><label for="rx-prof"><span>Perguntas em sequência</span><output id="rx-prof-valor"></output></label><input id="rx-prof" type="range" min="1" max="6" value="${st.prof}"></div><div id="rx-duelo" class="pilha"></div></div></div></div>
      <div class="cartao pilha"><h2>O caminho na árvore inteira</h2><div id="rx-caminho"></div></div>
      ${ARQ.limites("quais perguntas o modelo faz e onde muda de decisão.", "que a distância causa o atraso. É uma associação nos dados.")}`;
    $("#rx-prof", el).oninput = (e) => { st.prof = Number(e.target.value); atualizar(el); };
    $("[data-solto]", el).onclick = () => { st.caso = { km: Math.round(Math.random() * 100), itens: Math.round(Math.random() * 12) }; atualizar(el); };
    atualizar(el);
  }
  ARQ.familiasRaioX.tabular = pintar;
  ARQ.casoArvore = (caso) => { st.caso = caso; st.prof = 3; };
  ARQ.perguntaArvore = (q) => esc(pergunta(q));
})();
