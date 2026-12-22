/* Fórmulas em MathML, com cada símbolo explicado. O navegador desenha sem biblioteca. */
import { esc, num } from "../base.js";

const no = (t) => (...f) => `<${t}>${f.map(e1).join("")}</${t}>`;
const e1 = (x) => (typeof x === "number" ? n(x) : String(x));
export const v = (t) => `<mi>${esc(t)}</mi>`, vv = (t) => `<mi mathvariant="normal"><b>${esc(t)}</b></mi>`, o = (t) => `<mo>${esc(t)}</mo>`, tx = (t) => `<mtext>${esc(t)}</mtext>`;
export const n = (x, c = 2) => (x < 0 ? `<mrow><mo form="prefix">−</mo><mn>${num(-x, c)}</mn></mrow>` : `<mn>${num(x, c)}</mn>`);
export const row = no("mrow"), frac = (a, b) => `<mfrac>${row(a)}${row(b)}</mfrac>`, sub = (a, b) => `<msub>${row(a)}${row(b)}</msub>`, sup = (a, b) => `<msup>${row(a)}${row(b)}</msup>`, raiz = (...x) => `<msqrt>${row(...x)}</msqrt>`;
export const par = (...x) => row(o("("), ...x, o(")")), soma = (i, f) => `<munderover><mo>∑</mo>${row(i)}${row(f || "")}</munderover>`, somaEm = (i) => `<munder><mo>∑</mo>${row(i)}</munder>`;
export const F = (...x) => `<div class="formula"><math display="block"><mrow>${x.map(e1).join("")}</mrow></math></div>`;
/* Soma de parcelas com sinal: mostra as maiores e junta o resto. */
export function somar(ps, max = 5) {
  const ord = ps.map((p, i) => [p, i]).sort((a, b) => Math.abs(b[0]) - Math.abs(a[0])), vale = new Set(ord.slice(0, max).map((q) => q[1])), resto = ps.filter((_, i) => !vale.has(i)), r = resto.reduce((a, b) => a + b, 0), l = [...vale].sort((a, b) => a - b).map((i) => ps[i]);
  return l.map((p, i) => (i ? o(p < 0 ? "−" : "+") + n(Math.abs(p)) : n(p))).join("") + (resto.length ? o(r < 0 ? "−" : "+") + `<munder>${n(Math.abs(r))}${tx(`outras ${resto.length}`)}</munder>` : "");
}
export const simbolos = (l) => `<dl class="simbolos">${l.map(([s, t]) => `<div><dt><math>${s}</math></dt><dd>${t}</dd></div>`).join("")}</dl>`;
export const passo = (i, titulo, texto, corpo = "") => `<section class="conta-passo"><h3><span>${i}</span>${titulo}</h3>${texto ? `<p>${texto}</p>` : ""}${corpo}</section>`;
/* Uma lista de números vira células coloridas. ``mostra``: quantas cabem com o número escrito. */
import { cores } from "../graficos.js";
export function vetor(l, { max = 12, escala, marca = -1, casas = 1 } = {}) {
  const c = cores(), m = escala || Math.max(1e-9, ...l.map(Math.abs)), q = l.slice(0, max);
  return `<div class="vetor">${q.map((x, i) => { const k = c(x / m), escuro = k[0] * 0.3 + k[1] * 0.59 + k[2] * 0.11 < 140; return `<span class="${i === marca ? "marca" : ""}" style="background:rgb(${k});color:${escuro ? "#fff" : "#24003C"}" data-dica="Número ${i + 1}: ${num(x, 3)}">${num(x, casas)}</span>`; }).join("")}${l.length > max ? `<em>… ${l.length} números</em>` : ""}</div>`;
}
export function matriz(m, { linhas, colunas, max = 1e9, marca = null, dado = "", casas = 1, numeros = true, escala } = {}) {
  const c = cores(), esc2 = escala || Math.max(1e-9, ...m.flat().map(Math.abs));
  return `<div class="rolavel"><table class="mat${numeros ? "" : " so-cor"}">${colunas ? `<thead><tr><th></th>${colunas.map((t) => `<th>${t}</th>`).join("")}</tr></thead>` : ""}<tbody>${m.map((l, i) => `<tr>${linhas ? `<th>${linhas[i]}</th>` : ""}${l.slice(0, max).map((x, j) => { if (x === null) return '<td class="tapado" data-dica="O futuro fica escondido">·</td>'; const k = c(x / esc2), es = k[0] * 0.3 + k[1] * 0.59 + k[2] * 0.11 < 140; return `<td ${dado ? `data-${dado}="${i},${j}"` : ""} class="${marca && marca[0] === i && (marca[1] === j || marca[1] === null) ? "marca" : ""}" style="background:rgb(${k});color:${es ? "#fff" : "#24003C"}" data-dica="${num(x, 3)}">${numeros ? num(x, casas) : ""}</td>`; }).join("")}${l.length > max ? '<td class="mais-col">…</td>' : ""}</tr>`).join("")}</tbody></table></div>`;
}
