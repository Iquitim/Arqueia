/* Fios retos, com cantos arredondados, que desviam dos blocos. Só contas, sem tocar na tela.
   Cada fio procura o caminho em uma grade feita das bordas dos blocos perto dele. É a busca A*, com um custo por curva. */
const FOLGA = 14, SAI = 18, CURVA = 26, RAIO = 7, PISTA = 7, PISTAS = 3;
const inflar = (r, m) => ({ x1: r.x1 - m, y1: r.y1 - m, x2: r.x2 + m, y2: r.y2 + m });
const dentro = (o, x, y) => x > o.x1 + 0.5 && x < o.x2 - 0.5 && y > o.y1 + 0.5 && y < o.y2 - 0.5;
const cruza = (o, x1, y1, x2, y2) => Math.max(x1, x2) > o.x1 + 0.5 && Math.min(x1, x2) < o.x2 - 0.5 && Math.max(y1, y2) > o.y1 + 0.5 && Math.min(y1, y2) < o.y2 - 0.5;
const ordenar = (l) => [...new Set(l.map(Math.round))].sort((a, b) => a - b);

/* Fila de prioridade: sai sempre o menor. */
function por(h, item, k) { h.push([k, item]); let i = h.length - 1; while (i) { const p = (i - 1) >> 1; if (h[p][0] <= h[i][0]) break; [h[p], h[i]] = [h[i], h[p]]; i = p; } }
function tirar(h) {
  const topo = h[0], fim = h.pop();
  if (h.length) { h[0] = fim; for (let i = 0; ;) { const e = 2 * i + 1, d = e + 1; let m = i; if (e < h.length && h[e][0] < h[m][0]) m = e; if (d < h.length && h[d][0] < h[m][0]) m = d; if (m === i) break; [h[m], h[i]] = [h[i], h[m]]; i = m; } }
  return topo[1];
}
const PASSOS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
function procurar(s, t, obst, volta) {
  const b = { x1: Math.min(s.x, t.x) - volta, y1: Math.min(s.y, t.y) - volta, x2: Math.max(s.x, t.x) + volta, y2: Math.max(s.y, t.y) + volta }, perto = obst.filter((o) => o.x2 > b.x1 && o.x1 < b.x2 && o.y2 > b.y1 && o.y1 < b.y2);
  const xs = ordenar([s.x, t.x, b.x1, b.x2, ...perto.flatMap((o) => [o.x1, o.x2])]), ys = ordenar([s.y, t.y, b.y1, b.y2, ...perto.flatMap((o) => [o.y1, o.y2])]), W = xs.length;
  const si = xs.indexOf(Math.round(s.x)), sj = ys.indexOf(Math.round(s.y)), ti = xs.indexOf(Math.round(t.x)), tj = ys.indexOf(Math.round(t.y));
  const melhor = new Map(), de = new Map(), fila = [], falta = (i, j) => Math.abs(xs[i] - xs[ti]) + Math.abs(ys[j] - ys[tj]), c0 = (sj * W + si) * 4;
  melhor.set(c0, 0); por(fila, [si, sj, 0, c0], falta(si, sj));
  while (fila.length) {
    const [i, j, d, c] = tirar(fila), g = melhor.get(c);
    if (i === ti && j === tj) { const pts = []; for (let q = c; q !== undefined; q = de.get(q)) { const n = q >> 2; pts.push({ x: xs[n % W], y: ys[Math.floor(n / W)] }); } return pts.reverse(); }
    for (let nd = 0; nd < 4; nd++) {
      if ((d ^ 1) === nd) continue; /* não volta pelo mesmo caminho */
      const ni = i + PASSOS[nd][0], nj = j + PASSOS[nd][1];
      if (ni < 0 || nj < 0 || ni >= W || nj >= ys.length || perto.some((o) => cruza(o, xs[i], ys[j], xs[ni], ys[nj]))) continue;
      const nc = (nj * W + ni) * 4 + nd, ng = g + Math.abs(xs[ni] - xs[i]) + Math.abs(ys[nj] - ys[j]) + (nd === d ? 0 : CURVA) + (ni === ti && nj === tj && nd !== 0 ? CURVA : 0);
      if (ng < (melhor.get(nc) ?? Infinity)) { melhor.set(nc, ng); de.set(nc, c); por(fila, [ni, nj, nd, nc], ng + falta(ni, nj)); }
    }
  }
  return null;
}
function limpar(pts) {
  const out = [];
  for (const p of pts) { const a = out.at(-1), b = out.at(-2); if (a && a.x === p.x && a.y === p.y) continue; if (b && ((b.x === a.x && a.x === p.x) || (b.y === a.y && a.y === p.y))) out[out.length - 1] = { ...p }; else out.push({ ...p }); }
  return out;
}
/* Da porta ``a`` à porta ``b``. Devolve os pontos, ou null se não houver caminho. */
export function rota(a, b, blocos) {
  const vao = b.x - a.x, sai = vao > 6 ? Math.min(SAI, vao / 2) : SAI, s = { x: Math.round(a.x + sai), y: a.y }, t = { x: vao > 6 && vao <= 2 * SAI ? s.x : Math.round(b.x - sai), y: b.y };
  if (a.y === b.y && vao > 0 && !blocos.some((o) => cruza(inflar(o, 2), a.x + 3, a.y, b.x - 3, b.y))) return [{ ...a }, { ...b }];
  /* Blocos muito juntos: tenta com menos folga antes de desistir. */
  for (const m of [FOLGA, 6, 2]) {
    const obst = blocos.map((r) => inflar(r, m)).filter((o) => !dentro(o, s.x, s.y) && !dentro(o, t.x, t.y));
    for (const volta of [120, 360, 900]) { const r = procurar(s, t, obst, volta); if (r) { r[0].y = a.y; r[r.length - 1].y = b.y; return limpar([a, ...r, b]); } }
  }
  return null;
}
/* Fios diferentes que correm sobre a mesma linha ganham pistas. Os que saem da mesma porta dividem o tronco. */
export function separar(rotas, blocos) {
  const solidos = blocos.map((r) => inflar(r, 3));
  for (const [eixo, outro] of [["x", "y"], ["y", "x"]]) {
    const linhas = new Map();
    for (const r of rotas) for (let i = 1; i < r.pts.length - 2; i++) {
      const p = r.pts[i], q = r.pts[i + 1];
      if (p[eixo] !== q[eixo]) continue;
      const k = p[eixo]; if (!linhas.has(k)) linhas.set(k, []);
      linhas.get(k).push({ r, i, de: Math.min(p[outro], q[outro]), ate: Math.max(p[outro], q[outro]) });
    }
    for (const l of linhas.values()) {
      if (l.length < 2) continue;
      l.sort((p, q) => p.de - q.de);
      let grupo = [], fim = -Infinity;
      const soltar = () => {
        const portas = [...new Set(grupo.map((s) => s.r.porta))];
        if (portas.length > 1) for (const { r, i } of grupo) {
          const d = Math.max(-PISTAS, Math.min(PISTAS, portas.indexOf(r.porta) - (portas.length - 1) / 2)) * PISTA, p = { ...r.pts[i] }, q = { ...r.pts[i + 1] };
          p[eixo] += d; q[eixo] += d;
          if (d && !solidos.some((o) => cruza(o, p.x, p.y, q.x, q.y))) { r.pts[i] = p; r.pts[i + 1] = q; }
        }
        grupo = [];
      };
      for (const s of l) { if (s.de >= fim) soltar(); grupo.push(s); fim = Math.max(fim, s.ate); }
      soltar();
    }
  }
  return rotas;
}
export function caminho(pts, dx = 0, dy = 0) {
  const n = (v) => Math.round(v * 10) / 10, xy = (x, y) => `${n(x + dx)} ${n(y + dy)}`;
  let d = `M${xy(pts[0].x, pts[0].y)}`;
  for (let i = 1; i < pts.length - 1; i++) {
    const p = pts[i - 1], q = pts[i], s = pts[i + 1], a = Math.hypot(q.x - p.x, q.y - p.y), b = Math.hypot(s.x - q.x, s.y - q.y), r = Math.min(RAIO, a / 2, b / 2);
    if (!r) continue;
    d += `L${xy(q.x - ((q.x - p.x) / a) * r, q.y - ((q.y - p.y) / a) * r)}Q${xy(q.x, q.y)} ${xy(q.x + ((s.x - q.x) / b) * r, q.y + ((s.y - q.y) / b) * r)}`;
  }
  return `${d}L${xy(pts.at(-1).x, pts.at(-1).y)}`;
}
/* Todos os fios de um mesmo lugar: o canvas ou o interior de uma cápsula. ``fios``: [{ k, porta, a, b }]. Só refaz a conta quando algo mudou de lugar. */
const guardadas = new Map();
export function rotear(lugar, fios, blocos, parado = true) {
  const g = guardadas.get(lugar), chave = JSON.stringify([fios, blocos]);
  if (g && (g.chave === chave || !parado)) return g.rotas;
  const l = fios.map((f) => ({ k: f.k, porta: f.porta, pts: rota(f.a, f.b, blocos) })).filter((r) => r.pts);
  const rotas = Object.fromEntries(separar(l, blocos).map((r) => [r.k, r.pts]));
  guardadas.set(lugar, { chave, rotas });
  if (guardadas.size > 40) guardadas.delete(guardadas.keys().next().value);
  return rotas;
}
