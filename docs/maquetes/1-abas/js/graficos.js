/* Gráficos SVG simples: linhas com mira e intervalos de diferença. */
(() => {
  const { $, esc, num } = ARQ;
  const M = { t: 14, r: 92, b: 30, l: 44 };

  /* series: [{nome, cor, pontos:[y]}]; n = total previsto no eixo x */
  ARQ.linhas = (el, { series, n, min, max, ref, refNome, eixo, casas = 1, marcas = [], W = 720, H = 270 }) => {
    const x = (i) => M.l + (i / (n - 1)) * (W - M.l - M.r), y = (q) => M.t + (1 - (q - min) / (max - min)) * (H - M.t - M.b);
    const passos = [0, 1, 2, 3, 4].map((k) => min + (k * (max - min)) / 4);
    const tam = series[0].pontos.length;
    const pontas = series.map((s) => ({ s, y: s.pontos.length ? y(s.pontos.at(-1)) : 0 })).sort((a, b) => a.y - b.y);
    pontas.forEach((p, i) => { if (i && p.y - pontas[i - 1].y < 14) p.y = pontas[i - 1].y + 14; });
    const yRef = ref === undefined ? null : y(ref);
    el.innerHTML = `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(eixo)}: ${esc(series.map((s) => s.nome).join(" e "))}" data-mira>
      ${passos.map((p) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(p)}" y2="${y(p)}"/><text x="${M.l - 8}" y="${y(p) + 4}" text-anchor="end">${num(p, casas)}</text>`).join("")}
      <text x="${M.l}" y="${H - 6}">início</text><text x="${W - M.r}" y="${H - 6}" text-anchor="end">${esc(eixo)}</text>
      ${yRef === null ? "" : `<line class="ref" x1="${M.l}" x2="${W - M.r}" y1="${yRef}" y2="${yRef}"/><text x="${W - M.r}" y="${yRef - 7}" text-anchor="end">${esc(refNome)}: ${num(ref, casas)}</text>`}
      ${marcas.map(([i, t]) => `<line x1="${x(i)}" x2="${x(i)}" y1="${M.t + 12}" y2="${H - M.b}" stroke="var(--texto-2)" stroke-width="1.5"/><text x="${x(i)}" y="${M.t + 6}" text-anchor="middle">${esc(t)}</text>`).join("")}
      ${series.map((s) => `<polyline points="${s.pontos.map((p, i) => `${x(i).toFixed(1)},${y(p).toFixed(1)}`).join(" ")}" fill="none" stroke="${s.cor}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`).join("")}
      ${tam ? pontas.map((p) => `<circle cx="${x(tam - 1)}" cy="${y(p.s.pontos.at(-1))}" r="4.5" fill="${p.s.cor}" stroke="var(--painel)" stroke-width="2"/><text x="${x(tam - 1) + 10}" y="${p.y + 4}">${esc(p.s.nome)} ${num(p.s.pontos.at(-1), casas)}</text>`).join("") : ""}
      <line class="mira" y1="${M.t}" y2="${H - M.b}" stroke="var(--texto-2)" visibility="hidden"/></svg>`;
    const svg = $("svg", el), mira = $(".mira", el);
    svg.onpointermove = (ev) => {
      if (!tam) return;
      const r = svg.getBoundingClientRect(), px = ((ev.clientX - r.left) / r.width) * W;
      const i = Math.max(0, Math.min(tam - 1, Math.round(((px - M.l) / (W - M.l - M.r)) * (n - 1))));
      mira.setAttribute("x1", x(i)); mira.setAttribute("x2", x(i)); mira.setAttribute("visibility", "visible");
      ARQ.dica(ev, series.map((s) => `${s.nome}: ${num(s.pontos[i], casas)}`).join(" · "));
    };
    svg.onpointerleave = (ev) => { mira.setAttribute("visibility", "hidden"); ARQ.dica(ev, ""); };
  };

  /* Diferença contra a versão aprovada, com intervalo. Negativo = menos erro. */
  ARQ.intervalo = (d, baixo, alto, lim) => {
    const x = (q) => 10 + ((q + lim) / (2 * lim)) * 220;
    return `<svg viewBox="0 0 240 30" width="240" height="30" role="img" aria-label="Diferença ${num(d, 1)}%, entre ${num(baixo, 1)}% e ${num(alto, 1)}%" data-dica="Diferença ${num(d, 1)}% · faixa provável de ${num(baixo, 1)}% a ${num(alto, 1)}%">
      <rect width="240" height="30" fill="transparent"/><line x1="${x(0)}" x2="${x(0)}" y1="2" y2="28" stroke="var(--texto-2)" stroke-width="1.5" stroke-dasharray="6 4"/>
      <line x1="${x(baixo)}" x2="${x(alto)}" y1="15" y2="15" stroke="var(--serie-1)" stroke-width="2" stroke-linecap="round"/><circle cx="${x(d)}" cy="15" r="5" fill="var(--serie-1)" stroke="var(--painel)" stroke-width="2"/></svg>`;
  };
})();
