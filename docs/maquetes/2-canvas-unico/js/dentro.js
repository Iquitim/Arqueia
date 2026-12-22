/* Por dentro do Transformer: uma frase atravessa o modelo treinado, com os números reais de cada peça. */
(() => {
  const { $, $$, esc, ic, num, P, T } = ARQ, ALTO = 40, TOPO = 40;
  const D = ARQ.dentro = {};
  let el, s = null;
  const mostra = (p) => (p === " " ? "␣" : p === "¶" ? "fim" : esc(p));
  const LIGAVEIS = ["atencao", "densa", "vizinhanca"];

  D.abrir = (cap, peca) => {
    const v = ARQ.treinos.emUso(cap);
    if (!v) { ARQ.recado("Treine este modelo primeiro. Depois dá para ver cada conta por dentro."); return; }
    const m = v.modelo, conta = {}, total = {};
    m.ordem.forEach((n) => { total[n.tipo] = (total[n.tipo] || 0) + 1; });
    const nomes = Object.fromEntries(m.ordem.map((n) => { conta[n.tipo] = (conta[n.tipo] || 0) + 1; return [n.id, n.nome || ARQ.blocos[n.tipo].nome + (total[n.tipo] > 1 ? ` ${conta[n.tipo]}` : "")]; }));
    const at = m.ordem.find((n) => n.tipo === "atencao");
    s = { cap, v, m, nomes, frase: ARQ.fraseDe(cap), fora: new Set(), sel: m.ordem.some((n) => n.id === peca) ? peca : at ? at.id : m.ordem[1].id, cabeca: {}, pos: null, ousadia: 1, passo: null, volta: document.activeElement, animar: true };
    el.classList.remove("oculto");
    $("#app").inert = true;
    $("#recado").classList.add("oculto");
    esqueleto();
    calcular();
    ARQ.conseguiu("dentro");
    $("[data-visita]", el).focus();
  };
  D.fechar = () => { if (!s) return; const volta = s.volta; ARQ.guardarFrase(s.cap, s.frase); s = null; el.classList.add("oculto"); el.innerHTML = ""; $("#app").inert = false; ARQ.painel.pintar(); if (volta && volta.isConnected) volta.focus(); };
  D.aberto = () => !!s;

  function esqueleto() {
    const mudou = ARQ.treinos.estado(s.cap) === "mudou";
    el.innerHTML = `<header class="dt-topo"><button class="botao" data-sair>${ic("anterior")}Voltar ao canvas</button><div><h2 id="dt-titulo">Por dentro de ${esc(P.nome(P.no(s.cap)))}</h2><small class="sec">Versão ${s.v.n}${mudou ? ", de antes das suas mudanças" : ""} · ${num(s.m.parametros)} parâmetros · números calculados agora</small></div><span class="vao"></span><button class="botao principal" data-visita>${ic("tocar")}Visita guiada</button></header>
      <div class="dt-frase"><label for="dt-frase">Frase</label><input type="text" id="dt-frase" maxlength="300" autocomplete="off" value="${esc(s.frase)}"><button class="botao" data-proximo>${ic("mais")}Escrever o próximo</button><span id="dt-trocas"></span></div><p id="dt-desconhece" class="aviso-texto" aria-live="polite"></p>
      <div class="dt-miolo"><div class="dt-palco" id="dt-palco"></div><aside class="dt-lado"><section id="dt-saida" aria-live="polite"></section><section id="dt-peca"></section></aside></div>
      <div id="dt-visita" class="oculto" role="status"></div>`;
    $("[data-sair]", el).onclick = D.fechar;
    $("[data-visita]", el).onclick = () => visitar(0);
    $("#dt-frase", el).oninput = (e) => { s.frase = e.target.value; s.pos = null; calcular(); };
    $("[data-proximo]", el).onclick = () => {
      const p = T.chances(s.o.saida, s.o.ids.length - 1, s.ousadia);
      let u = Math.random(), j = 0;
      while (j < p.length - 1 && (u -= p[j]) > 0) j++;
      if (j === 0) { ARQ.recado("O modelo decidiu terminar a história aqui."); return; }
      s.frase = s.m.dic.modo === "letra" ? s.frase + s.m.dic.lista[j] : s.m.dic.juntar([...s.m.dic.codificar(s.frase), j]);
      $("#dt-frase", el).value = s.frase; s.pos = null; s.animar = true; calcular();
    };
  }

  function calcular() {
    const ids = s.m.dic.codificar(s.frase);
    if (!ids.length) ids.push(0);
    s.o = ARQ.slm.observar(s.m, ids, s.fora);
    s.inteiro = s.fora.size ? ARQ.slm.observar(s.m, ids) : s.o;
    s.n = s.o.ids.length;
    s.cortados = ids.length - s.n;
    s.palavras = s.o.ids.map((i) => s.m.dic.lista[i]);
    /* A palavra que a pessoa digitou continua na tela, mesmo quando o modelo não a conhece. */
    const ditas = s.m.dic.partir(s.frase).slice(-s.n);
    s.ditas = s.palavras.map((p, i) => (s.o.ids[i] === 1 && ditas[i] ? ditas[i] : p));
    trocas();
    if (s.pos === null || s.pos >= s.n) s.pos = s.n - 1;
    pintar();
  }
  const nome = (u) => { const p = s.ditas[u], iguais = s.ditas.map((q, i) => (q === p ? i : -1)).filter((i) => i >= 0); return `${mostra(p)}${iguais.length > 1 ? ` <small>${iguais.indexOf(u) + 1}º</small>` : ""}`; };
  function trocas() {
    const fora = [...new Set(s.ditas.filter((_, i) => s.o.ids[i] === 1))], ac = P.acervoDe(s.cap), ps = s.m.dic.partir(s.frase);
    $("#dt-desconhece", el).innerHTML = fora.length ? `Ele não conhece ${fora.slice(0, 4).map((p) => `“${esc(p)}”`).join(", ")} e lê como “?”. O dicionário dele tem só ${s.m.dic.lista.length} pedaços.` : "";
    const gs = ac && s.m.dic.modo !== "letra" ? ac.trocas.map((g) => [g, ps.find((p) => g.includes(p))]).filter(([, p]) => p) : [], c = $("#dt-trocas", el);
    c.innerHTML = gs.map(([g, p]) => `<select data-troca="${esc(p)}" aria-label="Trocar ${esc(p)}">${g.map((q) => `<option ${q === p ? "selected" : ""}>${q}</option>`).join("")}</select>`).join("");
    $$("select", c).forEach((q, i) => { q.onchange = () => { s.frase = s.frase.split(new RegExp(`(?<![\\p{L}])${q.dataset.troca}(?![\\p{L}])`, "u")).join(q.value); $("#dt-frase", el).value = s.frase; s.animar = true; calcular(); $$("#dt-trocas select", el)[i]?.focus(); }; });
  }
  const topo = (p) => { let j = 0; for (let i = 1; i < p.length; i++) if (p[i] > p[j]) j = i; return [s.m.dic.lista[j], p[j]]; };
  /* Pesos da linha escolhida: uma cabeça, ou a média das que estão ligadas. */
  function pesosDe(n, h = s.cabeca[n.id] ?? -1, t = s.pos) {
    const w = s.o.rastro[n.id].pesos, k = n.params.cabecas, r = new Float32Array(t + 1);
    if (!w || s.fora.has(n.id)) return r;
    const hs = h >= 0 ? [h] : [...Array(k).keys()].filter((q) => !s.fora.has(`${n.id}:${q}`));
    for (const q of hs) for (let u = 0; u <= t; u++) r[u] += w[q * s.n * s.n + t * s.n + u] / hs.length;
    return r;
  }

  /* O palco: uma coluna por pedaço, uma faixa por peça */
  function pintar() {
    const palco = $("#dt-palco", el), livre = Math.max(200, palco.clientWidth - 176 - 150 - 26), w = Math.max(44, Math.min(94, livre / s.n)), cx = (t) => t * w + w / 2;
    const pecas = s.m.ordem.filter((n) => n.tipo !== "tokenizador"), ys = {};
    let y = TOPO + 4;
    for (const n of pecas) { y += n.tipo === "atencao" ? 66 : n.tipo === "vizinhanca" ? 46 : 24; ys[n.id] = y; y += ALTO; }
    const L = w * s.n, A = y + 8, tk = s.m.ordem.find((n) => n.tipo === "tokenizador");
    let fios = "";
    pecas.forEach((n, i) => {
      const y2 = ys[n.id], fora = s.fora.has(n.id), sel = s.sel === n.id;
      n.de.forEach((d) => {
        const y1 = ys[d] === undefined ? TOPO : ys[d] + ALTO, perto = !i || pecas[i - 1].id === d;
        for (let t = 0; t < s.n; t++) fios += perto ? `<path class="reto${t === s.pos ? " foco" : ""}" d="M${cx(t)} ${y1}V${y2}"/>` : `<path class="reto desvio" d="M${cx(t)} ${y1}c${w * 0.6} 14 ${w * 0.6} ${y2 - y1 - 14} 0 ${y2 - y1}"/>`;
        const curva = (u, g, o, extra = "") => `<path class="olhar${sel ? " sel" : ""}" ${extra} d="M${cx(u)} ${y1}C${cx(u)} ${y1 + (y2 - y1) * 0.6} ${cx(s.pos)} ${y1 + (y2 - y1) * 0.4} ${cx(s.pos)} ${y2}" style="stroke-width:${g.toFixed(1)};opacity:${o.toFixed(2)}"/>`;
        if (n.tipo === "atencao" && !fora) pesosDe(n).forEach((p, u) => { if (p > 0.015) fios += curva(u, 1 + p * 15, 0.25 + p * 0.75, `data-dica="${esc(s.ditas[s.pos])} olha ${num(p * 100)}% para ${esc(s.ditas[u])}"`); });
        if (n.tipo === "vizinhanca" && !fora) for (let u = Math.max(0, s.pos - n.params.janela + 1); u <= s.pos; u++) fios += curva(u, 3, 0.6);
      });
    });
    const rot = (n, y0) => `<div class="dt-rotulo${s.sel === n.id ? " sel" : ""}${s.fora.has(n.id) ? " fora" : ""}" data-faixa="${n.id}" style="top:${y0}px;--cor:var(--cat-${ARQ.blocos[n.tipo].cat})"><button data-peca="${n.id}"><span class="chapa">${ic(ARQ.blocos[n.tipo].icone)}</span><b>${esc(s.nomes[n.id])}</b></button>${LIGAVEIS.includes(n.tipo) ? `<input type="checkbox" role="switch" data-liga="${n.id}" ${s.fora.has(n.id) ? "" : "checked"} aria-label="${esc(s.nomes[n.id])} ligada" data-dica="Desligar para ver a falta que faz">` : ""}</div>`;
    const palpite = (n) => { const p = ARQ.slm.palpiteEm(s.m, s.o, n.id, s.pos), [t, c] = topo(n.tipo === "proxima" ? T.chances(s.o.saida, s.pos) : p); return `<button class="dt-palpite${c > 0.5 ? " firme" : ""}" data-peca="${n.id}" data-faixa="${n.id}" style="top:${ys[n.id]}px"><b>${mostra(t)}</b><span>${num(c * 100)}%</span></button>`; };
    const rola = $(".dt-colunas", palco)?.scrollLeft;
    palco.innerHTML = `<div class="dt-mesa${s.animar && !ARQ.semMovimento() ? " chega" : ""}" style="height:${A}px"><div class="dt-rotulos">${rot(tk, 0)}${pecas.map((n) => rot(n, ys[n.id])).join("")}</div>
      <div class="dt-colunas"><div style="width:${L}px;height:${A}px"><svg width="${L}" height="${A}" aria-hidden="true">${fios}</svg>
        <div class="dt-pedacos" data-faixa="${tk.id}">${s.ditas.map((p, t) => `<button class="${s.o.ids[t] === 1 ? "fora" : ""}" data-pos="${t}" aria-pressed="${t === s.pos}" style="width:${w - 6}px" data-dica="Ver a partir deste pedaço">${mostra(p)}</button>`).join("")}</div>
        ${pecas.map((n, i) => `<div class="dt-faixa${s.fora.has(n.id) ? " fora" : ""}${s.sel === n.id ? " sel" : ""}" data-faixa="${n.id}" style="top:${ys[n.id]}px;animation-delay:${i * 60}ms">${s.palavras.map((_, t) => (n.tipo === "proxima" ? `<span class="dt-ult${t === s.pos ? " foco" : ""}" data-pos="${t}" style="width:${w - 6}px">${mostra(topo(T.chances(s.o.saida, t))[0])}</span>` : `<canvas data-cel="${n.id}" data-pos="${t}" class="${t === s.pos ? "foco" : ""}" style="width:${w - 6}px"></canvas>`)).join("")}</div>`).join("")}</div></div>
      <div class="dt-palpites"><small>Se parasse aqui, diria</small>${pecas.map(palpite).join("")}</div></div>
      <p class="dt-chave sec">Cada quadradinho é um número: <i class="pos"></i> positivo, <i class="neg"></i> negativo. Quanto mais forte a cor, maior o valor. Clique em um pedaço para ver a partir dele.</p>
      ${s.cortados > 0 ? `<p class="aviso-texto">A frase passou do contexto: os ${s.cortados} primeiros pedaços ficaram de fora.</p>` : ""}`;
    if (rola !== undefined) $(".dt-colunas", palco).scrollLeft = rola; else $(".dt-colunas", palco).scrollLeft = 1e5;
    s.animar = false;
    for (const n of pecas) {
      if (n.tipo === "proxima") continue;
      const x = s.o.rastro[n.id].saida, d = x.c;
      let maior = 0;
      for (const q of x.d) maior = Math.max(maior, Math.abs(q));
      $$(`[data-cel="${n.id}"]`, palco).forEach((c) => ARQ.pintarFaixa(c, x.d.subarray(c.dataset.pos * d, (Number(c.dataset.pos) + 1) * d), d / 8, 8, maior));
    }
    $$("[data-pos]", palco).forEach((b) => { b.onclick = () => { s.pos = Number(b.dataset.pos); pintar(); $(`button[data-pos="${s.pos}"]`, el).focus(); }; });
    $$("[data-peca]", palco).forEach((b) => { b.onclick = () => { s.sel = b.dataset.peca; pintar(); $(`.dt-rotulo [data-peca="${s.sel}"]`, el)?.focus(); }; });
    $$("[data-liga]", palco).forEach((b) => { b.onchange = () => { desligar(b.dataset.liga, !b.checked); s.sel = b.dataset.liga; calcular(); $(`[data-liga="${s.sel}"]`, el).focus(); }; });
    saida(); peca(); focoVisita();
  }
  function desligar(k, sim) { if (sim) s.fora.add(k); else s.fora.delete(k); }

  /* Resultado, sempre à vista */
  function saida() {
    const p = T.chances(s.o.saida, s.pos, s.ousadia), q = T.chances(s.inteiro.saida, s.pos, s.ousadia), c = $("#dt-saida", el), [antes, pa] = topo(q), [agora, pg] = topo(p);
    const caiu = q[s.m.dic.lista.indexOf(antes)] - p[s.m.dic.lista.indexOf(antes)], cabecas = [...s.fora].some((f) => f.includes(":")), pecas = [...s.fora].some((f) => !f.includes(":"));
    const nota = !s.fora.size ? "" : agora !== antes ? `<b>O palpite mudou de “${mostra(antes)}” para “${mostra(agora)}”.</b> Para esta frase, o que você desligou fazia falta.` : Math.abs(caiu) < 0.05 ? `<b>Quase nada mudou nesta frase.</b> ${cabecas && !pecas ? "As outras cabeças cobrem esta. Tente desligar mais cabeças ou a peça inteira." : "O resto do modelo dá conta sozinho."}` : `<b>“${mostra(antes)}” foi de ${num(pa * 100)}% para ${num(pg * 100)}%.</b>`;
    c.innerHTML = `<h3>Depois de “${mostra(s.ditas[s.pos])}”, vem…</h3>${ARQ.barras(ARQ.maiores(p, s.m.dic.lista, 5).map(([t, v]) => [t === "¶" ? "fim da história" : t === " " ? "␣" : t, v]))}
      ${nota ? `<div class="dt-nota"><p>${nota}</p><button class="botao" data-religar>Religar tudo</button></div>` : ""}
      <div class="campo"><label for="dt-ousadia"><span>Ousadia</span><output>${num(s.ousadia, 1)}</output></label><input type="range" id="dt-ousadia" min="0.2" max="2.5" step="0.1" value="${s.ousadia}"><small>Baixa: quase sempre o favorito. Alta: dá chance aos outros. O nome técnico é temperatura.</small></div>`;
    const r = $("[data-religar]", c);
    if (r) r.onclick = () => { s.fora.clear(); calcular(); };
    $("#dt-ousadia", c).oninput = (e) => { s.ousadia = Number(e.target.value); const v = T.chances(s.o.saida, s.pos, s.ousadia); $("output", c).textContent = num(s.ousadia, 1); $(".barras", c).outerHTML = ARQ.barras(ARQ.maiores(v, s.m.dic.lista, 5).map(([t, x]) => [t === "¶" ? "fim da história" : t === " " ? "␣" : t, x])); };
  }

  /* Explicação da peça escolhida */
  function parecidos(id) {
    const e = Object.entries(s.m.pesos).find(([k]) => k.endsWith(".e"))[1], d = e.c, a = e.d.subarray(id * d, (id + 1) * d), l = [];
    const tam = (v) => Math.sqrt(v.reduce((x, y) => x + y * y, 0)) || 1, ta = tam(a);
    for (let i = 2; i < e.l; i++) if (i !== id) { const b = e.d.subarray(i * d, (i + 1) * d); let x = 0; for (let j = 0; j < d; j++) x += a[j] * b[j]; l.push([s.m.dic.lista[i], x / ta / tam(b)]); }
    return l.sort((x, y) => y[1] - x[1]).slice(0, 5);
  }
  function mudouAqui(n) {
    if (s.m.ordem.find((q) => q.id === n.de[0]).tipo === "tokenizador") return "";
    const [a, x] = topo(ARQ.slm.palpiteEm(s.m, s.o, n.de[0], s.pos)), [b, y] = topo(ARQ.slm.palpiteEm(s.m, s.o, n.id, s.pos));
    return `<div class="dt-antes"><span><small>Antes daqui</small><b>${mostra(a)}</b>${num(x * 100)}%</span>${ic("seta")}<span><small>Depois</small><b>${mostra(b)}</b>${num(y * 100)}%</span></div>`;
  }
  const EXTRA = {
    tokenizador: () => `<div class="tokens">${s.palavras.map((p, i) => `<span class="${s.o.ids[i] === 1 ? "fora" : ""}">${mostra(p)}<small>${s.o.ids[i]}</small></span>`).join("")}</div><p class="sec">O dicionário deste modelo tem ${s.m.dic.lista.length} pedaços. O que ele nunca viu vira “?”.</p>`,
    embedding: () => `<h4>Mais parecidos com “${mostra(s.palavras[s.pos])}”</h4><ul class="dt-lista">${parecidos(s.o.ids[s.pos]).map(([p, v]) => `<li><b>${mostra(p)}</b><span>${num(v * 100)}% de semelhança</span></li>`).join("")}</ul><p class="sec">Ninguém ensinou isso: a semelhança surgiu do uso nos textos.</p>`,
    densa: (n) => `${mudouAqui(n)}<p class="sec">Aqui, nenhum pedaço olha para o outro. Cada coluna trabalha sozinha com o que a etapa anterior trouxe.</p>`,
    vizinhanca: (n) => `${mudouAqui(n)}<p class="sec">Ela só alcança ${n.params.janela} pedaços. O que ficou mais longe precisa chegar por outra peça.</p>`,
    norma: () => { const n = s.m.ordem.find((q) => q.id === s.sel), md = (id) => { const x = s.o.rastro[id].saida; let t = 0; for (let j = 0; j < x.c; j++) t += Math.abs(x.d[s.pos * x.c + j]); return t / x.c; }; return `<div class="dt-antes"><span><small>Tamanho médio antes</small><b>${num(md(n.de[0]), 2)}</b></span>${ic("seta")}<span><small>Depois</small><b>${num(md(n.id), 2)}</b></span></div>`; },
    somar: (n) => `<p>Soma ${n.de.map((d) => esc(s.nomes[d])).join(" e ")}, número por número.</p>`,
    proxima: () => `<p class="sec">Os números da última coluna viram uma nota para cada um dos ${s.m.dic.lista.length} pedaços, e as notas viram as chances mostradas acima.</p>`,
    atencao: (n) => {
      const k = n.params.cabecas, h = s.cabeca[n.id] ?? -1, w = pesosDe(n), ord = [...w].map((p, u) => [u, p]).sort((a, b) => b[1] - a[1]), fora = s.fora.has(n.id), hf = h >= 0 && s.fora.has(`${n.id}:${h}`), notas = s.o.rastro[n.id].notas, eu = mostra(s.palavras[s.pos]);
      const botoes = `<div class="dt-cabecas"><button data-cabeca="-1" aria-pressed="${h < 0}">Todas</button>${[...Array(k).keys()].map((q) => `<button data-cabeca="${q}" aria-pressed="${h === q}" class="${s.fora.has(`${n.id}:${q}`) ? "fora" : ""}">${q + 1}</button>`).join("")}</div>`;
      if (fora) return `<p class="dt-nota">Esta peça está desligada. Nenhum pedaço consulta os outros aqui.</p>`;
      const liga = h >= 0 ? `<label class="chave"><span>Cabeça ${h + 1} ligada</span><input type="checkbox" role="switch" data-liga-cabeca ${hf ? "" : "checked"}></label>` : "";
      if (hf) return `<h4>Cabeças</h4>${botoes}${liga}`;
      const linha = ([u, p]) => `<tr><td><b>${nome(u)}</b></td>${h >= 0 ? `<td class="num">${num(notas[h * s.n * s.n + s.pos * s.n + u], 1)}</td>` : ""}<td><span class="medidor"><i style="width:${p * 100}%"></i></span></td><td class="num">${num(p * 100)}%</td></tr>`;
      return `<h4>Cabeças</h4>${botoes}${liga}<h4>Para onde “${eu}” olha${h < 0 ? ", na média" : ""}</h4><table class="dt-conta"><thead><tr><th>Pedaço</th>${h >= 0 ? `<th class="num">Nota</th>` : ""}<th></th><th class="num">Atenção</th></tr></thead><tbody>${ord.slice(0, 6).map(linha).join("")}</tbody></table>
        ${h < 0 ? `<p class="sec">Escolha uma cabeça para ver a conta dela.</p>` : `<ol class="dt-passos"><li><b>Pergunta e resposta.</b> “${eu}” faz uma pergunta em números, e cada pedaço anterior mostra o que oferece. Quanto mais combinam, maior a nota.</li><li><b>Notas viram porcentagens.</b> Somam 100%. “${mostra(s.palavras[ord[0][0]])}” ficou com ${num(ord[0][1] * 100)}%.</li><li><b>Mistura.</b> Ela traz ${num(ord[0][1] * 100)}% do conteúdo de “${mostra(s.palavras[ord[0][0]])}” e um pouco dos outros${n.params.atalho ? ", e soma ao que a coluna já sabia" : ""}.</li></ol>`}${mudouAqui(n)}`;
    },
  };
  function peca() {
    const n = s.m.ordem.find((q) => q.id === s.sel), b = ARQ.blocos[n.tipo], c = $("#dt-peca", el);
    c.innerHTML = `<div class="dt-peca-nome" style="--cor:var(--cat-${b.cat})"><span class="chapa">${ic(b.icone)}</span><h3>${esc(s.nomes[n.id])}</h3></div><p>${b.como}</p>${s.fora.has(n.id) && n.tipo !== "atencao" ? `<p class="dt-nota">Esta peça está desligada.</p>` : EXTRA[n.tipo](n)}
      <details><summary>O que isto mostra e o que não prova</summary><p>Os números são os do modelo de verdade. Mas olhar muito para um pedaço não prova que ele causou o palpite: para isso, desligue a peça e compare. Desligar aqui também não é igual a treinar sem ela, porque, no treino, as outras aprenderiam a compensar. Nada disso altera o modelo salvo.</p></details>`;
    $$("[data-cabeca]", c).forEach((q) => { q.onclick = () => { s.cabeca[n.id] = Number(q.dataset.cabeca); pintar(); $(`[data-cabeca="${q.dataset.cabeca}"]`, el).focus(); }; });
    const l = $("[data-liga-cabeca]", c);
    if (l) l.onchange = () => { desligar(`${n.id}:${s.cabeca[n.id]}`, !l.checked); calcular(); $("[data-liga-cabeca]", el).focus(); };
  }

  /* Visita guiada: as legendas são montadas com os números desta frase */
  function roteiro() {
    const o = s.m.ordem, ats = o.filter((n) => n.tipo === "atencao"), l = [], ach = (t) => o.find((n) => n.tipo === t), ult = mostra(s.palavras[s.n - 1]);
    const forte = (n) => { const w = pesosDe(n, -1, s.n - 1); let u = 0; w.forEach((p, i) => { if (p > w[u]) u = i; }); return [mostra(s.palavras[u]), num(w[u] * 100)]; };
    l.push([ach("tokenizador"), "A frase vira pedaços", `O modelo não lê letras nem ideias. Ele recebe ${s.n} pedaços, e cada um tem um número no dicionário.`]);
    const pares = s.o.ids.map((id, t) => [t, ...parecidos(id)[0]]).sort((a, b) => b[2] - a[2])[0];
    l.push([ach("embedding"), "Cada pedaço ganha significado", `Cada coluna agora é uma lista de números, mostrada em cores. Quem é usado de modo parecido fica com números parecidos: aqui, “${mostra(s.palavras[pares[0]])}” e “${mostra(pares[1])}” têm ${num(pares[2] * 100)}% de semelhança.`, pares[0]]);
    if (ats[0]) { const [q, p] = forte(ats[0]); l.push([ats[0], "Os pedaços olham para trás", `Siga os fios grossos. Aqui, “${ult}” olha mais para “${q}”: ${p}% da atenção. É assim que ele busca o que importa, mesmo longe.`]); }
    const d = ach("densa");
    if (d) l.push([d, "Cada coluna pensa sozinha", "Depois de reunir informação, a rede densa trabalha o que chegou. Compare o palpite de antes e o de depois, à direita."]);
    if (ats.length > 1) { const [q, p] = forte(ats.at(-1)); l.push([ats.at(-1), "E tudo se repete, mais fundo", `Agora as colunas já carregam o que foi reunido antes. Nesta camada, “${ult}” olha mais para “${q}” (${p}%).`]); }
    const [t, c] = topo(T.chances(s.o.saida, s.n - 1));
    l.push([ach("proxima"), "Sai uma chance para cada pedaço", `O favorito é “${mostra(t)}”, com ${num(c * 100)}%. Ele escreve um pedaço, junta à frase e faz tudo de novo. É assim que nasce um texto.`]);
    if (ats[0]) l.push([ats[0], "Agora é a sua vez", "Desligue as peças nas chaves à esquerda e veja o palpite mudar. Depois, troque uma palavra ao lado da frase."]);
    return l;
  }
  function visitar(i) {
    if (i === 0) { s.fora.clear(); s.pos = null; s.cabeca = {}; s.animar = true; s.sel = s.m.ordem[0].id; s.passo = null; calcular(); }
    s.roteiro = roteiro();
    const v = $("#dt-visita", el);
    if (i < 0 || i >= s.roteiro.length) { s.passo = null; v.classList.add("oculto"); focoVisita(); $("[data-visita]", el).focus(); return; }
    s.passo = i; s.sel = s.roteiro[i][0].id; s.pos = s.roteiro[i][3] ?? s.n - 1;
    pintar();
    const [, titulo, texto] = s.roteiro[i], fim = i === s.roteiro.length - 1;
    v.classList.remove("oculto");
    v.innerHTML = `<div><small>${i + 1} de ${s.roteiro.length}</small><h3>${titulo}</h3><p>${texto}</p></div><div class="linha">${i ? `<button class="botao" data-ant>Anterior</button>` : ""}<button class="botao principal" data-seg>${fim ? "Explorar" : "Próximo"}</button>${fim ? "" : `<button class="botao leve" data-pular>Sair da visita</button>`}</div>`;
    if (i) $("[data-ant]", v).onclick = () => visitar(i - 1);
    $("[data-seg]", v).onclick = () => visitar(fim ? -1 : i + 1);
    if (!fim) $("[data-pular]", v).onclick = () => visitar(-1);
    $("[data-seg]", v).focus({ preventScroll: true });
  }
  /* Durante a visita, só a etapa atual fica acesa, e a última acende tudo. */
  function focoVisita() {
    const visita = s.passo !== null && s.passo < s.roteiro.length - 1;
    $(".dt-mesa", el).classList.toggle("visita", visita);
    if (!visita) return;
    $$(`[data-faixa="${s.sel}"]`, el).forEach((f) => f.classList.add("agora"));
    $(`.dt-rotulo[data-faixa="${s.sel}"]`, el)?.scrollIntoView({ block: "nearest" });
  }
  D.montar = (e) => {
    el = e;
    addEventListener("resize", () => { if (s) pintar(); });
  };
  D.tecla = (e) => {
    if (e.key === "Escape") { if (s.passo !== null) visitar(-1); else D.fechar(); return; }
    if (s.passo !== null && !/INPUT/.test(e.target.tagName)) { if (e.key === "ArrowRight") visitar(Math.min(s.roteiro.length - 1, s.passo + 1)); if (e.key === "ArrowLeft") visitar(Math.max(0, s.passo - 1)); }
  };
  D.repintar = () => { if (s) pintar(); };
  D.estado = () => s;
})();
