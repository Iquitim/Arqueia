/* Gráficos pequenos e os elementos que se repetem: veredito, curva de treino, série, dispersão, barras. */
import { esc, num, pct, tema } from "./base.js";

export const veredito = (l) => `<div class="veredito n${l.nivel}"><strong>${esc(l.placar[0].toUpperCase() + l.placar.slice(1))}</strong><span>${esc(l.titulo)}. ${esc(l.basico)}</span></div>${l.notas.map((n) => `<p class="aviso-texto">${esc(n)}</p>`).join("")}`;
export const mostraPedaco = (p) => (p === " " ? "␣" : p === "\n" ? "fim da linha" : p === "\ufffd" ? "desconhecido" : esc(p));
/* [nome, chance, chance antes do corte]. Quem o top-k ou o top-p tirou aparece riscado, com a chance que tinha. */
export const barras = (itens, classe = "") => `<div class="barras ${classe}">${itens.map(([t, p, antes], i) => { const fora = !p && antes > 0; return `<div class="barra${i === 0 ? " topo" : ""}${fora ? " cortada" : ""}" ${fora ? `data-dica="Cortado do sorteio. Tinha ${pct(antes)}"` : ""}><span>${mostraPedaco(t)}</span><i><b style="width:${Math.max(1, (fora ? antes : p) * 100)}%"></b></i><em>${fora ? "fora" : pct(p)}</em></div>`; }).join("")}</div>`;
const linha = (ps, cor, g = 2.2, extra = "") => (ps.length ? `<polyline points="${ps.map(([a, b]) => `${a.toFixed(1)},${b.toFixed(1)}`).join(" ")}" fill="none" stroke="${cor}" stroke-width="${g}" stroke-linejoin="round" stroke-linecap="round" ${extra}/>` : "");
/* Marcas redondas para um eixo. */
export function marcas(a, b, n = 4) {
  if (!(b > a)) return [a];
  const p = 10 ** Math.floor(Math.log10((b - a) / n)), e = [1, 2, 5, 10].map((k) => k * p).find((k) => (b - a) / k <= n + 0.5) || 10 * p, out = [];
  for (let v = Math.ceil(a / e - 1e-9) * e; v <= b + e * 1e-6; v += e) out.push(Math.abs(v) < e * 1e-6 ? 0 : v);
  return out;
}

/* Erro no estudo e na prova, com o básico como referência. */
export function curvaTreino({ estudo, prova, basico, total }, W = 640, H = 200) {
  const M = { t: 14, r: 116, b: 22, l: 38 }, fim = Math.max(1, total || prova.at(-1)?.[0] || estudo.at(-1)?.[0] || 1), topo = Math.max((basico || 1) * 1.3, prova[0]?.[1] || 0, 0.1), x = (i) => M.l + (i / fim) * (W - M.l - M.r), y = (v) => M.t + (1 - Math.min(v, topo) / topo) * (H - M.t - M.b);
  let m = estudo[0]?.[1] ?? 0;
  const s = estudo.map(([i, v]) => { m += (v - m) / 10; return [i, m]; }), salto = Math.max(1, Math.floor(s.length / 260)), pe = s.filter((_, i) => i % salto === 0 || i === s.length - 1), a = pe.at(-1), b = prova.at(-1);
  let ya = a ? y(a[1]) : 0, yb = b ? y(b[1]) : 0;
  if (a && b && Math.abs(ya - yb) < 15) { if (ya > yb) ya = yb + 15; else yb = ya + 15; }
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Erro durante o treino${b ? `: prova em ${num(b[1])}, básico em ${num(basico)}` : ""}">${marcas(0, topo, 3).map((k) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(k)}" y2="${y(k)}"/><text x="${M.l - 7}" y="${y(k) + 4}" text-anchor="end">${num(k, 1)}</text>`).join("")}
    ${basico ? `<line class="ref" x1="${M.l}" x2="${W - M.r}" y1="${y(basico)}" y2="${y(basico)}"/><text x="${W - M.r - 4}" y="${y(basico) - 6}" text-anchor="end">básico: só o token anterior</text>` : ""}${linha(pe.map(([i, v]) => [x(i), y(v)]), "var(--serie-1)")}${linha(prova.map(([i, v]) => [x(i), y(v)]), "var(--serie-2)")}
    ${a ? `<circle cx="${x(a[0])}" cy="${y(a[1])}" r="4" fill="var(--serie-1)"/><text x="${x(a[0]) + 9}" y="${ya + 4}">Estudo ${num(a[1])}</text>` : ""}${b ? `<circle cx="${x(b[0])}" cy="${y(b[1])}" r="4" fill="var(--serie-2)"/><text x="${x(b[0]) + 9}" y="${yb + 4}">Prova ${num(b[1])}</text>` : ""}
    <text x="${M.l}" y="${H - 5}">início</text><text x="${W - M.r}" y="${H - 5}" text-anchor="end">${num(fim, 0)} passos</text></svg>`;
}

/* Passado, previsão feita sem ver o futuro, e os próximos períodos com a faixa provável. */
export function graficoSerie(m, W = 640, H = 210, ultimos = 60) {
  const n = m.y.length, de = Math.max(0, n - ultimos), h = m.frente?.length || 0, M = { l: 44, r: 12, t: 12, b: 24 }, real = m.y.slice(de), prev = (m.prev || []).slice(de), alto = (m.frente || []).map((v, i) => v + m.faixas[i]), baixo = (m.frente || []).map((v, i) => v - m.faixas[i]);
  const todos = [...real, ...prev, ...alto, ...baixo].filter((v) => v !== null), a = Math.min(...todos), b = Math.max(...todos), f = (b - a) * 0.06 || 1, x = (i) => M.l + ((i - de) / Math.max(1, n + h - 1 - de)) * (W - M.l - M.r), y = (v) => M.t + (1 - (v - a + f) / (b - a + 2 * f)) * (H - M.t - M.b);
  const pts = (l, ini) => l.map((v, i) => [x(ini + i), y(v)]), area = h ? [[x(n - 1), y(m.y[n - 1])], ...pts(alto, n), ...pts(baixo, n).reverse()] : [];
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Valores, previsões e próximos períodos">${marcas(a, b, 4).map((k) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(k)}" y2="${y(k)}"/><text x="${M.l - 6}" y="${y(k) + 4}" text-anchor="end">${num(k, 1)}</text>`).join("")}
    ${h ? `<polygon points="${area.map((q) => q.map((v) => v.toFixed(1)).join()).join(" ")}" fill="var(--serie-1)" opacity=".16"/><line class="ref" x1="${x(n - 0.5)}" x2="${x(n - 0.5)}" y1="${M.t}" y2="${H - M.b}"/>` : ""}
    ${linha(pts(real, de), "var(--serie-2)", 1.8)}${linha(pts(prev, de), "var(--serie-1)", 1.8, 'opacity=".75"')}${h ? linha([[x(n - 1), y(m.y[n - 1])], ...pts(m.frente, n)], "var(--serie-1)", 2.6) : ""}
    ${real.map((v, i) => `<rect x="${x(de + i) - 4}" y="${M.t}" width="8" height="${H - M.t - M.b}" fill="transparent" data-dica="${esc(m.nomes[de + i])}: foi ${num(v)}${prev[i] === undefined ? "" : `, previsto ${num(prev[i])}`}"/>`).join("")}${(m.frente || []).map((v, i) => `<circle cx="${x(n + i)}" cy="${y(v)}" r="3.6" fill="var(--serie-1)" data-dica="${esc(m.nomes_frente[i])}: ${num(v)}, provável de ${num(baixo[i])} a ${num(alto[i])}"/>`).join("")}
    <text x="${M.l}" y="${H - 6}">${esc(m.nomes[de])}</text>${h ? `<text x="${W - M.r}" y="${H - 6}" text-anchor="end">${esc(m.nomes_frente.at(-1))}</text>` : ""}</svg>`;
}
export const legendaSerie = '<div class="legenda"><span><i style="background:var(--serie-2)"></i>O que aconteceu</span><span><i style="background:var(--serie-1)"></i>Previsão</span><span><i class="mancha"></i>Faixa provável, 8 em cada 10</span></div>';

/* Cor de um número: roxo para positivo, laranja para negativo, e mais forte quanto maior. */
export function cores() {
  const e = tema() === "escuro", f = e ? [40, 29, 56] : [243, 239, 249], p = e ? [184, 132, 255] : [109, 40, 217], n = e ? [232, 152, 58] : [180, 83, 9];
  return (v) => { const q = Math.max(-1, Math.min(1, v)), a = Math.sqrt(Math.abs(q)), c = q > 0 ? p : n; return f.map((x, k) => Math.round(x + (c[k] - x) * a)); };
}
export function pintarFaixa(cv, dados, linhas, colunas, escala) {
  cv.width = colunas; cv.height = linhas;
  const g = cv.getContext("2d"), im = g.createImageData(colunas, linhas), cor = cores(), m = escala || Math.max(1e-9, ...dados.map(Math.abs));
  for (let i = 0; i < linhas * colunas; i++) { const c = cor((dados[i] ?? 0) / m); im.data.set([...c, 255], i * 4); }
  g.putImageData(im, 0, 0);
}
export const matrizHtml = (linhas, colunas, m, comum) => { const max = Math.max(1, ...m.flat()); return `<table class="compacta matriz"><thead><tr><th>Era ↓ &nbsp; Disse →</th>${colunas.map((c) => `<th class="num">${esc(c)}</th>`).join("")}</tr></thead><tbody>${m.map((l, i) => `<tr><th>${esc(linhas[i])}</th>${l.map((v, j) => `<td class="num ${i === j ? "acerto" : v ? "engano" : ""}" style="--f:${(v / max).toFixed(2)}">${num(v, 0)}</td>`).join("")}</tr>`).join("")}</tbody></table>${comum || ""}`; };
export function dispersao(pares, W = 340, H = 250) {
  const t = pares.flat(), a = Math.min(...t), b = Math.max(...t), M = { l: 50, r: 10, t: 8, b: 34 }, k = (v) => (v - a) / (b - a || 1), x = (v) => M.l + k(v) * (W - M.l - M.r), y = (v) => H - M.b - k(v) * (H - M.t - M.b);
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Valor real contra valor previsto">${marcas(a, b, 3).map((v) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(v)}" y2="${y(v)}"/><text x="${M.l - 6}" y="${y(v) + 4}" text-anchor="end">${num(v, 0)}</text><text x="${x(v)}" y="${H - 18}" text-anchor="middle">${num(v, 0)}</text>`).join("")}<line class="ref" x1="${x(a)}" y1="${y(a)}" x2="${x(b)}" y2="${y(b)}"/>${pares.map(([r, p]) => `<circle cx="${x(r)}" cy="${y(p)}" r="3" fill="var(--serie-1)" opacity=".6" data-dica="Era ${num(r)}, previu ${num(p)}"/>`).join("")}<text x="${W - M.r}" y="${H - 3}" text-anchor="end">valor real</text><text x="${M.l + 4}" y="${M.t + 9}">previsto</text></svg>`;
}
