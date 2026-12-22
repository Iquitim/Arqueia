/* Explorar um modelo de tabela: monte um caso, veja a resposta mudar e abra a conta. */
import { $, $$, esc, num, pct } from "../base.js";
import { barras, dispersao, matrizHtml, veredito } from "../graficos.js";
import { contaArvore, corClasse, verArvore } from "./arvore.js";
import { contaBayes, contaLinear, contaRede, contaVizinhos, nomeEntrada, verBayes, verLinear, verRede, verVizinhos } from "./metodos.js";
import { tira } from "./explorar.js";
import { F, frac, n, o, par, passo, simbolos, v } from "./formulas.js";

export const abas = () => [["ver", "Ver", "O desenho do modelo"], ["conta", "Conta", "A fórmula, com os números deste caso"], ["mapa", "Mapa", "A resposta para muitos casos de uma vez"], ["prova", "Prova", "Como ele se saiu em casos novos"]];
const VER = { arvore: verArvore, floresta: verArvore, boosting: verArvore, linear: verLinear, bayes: verBayes, vizinhos: verVizinhos, rede: verRede }, CONTA = { arvore: contaArvore, floresta: contaArvore, boosting: contaArvore, linear: contaLinear, bayes: contaBayes, vizinhos: contaVizinhos, rede: contaRede };

export function montar(s) {
  s.m.preparo.forEach((p) => { p.passo = p.tipo === "numero" ? passoDe(p) : 0; });
  s.peca = s.peca && s.m.pecas.some((p) => p.id === s.peca) ? s.peca : (s.m.pecas.find((p) => VER[p.tipo]) || s.m.pecas[0]).id;
  s.caso = comeco(s.m.preparo); s.arvore = 0;
  s.el.innerHTML = '<div class="ex-tabela"><aside class="ex-caso"></aside><section class="ex-palco"></section></div>';
  s.pintar = () => pintar(s);
  calcular(s, true);
}
/* Começa fora do caso típico, para já haver o que comparar. */
function comeco(pr) { const c = {}; for (const p of pr.slice(0, 3)) c[p.coluna] = p.tipo === "numero" ? Number((Math.round((p.meio + 0.35 * (p.max - p.meio)) / p.passo) * p.passo).toFixed(8)) : p.valores[1] ?? p.valores[0]; return c; }
const passoDe = (p) => { const f = p.max - p.min, inteiro = Number.isInteger(p.min) && Number.isInteger(p.max) && Number.isInteger(p.meio); return inteiro && f >= 3 ? 1 : 10 ** Math.floor(Math.log10(f / 60)); };
async function calcular(s, novo) {
  const vez = (s.vez = (s.vez || 0) + 1), r = await s.pede("caso", { caso: s.caso });
  if (!r || !s.vivo || vez !== s.vez) return;
  s.r = r; s.caso = r.caso;
  if (novo) formulario(s);
  resposta(s); await pintar(s);
}
function formulario(s) {
  const c = $(".ex-caso", s.el);
  c.innerHTML = `<div class="ex-resposta"></div><div class="linha entre"><h3>O caso</h3><button class="botao mini-b leve" data-tipico data-dica="Volta ao valor do meio de cada coluna">Caso típico</button></div><div class="pilha">${s.m.preparo.map((p, i) => (p.tipo === "numero" ? `<div class="campo"><label for="cx${i}"><span>${esc(p.coluna)}</span><output>${num(s.caso[p.coluna])}</output></label><input type="range" id="cx${i}" data-c="${i}" min="${p.min}" max="${p.max}" step="${p.passo}" value="${s.caso[p.coluna]}"></div>` : `<div class="campo"><label for="cx${i}">${esc(p.coluna)}</label><select id="cx${i}" data-c="${i}">${p.valores.map((q) => `<option ${q === s.caso[p.coluna] ? "selected" : ""}>${esc(q)}</option>`).join("")}</select></div>`)).join("")}</div>`;
  let t;
  $$("[data-c]", c).forEach((i) => { i.oninput = () => { const p = s.m.preparo[i.dataset.c], x = p.tipo === "numero" ? Number(i.value) : i.value; s.caso = { ...s.caso, [p.coluna]: x }; if (p.tipo === "numero") $("output", i.parentElement).textContent = num(x); clearTimeout(t); t = setTimeout(() => calcular(s), 50); }; });
  $("[data-tipico]", c).onclick = () => { s.caso = {}; calcular(s, true); };
}
function resposta(s) {
  const { r, m } = s, cl = m.classes, maior = Math.max(1e-9, ...r.pesa.map((q) => Math.abs(q.efeito))), bin = cl.length === 2, foco = bin ? m.foco : r.chances?.indexOf(Math.max(...r.chances));
  $(".ex-resposta", s.el).innerHTML = `<small class="sec">${esc(m.alvo)}</small><strong>${esc(typeof r.resposta === "number" ? num(r.resposta) : r.resposta)}</strong>${cl.length ? `<div class="ex-chances">${r.chances.map((p, i) => [p, i]).filter(([p]) => p > 0.004).map(([p, i]) => `<i style="flex:${p};background:${corClasse(i)}" data-dica="${esc(cl[i])}: ${pct(p)}"></i>`).join("")}</div><small>${pct(r.chances[foco])} de chance de ${esc(cl[foco])}${bin && Math.abs(m.corte - 0.5) > 1e-6 ? `. Responde ${esc(cl[foco])} a partir de ${num(100 * m.corte, 0)}%` : ""}</small>` : ""}
    <details ${s.pesaAberto === false ? "" : "open"}><summary>O que pesou neste caso</summary><div class="ex-pesa">${r.pesa.slice(0, 6).map((q) => `<div data-dica="Se ${esc(q.coluna)} fosse ${esc(typeof q.tipico === "number" ? num(q.tipico) : q.tipico)}, o valor típico, a resposta ${Math.abs(q.efeito) < 1e-4 ? "seria a mesma" : `mudaria ${cl.length ? `${num(Math.abs(100 * q.efeito), 1)} pontos` : num(Math.abs(q.efeito))}`}"><span>${esc(q.coluna)}</span><i><b class="${q.efeito < 0 ? "neg" : ""}" style="width:${(50 * Math.abs(q.efeito)) / maior}%"></b></i></div>`).join("")}</div>${r.pesa.every((q) => Math.abs(q.efeito) < 1e-9) ? "<p>Este é o caso típico. Mude um valor abaixo para ver o que pesa.</p>" : ""}<small class="sec">Comparado ao valor típico de cada coluna, uma por vez. Mostra o que o modelo usou, e não a causa no mundo real.</small></details>`;
  $("details", s.el).ontoggle = (e) => { s.pesaAberto = e.target.open; };
}
export async function pintar(s) {
  const p = $(".ex-palco", s.el);
  if (!s.r) return;
  const desce = p.scrollTop, vez = (s.vezP = (s.vezP || 0) + 1);
  if (s.aba === "mapa") { await mapa(s, p); return; }
  if (s.aba === "prova") { p.innerHTML = provaHtml(s.f); return; }
  const peca = s.m.pecas.find((q) => q.id === s.peca), chave = `${s.peca}/${s.arvore}`;
  if (s.desenhoDe !== chave) { const d = VER[peca.tipo] ? await s.pede("desenho", { peca: s.peca, arvore: s.arvore }) : null; if (vez !== s.vezP || !s.vivo) return; s.d = d; s.desenhoDe = chave; }
  const c = await s.pede("conta", { peca: s.peca, caso: s.caso });
  if (!c || vez !== s.vezP || !s.vivo) return;
  p.innerHTML = `${tira(s, s.peca)}<div class="ex-area"></div>`;
  const a = $(".ex-area", p), f = (s.aba === "ver" ? VER : CONTA)[peca.tipo];
  if (f) f(s, a, s.d, c); else simples(s, a, peca, c);
  $$("[data-peca]", p).forEach((b) => { b.onclick = () => { s.peca = b.dataset.peca; s.arvore = 0; pintar(s); }; });
  p.scrollTop = desce;
}

/* ---------------------------------------------------------------- peças de preparo */
function simples(s, el, p, c) {
  const nomes = []; s.m.preparo.forEach((q) => (q.tipo === "numero" ? nomes.push(q.coluna) : q.valores.forEach((x) => nomes.push(nomeEntrada({ coluna: q.coluna, valor: x })))));
  const tab = (cab, l) => `<div class="rolavel"><table class="compacta"><thead><tr>${cab.map((q, i) => `<th class="${i ? "num" : ""}">${q}</th>`).join("")}</tr></thead><tbody>${l.map((q) => `<tr>${q.map((x, i) => `<td class="${i ? "num" : ""}">${i ? num(x, 3) : esc(x)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  if (p.tipo === "colunas") el.innerHTML = `<p class="ex-guia">O modelo só entende números. Colunas de número entram como estão, e cada tipo vira uma coluna de sim (1) ou não (0).</p>${tab(["Entrada", "Valor"], nomes.map((q, i) => [q, c.original[i]]))}`;
  else if (p.tipo === "escala") {
    const i = c.sai.map(Math.abs).indexOf(Math.max(...c.sai.map(Math.abs)));
    el.innerHTML = (s.aba === "conta" ? passo(1, "Tirar a média e dividir pela variação", `Exemplo com ${esc(nomes[i])}:`, F(v("x′"), o("="), frac(`${v("x")}${o("−")}${v("μ")}`, v("σ")), o("="), frac(`${n(c.entra[i])}${o("−")}${n(c.media[i])}`, n(c.desvio[i])), o("="), n(c.sai[i])) + simbolos([[v("x"), "o valor original"], [v("μ"), "a média da coluna no estudo"], [v("σ"), "o desvio-padrão: o quanto a coluna costuma variar"]])) : '<p class="ex-guia">Depois desta peça, 0 quer dizer “na média”, 1 quer dizer “bem acima” e −1 “bem abaixo”, em qualquer coluna.</p>') + tab(["Entrada", "Antes", "Média", "Variação", "Depois"], nomes.map((q, j) => [q, c.entra[j], c.media[j], c.desvio[j], c.sai[j]]));
  } else if (p.tipo === "votacao") {
    const cl = s.m.classes, de = s.m.pecas.find((q) => q.id === s.peca).de, k = cl.length ? c.sai.indexOf(Math.max(...c.sai)) : 0;
    el.innerHTML = `<p class="ex-guia">Cada método dá o seu palpite, e a resposta é a média.</p>${tab(["Método", ...(cl.length ? cl.map(esc) : ["Palpite"])], [...de.map((q, i) => [s.nomes[q], ...c.partes[i]]), ["Média", ...c.sai]])}${F(v("resposta"), o("="), frac(c.partes.map((q, i) => (i ? o("+") : "") + n(q[k], 3)).join(""), n(de.length, 0)), o("="), n(c.sai[k], 3))}`;
  } else {
    const cl = s.m.classes, bin = cl.length === 2, f = s.m.foco;
    if (!cl.length) { el.innerHTML = `<p class="ex-guia">Para números, a decisão só entrega o valor.</p><p class="grande-n">${num(c.sai[0])}</p>`; return; }
    el.innerHTML = bin ? `<p class="ex-guia">A chance vira resposta quando passa do corte, que você escolhe no canvas.</p><div class="ex-corte"><i style="width:${100 * c.sai[f]}%"></i><b style="left:${100 * s.m.corte}%"><span>corte ${num(100 * s.m.corte, 0)}%</span></b></div>${F(v("chance"), par(`<mtext>${esc(cl[f])}</mtext>`), o("="), `<mtext>${pct(c.sai[f])}</mtext>`, o(c.sai[f] >= s.m.corte ? "≥" : "<"), `<mtext>${num(100 * s.m.corte, 0)}%</mtext>`)}<p>Resposta: <b>${esc(s.r.resposta)}</b>.</p><p class="sec">Baixe o corte se deixar passar um ${esc(cl[f])} custa caro. Suba se um alarme falso custa caro.</p>` : `<p class="ex-guia">Fica com a resposta de maior chance.</p>${barras(cl.map((q, i) => [q, c.sai[i]]).sort((a, b) => b[1] - a[1]))}`;
  }
}

/* ---------------------------------------------------------------- mapa de respostas */
async function mapa(s, el) {
  const pr = s.m.preparo, nums = pr.filter((p) => p.tipo === "numero"), topo = s.r.pesa.map((q) => q.coluna);
  s.mx ??= (nums[0] || pr[0]).coluna; s.my ??= (nums[1] || pr.find((p) => p.coluna !== s.mx))?.coluna || "";
  if (s.my === s.mx) s.my = "";
  const vez = s.vezP, r = await s.pede("mapa", { x: s.mx, y: s.my || null, caso: s.caso });
  if (!r || !s.vivo || s.aba !== "mapa" || vez !== s.vezP) return;
  const cl = r.classes, multi = cl.length > 2, W = 720, H = r.y ? 440 : 90, M = { l: 90, r: 14, t: 10, b: 40 }, nx = r.x.length, ny = r.y ? r.y.length : 1, lx = (W - M.l - M.r) / nx, ly = (H - M.t - M.b) / ny, a = Math.min(...r.z), b = Math.max(...r.z);
  const cor = (z) => { if (multi) return [corClasse(z), 0.6]; if (cl.length) { const f = z >= s.m.corte; return [corClasse(f ? r.foco : 1 - r.foco), 0.12 + 0.75 * Math.min(1, Math.abs(z - s.m.corte) / Math.max(s.m.corte, 1 - s.m.corte))]; } return ["var(--serie-1)", 0.06 + (0.9 * (z - a)) / (b - a || 1)]; };
  const lugar = (vs, q, t) => (typeof vs[0] === "number" ? (Number(q) - vs[0]) / (vs.at(-1) - vs[0] || 1) * (t - 1) + 0.5 : vs.indexOf(q) + 0.5), px = M.l + lugar(r.x, s.caso[s.mx], nx) * lx, py = r.y ? H - M.b - lugar(r.y, s.caso[s.my], ny) * ly : H - M.b - ly / 2;
  const eixo = (vs, k) => (typeof vs[0] === "number" ? [0, 0.25, 0.5, 0.75, 1].map((f) => [Math.round(f * (vs.length - 1)), num(vs[Math.round(f * (vs.length - 1))], 1)]) : vs.map((q, i) => [i, String(q).slice(0, k)]));
  const opc = (v0, vazio) => `${vazio ? '<option value="">nada</option>' : ""}${pr.map((p) => `<option ${p.coluna === v0 ? "selected" : ""}>${esc(p.coluna)}</option>`).join("")}`;
  el.innerHTML = `<p class="ex-guia">Cada quadradinho é um caso diferente. ${multi ? "A cor é a resposta." : cl.length ? "A cor é a resposta, e quanto mais forte, mais certeza." : "Quanto mais forte, maior a resposta."} O ponto é o seu caso. Clique no mapa para mudá-lo.</p><div class="linha"><label class="linha junta">Na horizontal <select class="curta" data-mx>${opc(s.mx)}</select></label><label class="linha junta">Na vertical <select class="curta" data-my>${opc(s.my, true)}</select></label><span class="legenda">${cl.slice(0, 6).map((c, i) => `<span><i class="quad" style="background:${corClasse(i)}"></i>${esc(c)}</span>`).join("")}</span></div>
    <svg class="grafico mapa" viewBox="0 0 ${W} ${H}" role="img" aria-label="Respostas por ${esc(s.mx)}${s.my ? ` e ${esc(s.my)}` : ""}">${r.z.map((z, k) => { const i = k % nx, j = Math.floor(k / nx), [c, op] = cor(z); return `<rect x="${(M.l + i * lx).toFixed(1)}" y="${(H - M.b - (j + 1) * ly).toFixed(1)}" width="${(lx + 0.3).toFixed(1)}" height="${(ly + 0.3).toFixed(1)}" fill="${c}" opacity="${op.toFixed(2)}"/>`; }).join("")}<circle cx="${px}" cy="${py}" r="8" fill="var(--texto)" stroke="var(--painel)" stroke-width="3"/>${eixo(r.x, 11).map(([i, t]) => `<text x="${M.l + (i + 0.5) * lx}" y="${H - 22}" text-anchor="middle">${esc(t)}</text>`).join("")}${r.y ? eixo(r.y, 12).map(([i, t]) => `<text x="${M.l - 8}" y="${H - M.b - (i + 0.5) * ly + 4}" text-anchor="end">${esc(t)}</text>`).join("") : ""}<text class="forte" x="${W - M.r}" y="${H - 4}" text-anchor="end">${esc(s.mx)}</text>${r.y ? `<text class="forte" x="${M.l + 6}" y="${M.t + 14}">${esc(s.my)}</text>` : ""}</svg><p class="sec">As outras colunas ficam como no seu caso.${topo[0] && ![s.mx, s.my].includes(topo[0]) ? ` Neste caso, ${esc(topo[0])} é a que mais pesa: experimente pôr no mapa.` : ""}</p>`;
  $("[data-mx]", el).onchange = (e) => { s.mx = e.target.value; pintar(s); }; $("[data-my]", el).onchange = (e) => { s.my = e.target.value; pintar(s); };
  $(".mapa", el).onclick = (e) => { const q = e.currentTarget.getBoundingClientRect(), i = Math.floor((((e.clientX - q.left) / q.width) * W - M.l) / lx), j = Math.floor((H - M.b - ((e.clientY - q.top) / q.height) * H) / ly); if (i < 0 || i >= nx || j < 0 || j >= ny) return; const ajusta = (c, x) => { const p = pr.find((k) => k.coluna === c); return p.tipo === "numero" ? Number((Math.round(x / p.passo) * p.passo).toFixed(8)) : x; }; s.caso = { ...s.caso, [s.mx]: ajusta(s.mx, r.x[i]), ...(r.y ? { [s.my]: ajusta(s.my, r.y[j]) } : {}) }; calcular(s, true); };
}

/* ---------------------------------------------------------------- prova */
/* Também aparece no painel Resultados. */
export function provaHtml(f) {
  const md = f.medidas, cl = f.modelo.classes;
  return `<div class="ex-prova"><p class="ex-guia">${num(md.ajuste, 0)} casos que o modelo não viu enquanto aprendia. Foi com eles que esta nota foi dada.</p>${veredito(f.leitura)}${md.matriz ? `<h3>Onde ele acerta e onde confunde</h3>${matrizHtml(cl, cl, md.matriz)}<p class="sec">A diagonal verde são acertos. Fora dela, cada número é um tipo de engano.</p>` : `<h3>Real contra previsto</h3>${dispersao(md.pares, 560, 380)}<p class="sec">Perto da linha tracejada, acertou. O modelo explica ${num(100 * md.r2, 0)}% da variação.</p>`}<p>Na prova final, com outros casos guardados até o fim: <b>${md.matriz ? `${num(md.final, 1)}% de acerto` : `erro médio de ${num(md.final)}`}</b>.</p></div>`;
}
