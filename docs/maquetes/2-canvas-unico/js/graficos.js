/* Gráficos: curvas de treino, mapa de decisão, série e faixas de valores. */
(() => {
  const { esc, num } = ARQ;
  ARQ.semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const suave = (ys, n) => { const s = []; let m = ys[0]; ys.forEach((y) => { m += (y - m) / n; s.push(m); }); return s; };

  /* Erro no estudo e na prova, com a referência simples. */
  ARQ.curvaTreino = (q, W = 640, H = 210) => {
    const M = { t: 14, r: 118, b: 24, l: 36 }, topo = Math.max(q.referencia * 1.25, ...q.prova.map((p) => p[1]).slice(0, 1)), x = (i) => M.l + (i / q.total) * (W - M.l - M.r), y = (v) => M.t + (1 - Math.min(v, topo) / topo) * (H - M.t - M.b);
    const e = suave(q.estudo, 12), salto = Math.max(1, Math.floor(e.length / 260)), linha = (ps, cor) => (ps.length ? `<polyline points="${ps.map(([a, b]) => `${x(a).toFixed(1)},${y(b).toFixed(1)}`).join(" ")}" fill="none" stroke="${cor}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>` : "");
    const pe = e.map((v, i) => [i + 1, v]).filter((_, i) => i % salto === 0 || i === e.length - 1), fim = [pe.at(-1), q.prova.at(-1)];
    let ye = fim[0] ? y(fim[0][1]) : 0, yp = y(fim[1][1]);
    if (fim[0] && Math.abs(ye - yp) < 15) { if (ye > yp) ye = yp + 15; else yp = ye + 15; }
    return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Erro durante o treino: prova em ${num(fim[1][1], 2)}, referência em ${num(q.referencia, 2)}">
      ${[0, 0.5, 1].map((k) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(k * topo)}" y2="${y(k * topo)}"/><text x="${M.l - 7}" y="${y(k * topo) + 4}" text-anchor="end">${num(k * topo, 1)}</text>`).join("")}
      <line class="ref" x1="${M.l}" x2="${W - M.r}" y1="${y(q.referencia)}" y2="${y(q.referencia)}"/><text x="${W - M.r - 4}" y="${y(q.referencia) - 6}" text-anchor="end">básico: só a palavra anterior</text>
      ${linha(pe, "var(--serie-1)")}${linha(q.prova, "var(--serie-2)")}
      ${fim[0] ? `<circle cx="${x(fim[0][0])}" cy="${y(fim[0][1])}" r="4" fill="var(--serie-1)"/><text x="${x(fim[0][0]) + 9}" y="${ye + 4}">Estudo ${num(fim[0][1], 2)}</text>` : ""}<circle cx="${x(fim[1][0])}" cy="${y(fim[1][1])}" r="4" fill="var(--serie-2)"/><text x="${x(fim[1][0]) + 9}" y="${yp + 4}">Prova ${num(fim[1][1], 2)}</text>
      <text x="${M.l}" y="${H - 6}">início</text><text x="${W - M.r}" y="${H - 6}" text-anchor="end">${q.total} passos</text></svg>`;
  };

  /* Onde o modelo muda de ideia. Os pontos são os pedidos da prova. */
  ARQ.mapaDecisao = (prever, corte, caso, W = 320, H = 230) => {
    const M = { l: 30, b: 30, t: 8, r: 8 }, nx = 34, ny = 20, lx = (W - M.l - M.r) / nx, ly = (H - M.t - M.b) / ny, x = (k) => M.l + (k / 100) * (W - M.l - M.r), y = (i) => H - M.b - (i / 12) * (H - M.t - M.b);
    let c = "";
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const p = prever({ km: ((i + 0.5) / nx) * 100, itens: ((j + 0.5) / ny) * 12 }); c += `<rect x="${(M.l + i * lx).toFixed(1)}" y="${(H - M.b - (j + 1) * ly).toFixed(1)}" width="${(lx + 0.4).toFixed(1)}" height="${(ly + 0.4).toFixed(1)}" fill="${p >= corte ? "var(--serie-2)" : "var(--serie-1)"}" opacity="${(0.08 + Math.abs(p - corte) * 0.5).toFixed(2)}"/>`; }
    const ps = ARQ.tabela.teste.map((q) => (q.atrasou ? `<path d="M${x(q.km) - 3} ${y(q.itens) - 3}l6 6m0 -6l-6 6" stroke="var(--serie-2)" stroke-width="1.8"/>` : `<circle cx="${x(q.km)}" cy="${y(q.itens)}" r="2.8" fill="var(--serie-1)"/>`)).join("");
    return `<svg class="grafico mapa" data-mapa viewBox="0 0 ${W} ${H}" role="img" aria-label="Mapa de decisão por distância e itens">${c}${ps}${caso ? `<circle cx="${x(caso.km)}" cy="${y(caso.itens)}" r="9" fill="none" stroke="var(--texto)" stroke-width="2.5"/><circle cx="${x(caso.km)}" cy="${y(caso.itens)}" r="3" fill="var(--texto)"/>` : ""}
      ${[0, 50, 100].map((k) => `<text x="${x(k)}" y="${H - 15}" text-anchor="middle">${k}</text>`).join("")}${[0, 6, 12].map((k) => `<text x="${M.l - 6}" y="${y(k) + 4}" text-anchor="end">${k}</text>`).join("")}<text x="${W - M.r}" y="${H - 2}" text-anchor="end">distância (km)</text><text x="${M.l + 4}" y="${M.t + 11}">itens</text></svg>`;
  };
  ARQ.pontoNoMapa = (svg, ev) => { const r = svg.getBoundingClientRect(), px = ((ev.clientX - r.left) / r.width) * 320, py = ((ev.clientY - r.top) / r.height) * 230, lim = (q, m) => Math.round(Math.max(0, Math.min(m, q))); return { km: lim(((px - 30) / 282) * 100, 100), itens: lim(((200 - py) / 192) * 12, 12) }; };

  ARQ.graficoSerie = (m, de = 28, W = 320, H = 170) => {
    const S = ARQ.serie, M = { l: 30, r: 8, t: 10, b: 20 }, n = S.DIAS - de, x = (i) => M.l + ((i - de) / n) * (W - M.l - M.r), y = (v) => H - M.b - ((v - 160) / 160) * (H - M.t - M.b);
    const l = (ys, cor, e) => `<polyline points="${ys.map((v, i) => [i, v]).slice(de).map(([i, v]) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}" fill="none" stroke="${cor}" stroke-width="${e}" stroke-linejoin="round"/>`;
    const trocas = (m.trocas || []).filter((t) => t >= de).map((t) => `<line x1="${x(t)}" x2="${x(t)}" y1="${M.t}" y2="${H - M.b}" stroke="var(--acao)" stroke-width="1.5" stroke-dasharray="4 3" data-dica="Dia ${t}: o copo transbordou e o nível mudou"/>`).join("");
    return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Demanda e previsão dos últimos ${n} dias"><line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(200)}" y2="${y(200)}"/><line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(280)}" y2="${y(280)}"/><text x="${M.l - 5}" y="${y(200) + 4}" text-anchor="end">200</text><text x="${M.l - 5}" y="${y(280) + 4}" text-anchor="end">280</text>
      ${trocas}${l(S.real, "var(--serie-2)", 1.6)}${l(m.prev, "var(--serie-1)", 2.2)}<circle cx="${x(S.DIAS)}" cy="${y(m.amanha)}" r="4.5" fill="var(--serie-1)" stroke="var(--painel)" stroke-width="2"/><text x="${M.l}" y="${H - 4}">dia ${de}</text><text x="${W - M.r}" y="${H - 4}" text-anchor="end">amanhã</text></svg>`;
  };

  /* Uma linha de números vira uma faixa de cores: roxo para positivo, laranja para negativo. */
  ARQ.pintarFaixa = (cv, dados, linhas, colunas, escala) => {
    cv.width = colunas; cv.height = linhas;
    const g = cv.getContext("2d"), im = g.createImageData(colunas, linhas), escuro = document.documentElement.dataset.tema === "escuro", fundo = escuro ? [40, 29, 56] : [243, 239, 249], pos = escuro ? [184, 132, 255] : [109, 40, 217], neg = escuro ? [232, 152, 58] : [180, 83, 9];
    let m = escala || 0;
    if (!m) for (const q of dados) m = Math.max(m, Math.abs(q));
    for (let i = 0; i < linhas * colunas; i++) { const q = Math.max(-1, Math.min(1, dados[i] / (m || 1))), a = Math.sqrt(Math.abs(q)), c = q > 0 ? pos : neg; for (let k = 0; k < 3; k++) im.data[i * 4 + k] = fundo[k] + (c[k] - fundo[k]) * a; im.data[i * 4 + 3] = 255; }
    g.putImageData(im, 0, 0);
  };
  ARQ.barras = (itens, extra = "") => `<div class="barras">${itens.map(([t, p], i) => `<div class="barra${i === 0 ? " topo" : ""}"><span>${esc(t)}</span><i><b style="width:${Math.max(1, p * 100)}%"></b></i><em>${num(p * 100, p < 0.1 ? 1 : 0)}%</em></div>`).join("")}${extra}</div>`;
  ARQ.maiores = (ps, lista, n) => [...ps].map((p, i) => [lista[i], p, i]).sort((a, b) => b[1] - a[1]).slice(0, n);
})();
