/* Árvores: dendrograma que se abre e fecha, floresta votando e árvores que se corrigem. */
import { $, $$, esc, num, pct, plural } from "../base.js";
import { Palco } from "./palco.js";
import { barras, marcas } from "../graficos.js";
import { F, frac, n, o, par, passo, simbolos, somar, somaEm, sub, sup, tx, v } from "./formulas.js";

export const CORES = ["var(--serie-1)", "var(--serie-2)", "var(--cat-entrada)", "var(--cat-processamento)", "var(--cat-saida)", "var(--borda-forte)"];
export const corClasse = (i) => CORES[Math.min(i, CORES.length - 1)];
const L = 168, A = 62, VX = 16, VY = 46;
export function pergunta(d, a, i) { const e = d.entradas[a.col[i]]; return e.valor === null ? `${e.coluna} até ${num(a.corte[i])}?` : `${e.coluna} é ${e.valor}?`; }
/* O “sim” fica sempre à esquerda. Nas colunas de tipo, sim é o lado direito da conta (0 ou 1). */
const lados = (d, a, i) => (d.entradas[a.col[i]].valor === null ? [a.esq[i], a.dir[i]] : [a.dir[i], a.esq[i]]);
const pais = (a) => { const p = {}; a.esq.forEach((q, i) => { if (q >= 0) { p[q] = i; p[a.dir[i]] = i; } }); return p; };
export function caminho(a, ponta) { const p = pais(a), l = [ponta]; while (p[l[0]] !== undefined) l.unshift(p[l[0]]); return l; }
function resposta(d, val) { if (d.tarefa === "classificar" && val.length > 1) { const i = val.indexOf(Math.max(...val)); return [d.classes[i], pct(val[i]), corClasse(i)]; } return [num(val[0]), "", "var(--serie-1)"]; }

function desenhar(s, palco, d, ponta) {
  const a = d.arvore, abertos = s.abertos, trilha = new Set(caminho(a, ponta)), pos = {}, itens = [];
  let x = 0, fundo = 0;
  (function ir(i, y) {
    fundo = Math.max(fundo, y);
    const f = a.esq[i] >= 0 && a.esq[i] < a.esq.length && abertos.has(i) ? lados(d, a, i) : [];
    f.forEach((q) => ir(q, y + 1));
    pos[i] = [f.length ? (pos[f[0]][0] + pos[f[1]][0]) / 2 : (x += L + VX) - L - VX, y * (A + VY)];
    itens.push([i, f]);
  })(0, 0);
  const total = a.n[0], fios = [], caixas = [];
  for (const [i, f] of itens) {
    const [px, py] = pos[i], ehPonta = a.esq[i] < 0, no = trilha.has(i), val = a.valor[i], [r, c, cor] = resposta(d, val), mist = d.tarefa === "classificar" && val.length > 1;
    f.forEach((q, k) => { const [fx, fy] = pos[q], g = 1.5 + 11 * Math.sqrt(a.n[q] / total); fios.push(`<path class="ar-fio${trilha.has(q) ? " eu" : ""}" d="M${px + L / 2} ${py + A}C${px + L / 2} ${py + A + VY * 0.6} ${fx + L / 2} ${fy - VY * 0.6} ${fx + L / 2} ${fy}" style="stroke-width:${g.toFixed(1)}"/><text class="ar-lado${trilha.has(q) ? " eu" : ""}" x="${(px + fx) / 2 + L / 2 + (k ? 8 : -8)}" y="${(py + A + fy) / 2 + 4}" text-anchor="${k ? "start" : "end"}">${k ? "não" : "sim"}</text>`); });
    let bx = px + 10; const bl = L - 20;
    const faixa = mist ? val.map((p, k) => { const w = p * bl, h = w > 0.5 ? `<rect x="${bx}" y="${py + A - 13}" width="${Math.max(0, w - 1)}" height="6" rx="2" fill="${corClasse(k)}"/>` : ""; bx += w; return h; }).join("") : "";
    const cheio = ehPonta ? `${r}` : pergunta(d, a, i), curto = cheio.length > 25 ? `${cheio.slice(0, 24)}…` : cheio;
    caixas.push(`<g class="ar-no${ehPonta ? " ponta" : ""}${no ? " eu" : ""}${abertos.has(i) ? " aberto" : ""}" data-no="${i}" ${ehPonta ? "" : `tabindex="0" role="button" aria-expanded="${abertos.has(i)}"`} aria-label="${esc(cheio)}, ${a.n[i]} casos" data-dica="${esc(cheio)} ${plural(a.n[i], "caso de estudo", "casos de estudo")}${mist ? `: ${val.map((p, k) => `${esc(d.classes[k])} ${pct(p)}`).join(", ")}` : `, em média ${num(val[0])}`}"><rect x="${px}" y="${py}" width="${L}" height="${A}" rx="${ehPonta ? 20 : 10}" ${ehPonta ? `style="stroke:${cor}"` : ""}/><text class="ar-t" x="${px + L / 2}" y="${py + 21}" text-anchor="middle">${esc(curto)}</text><text class="ar-s" x="${px + L / 2}" y="${py + 38}" text-anchor="middle">${plural(a.n[i], "caso", "casos")}${ehPonta && c ? `, ${c}` : ""}</text>${faixa}${!ehPonta && !abertos.has(i) ? `<circle class="ar-mais" cx="${px + L / 2}" cy="${py + A}" r="9"/><path class="ar-cruz" d="M${px + L / 2 - 4} ${py + A}h8M${px + L / 2} ${py + A - 4}v8"/>` : ""}</g>`);
  }
  palco.por(fios.join("") + caixas.join(""), Math.max(L, x - VX), (fundo + 1) * (A + VY) - VY);
}
/* Monta o dendrograma com os botões. ``s.abertos`` vale enquanto a árvore for a mesma. */
export function dendrograma(el, s, d, ponta) {
  const a = d.arvore, dentro = a.esq.map((q, i) => (q >= 0 ? i : -1)).filter((i) => i >= 0), chave = `${d.qual}/${s.peca}`;
  const ate = (nivel) => { const r = new Set(); (function ir(i, y) { if (a.esq[i] < 0 || y >= nivel || a.esq[i] >= a.esq.length) return; r.add(i); ir(a.esq[i], y + 1); ir(a.dir[i], y + 1); })(0, 0); return r; };
  if (s.arvoreDe !== chave) { s.arvoreDe = chave; s.abertos = ate(3); }
  for (const i of caminho(a, ponta)) if (a.esq[i] >= 0) s.abertos.add(i);
  el.innerHTML = `<div class="ex-ferramentas"><button class="botao mini-b" data-ar="tudo">Abrir tudo</button><button class="botao mini-b" data-ar="caminho">Só o caminho do caso</button><button class="botao mini-b" data-ar="nada">Recolher tudo</button><span class="legenda">${d.classes.length ? d.classes.slice(0, 6).map((c, i) => `<span><i class="quad" style="background:${corClasse(i)}"></i>${esc(c)}</span>`).join("") : ""}<span>Fio mais grosso: mais casos</span></span></div><div class="ar-palco"></div>`;
  const palco = new Palco($(".ar-palco", el), "Árvore de decisão"), pinta = (ajusta) => {
    desenhar(s, palco, d, ponta); if (ajusta) palco.ajustar();
    $$("[data-no]", palco.g).forEach((g) => { const i = Number(g.dataset.no); if (a.esq[i] < 0) return; const abre = () => { if (palco.andou) { palco.andou = false; return; } if (s.abertos.has(i)) s.abertos.delete(i); else s.abertos.add(i); pinta(false); $(`[data-no="${i}"]`, palco.g)?.focus({ preventScroll: true }); }; g.onclick = abre; g.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); palco.andou = false; abre(); } }; });
  };
  $$("[data-ar]", el).forEach((b) => { b.onclick = () => { s.abertos = b.dataset.ar === "tudo" ? new Set(dentro) : b.dataset.ar === "nada" ? new Set() : new Set(caminho(a, ponta).filter((i) => a.esq[i] >= 0)); pinta(true); }; });
  pinta(true);
  if (d.arvore.cortada) el.insertAdjacentHTML("beforeend", '<p class="aviso-texto">A árvore é grande demais para desenhar inteira. Aparecem os primeiros 600 pontos.</p>');
}

/* ---------------------------------------------------------------- ver */
export function verArvore(s, el, d, c) {
  const t = c.pontas[d.qual];
  if (d.tipo === "arvore") { el.innerHTML = '<p class="ex-guia">Comece no topo e siga as respostas até uma ponta. O caminho roxo é o do caso à esquerda. Clique em uma pergunta para abrir ou fechar o que vem depois dela.</p><div class="ex-arvore"></div>'; dendrograma($(".ex-arvore", el), s, d, t); return; }
  const cl = d.classes, voto = (q) => (cl.length ? q.indexOf(Math.max(...q)) : null), sel = (i) => { s.arvore = i; s.pintar(); };
  if (d.tipo === "floresta") {
    const vs = c.votos.map((q) => (cl.length ? voto(q) : q[0])), m = cl.length ? 0 : Math.max(...vs), mi = cl.length ? 0 : Math.min(...vs);
    const conta = cl.map((q, i) => [q, vs.filter((x) => x === i).length, i]).filter((q) => q[1]).sort((a, b) => b[1] - a[1]);
    el.innerHTML = `<p class="ex-guia">${cl.length ? `Cada quadrado é uma árvore, com a cor da resposta dela para este caso. ${conta.map(([q, k]) => `<b>${k}</b> dizem ${esc(q)}`).join(", ")}.` : `Cada coluna é o palpite de uma árvore. A resposta é a média de todas: <b>${num(c.sai[0])}</b>.`} Clique em uma para abrir o desenho dela.</p><div class="ex-floresta">${vs.map((q, i) => `<button aria-pressed="${i === d.qual}" data-arv="${i}" style="${cl.length ? `--c:${corClasse(q)}` : `--c:var(--serie-1);--h:${15 + (85 * (q - mi)) / (m - mi || 1)}%`}" class="${cl.length ? "" : "alt"}" aria-label="Árvore ${i + 1}" data-dica="Árvore ${i + 1}: ${cl.length ? `${esc(cl[q])}, ${pct(c.votos[i][q])}` : num(q)}"></button>`).join("")}</div><h3>Árvore ${d.qual + 1} de ${d.quantas}</h3><div class="ex-arvore"></div>`;
  } else {
    const k = c.soma[0].length, foco = k > 1 ? c.sai.indexOf(Math.max(...c.sai)) : 0, ys = c.soma.map((q) => q[foco]), W = 760, H = 170, a = Math.min(...ys), b = Math.max(...ys), x = (i) => 46 + (i / Math.max(1, ys.length - 1)) * (W - 60), y = (q) => 10 + (1 - (q - a) / (b - a || 1)) * (H - 34), r = Math.floor(d.qual / k);
    el.innerHTML = `<p class="ex-guia">A conta começa em ${num(ys[0])}, igual para todos os casos, e cada árvore pequena corrige um pouco. Clique na curva para ver a árvore daquela correção.</p><svg class="grafico ex-soma" viewBox="0 0 ${W} ${H}" role="img" aria-label="A soma depois de cada correção">${marcas(a, b, 3).map((q) => `<line class="grade-l" x1="46" x2="${W - 14}" y1="${y(q)}" y2="${y(q)}"/><text x="40" y="${y(q) + 4}" text-anchor="end">${num(q)}</text>`).join("")}<polyline points="${ys.map((q, i) => `${x(i).toFixed(1)},${y(q).toFixed(1)}`).join(" ")}" fill="none" stroke="var(--serie-1)" stroke-width="2.4"/><line class="ref" x1="${x(r + 1)}" x2="${x(r + 1)}" y1="6" y2="${H - 24}"/><circle cx="${x(r + 1)}" cy="${y(ys[r + 1])}" r="5" fill="var(--serie-1)"/><text x="46" y="${H - 6}">início</text><text x="${W - 14}" y="${H - 6}" text-anchor="end">${ys.length - 1} correções</text></svg><div class="linha"><h3>Correção ${r + 1} de ${ys.length - 1}</h3><input type="range" min="1" max="${ys.length - 1}" value="${r + 1}" aria-label="Correção" class="ex-faixa"><span class="sec">Esta somou ${num(ys[r + 1] - ys[r], 3)}.</span></div><div class="ex-arvore"></div>`;
    const ir = (i) => sel(Math.max(0, Math.min(ys.length - 2, i)) * k + foco);
    $(".ex-soma", el).onclick = (e) => { const q = e.currentTarget.getBoundingClientRect(); ir(Math.round((((e.clientX - q.left) / q.width) * W - 46) / (W - 60) * (ys.length - 1)) - 1); };
    $(".ex-faixa", el).onchange = (e) => ir(Number(e.target.value) - 1);
  }
  $$("[data-arv]", el).forEach((b) => { b.onclick = () => sel(Number(b.dataset.arv)); });
  dendrograma($(".ex-arvore", el), s, d, t);
}

/* ---------------------------------------------------------------- conta */
export function contaArvore(s, el, d, c) {
  const a = d.arvore, p = caminho(a, c.pontas[d.qual]), fim = p.at(-1), val = a.valor[fim], cl = d.classes;
  const desce = `<ol class="conta-lista">${p.slice(0, -1).map((i) => { const e = d.entradas[a.col[i]], orig = c.original[a.col[i]], sim = e.valor === null ? orig <= a.corte[i] : orig > 0.5; return `<li><b>${esc(pergunta(d, a, i))}</b> <span>${e.valor === null ? `${num(orig)} ${sim ? "≤" : ">"} ${num(a.corte[i])}` : sim ? "é" : "não é"}</span> <em class="${sim ? "sim" : "nao"}">${sim ? "sim" : "não"}</em></li>`; }).join("") || "<li>Esta árvore não faz perguntas: responde o mesmo para todos.</li>"}</ol>`;
  const kk = cl.length ? c.sai.indexOf(Math.max(...c.sai)) : 0, ponta = cl.length && val.length > 1 ? `${F(v("chance"), par(tx(cl[kk])), o("="), frac(tx(`casos de ${cl[kk]} na ponta`), tx("casos na ponta")), o("="), frac(n(Math.round(val[kk] * a.n[fim]), 0), n(a.n[fim], 0)), o("="), tx(pct(val[kk])))}${barras(cl.map((q, i) => [q, val[i]]).sort((x, y) => y[1] - x[1]))}` : F(v("valor da ponta"), o("="), n(val[0], 4));
  const q = [passo(1, d.tipo === "arvore" ? "Descer a árvore" : `Descer cada árvore. Esta é a ${d.qual + 1}`, "Cada pergunta compara uma coluna do caso com um corte que a árvore aprendeu.", desce), passo(2, "Ler a ponta", `Neste ponto pararam ${plural(a.n[fim], "caso", "casos")} do estudo. ${d.tipo === "boosting" ? "O valor é a correção que esta árvore sugere." : "A resposta é o que aconteceu com eles."}`, ponta)];
  if (d.tipo === "floresta") {
    const i = cl.length ? c.sai.indexOf(Math.max(...c.sai)) : 0, vs = c.votos.map((x) => x[i]);
    q.push(passo(3, "Tirar a média", `Faz-se a média do que as ${d.quantas} árvores disseram${cl.length ? ` para ${esc(cl[i])}` : ""}.`, F(v("resposta"), o("="), frac(n(1, 0), n(d.quantas, 0)), somaEm(v("árvores")), v("voto"), o("="), frac(somar(vs, 4), n(d.quantas, 0)), o("="), cl.length ? tx(pct(c.sai[i])) : n(c.sai[0]))));
  } else if (d.tipo === "boosting") {
    const k = c.soma[0].length, f = k > 1 ? c.sai.indexOf(Math.max(...c.sai)) : 0, passos = c.soma.slice(1).map((x, i) => x[f] - c.soma[i][f]), z = c.soma.at(-1)[f];
    q.push(passo(3, "Somar todas as correções", `Cada árvore entra com só ${num(d.passo * 100, 0)}% da sua força, para não exagerar.`, F(v("z"), o("="), n(c.soma[0][f]), o("+"), n(d.passo), o("·"), somaEm(v("árvores")), v("correção"), o("="), n(c.soma[0][f]), o("+"), `<mrow>${somar(passos, 4)}</mrow>`, o("="), n(z))));
    if (cl.length === 2 && k === 1) q.push(sigma(4, z, cl[1], c.sai[1]));
    else if (cl.length) q.push(passo(4, "Virar chance", "Cada resposta tem a sua soma. A função softmax as transforma em chances que somam 100%.", barras(cl.map((x, i) => [x, c.sai[i]]).sort((x, y) => y[1] - x[1]))));
  }
  el.innerHTML = q.join("");
}
export const sigma = (i, z, classe, p) => passo(i, "Virar chance", `A curva em S leva qualquer número para um valor entre 0 e 1, que se lê como chance de ${esc(classe)}.`, F(v("σ"), o("("), v("z"), o(")"), o("="), frac(n(1, 0), `${n(1, 0)}${o("+")}${sup(v("e"), `${o("−")}${v("z")}`)}`), o("="), frac(n(1, 0), `${n(1, 0)}${o("+")}${sup(v("e"), n(-z))}`), o("="), tx(pct(p))) + simbolos([[v("z"), "a soma feita no passo anterior"], [v("e"), "2,718…, a base dos logaritmos naturais"], [sub(v("σ"), ""), "a curva em S, chamada sigmoide ou função logística"]]));
