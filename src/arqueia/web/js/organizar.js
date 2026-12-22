/* Organizar o fluxo: colunas na ordem em que os dados andam, com o tamanho real de cada bloco, inclusive o das cápsulas abertas. */
import { P } from "./projeto.js";

const VAO_X = 84, VAO_Y = 40;
const media = (l) => l.reduce((a, b) => a + b, 0) / l.length;
/* Blocos de uma coluna perto do lugar que cada um quer, sem se sobrepor e sem trocar a ordem. */
function assentar(col, quer, alto, centro) {
  let y = -Infinity; const ys = col.map((id) => { const t = Math.max(y, quer(id) - alto[id] / 2); y = t + alto[id] + VAO_Y; return t; });
  const desvio = media(col.map((id, i) => ys[i] + alto[id] / 2 - quer(id)));
  col.forEach((id, i) => { centro[id] = ys[i] - desvio + alto[id] / 2; });
}
export function organizar() {
  const nos = P.nos.filter((n) => !n.pai);
  if (!nos.length) return;
  P.guardar();
  const fora = new Set(nos.map((n) => n.id)), fios = P.fios.filter((f) => fora.has(f.de) && fora.has(f.para)), tam = Object.fromEntries(nos.map((n) => [n.id, P.tamanho(n)])), alto = Object.fromEntries(nos.map((n) => [n.id, tam[n.id].a]));
  const de = Object.fromEntries(nos.map((n) => [n.id, []])), para = Object.fromEntries(nos.map((n) => [n.id, []]));
  for (const f of fios) { de[f.para].push(f.de); para[f.de].push(f.para); }
  const presos = nos.filter((n) => de[n.id].length || para[n.id].length).map((n) => n.id), soltos = nos.filter((n) => !presos.includes(n.id)), nivel = {};
  const fundo = (id) => (nivel[id] ??= de[id].length ? 1 + Math.max(...de[id].map(fundo)) : 0);
  presos.forEach(fundo);
  /* Uma fonte fica logo antes de quem a usa, e não sozinha no começo. */
  presos.forEach((id) => { if (!de[id].length) nivel[id] = Math.min(...para[id].map((q) => nivel[q])) - 1; });
  const ONDE = Object.fromEntries(nos.map((n) => [n.id, n.y + alto[n.id] / 2])), cols = Array.from({ length: Math.max(-1, ...presos.map((id) => nivel[id])) + 1 }, (_, c) => presos.filter((id) => nivel[id] === c).sort((a, b) => ONDE[a] - ONDE[b]));
  /* Quem tem vizinhos parecidos fica perto, para os fios se cruzarem menos. */
  const lugar = {}, contar = () => cols.forEach((c) => c.forEach((id, i) => { lugar[id] = (i + 0.5) / c.length; })), cruzam = () => { let n = 0; for (let i = 0; i < fios.length; i++) for (let j = 0; j < i; j++) { const a = fios[i], b = fios[j]; if (nivel[a.de] === nivel[b.de] && nivel[a.para] === nivel[b.para] && (lugar[a.de] - lugar[b.de]) * (lugar[a.para] - lugar[b.para]) < 0) n++; } return n; };
  contar();
  let menos = cruzam(), melhor = cols.map((c) => [...c]);
  for (let v = 0; v < 8 && menos; v++) {
    const viz = v % 2 ? para : de;
    for (const c of v % 2 ? [...cols].reverse() : cols) { const nota = Object.fromEntries(c.map((id) => [id, viz[id].length ? media(viz[id].map((q) => lugar[q])) : lugar[id]])); c.sort((a, b) => nota[a] - nota[b]); contar(); }
    const n = cruzam(); if (n < menos) { menos = n; melhor = cols.map((c) => [...c]); }
  }
  const centro = {};
  for (const c of melhor) assentar(c, () => 0, alto, centro);
  for (let v = 0; v < 6; v++) for (const c of v % 2 ? [...melhor].reverse() : melhor) assentar(c, (id) => { const q = [...de[id], ...para[id]]; return media(q.map((k) => centro[k])); }, alto, centro);
  let x = 0;
  for (const c of melhor) { const l = Math.max(0, ...c.map((id) => tam[id].l)); for (const id of c) { const n = P.no(id); n.x = x; n.y = Math.round(centro[id] - alto[id] / 2); } if (c.length) x += l + VAO_X; }
  /* Quem não está ligado a nada fica em fila, embaixo. */
  const base = presos.length ? Math.max(...presos.map((id) => P.no(id).y + alto[id])) + 70 : 0, topo = presos.length ? 0 : base, largo = Math.max(1100, x);
  let sx = 0, sy = Math.max(base, topo), linha = 0;
  for (const n of soltos.sort((a, b) => a.x - b.x)) { const t = tam[n.id]; if (sx && sx + t.l > largo) { sx = 0; sy += linha + VAO_Y; linha = 0; } n.x = sx; n.y = sy; sx += t.l + 40; linha = Math.max(linha, t.a); }
  /* Fechar uma cápsula devolvia os vizinhos ao lugar de antes de abrir. Esse lugar não existe mais. */
  for (const n of nos) delete n.afastou;
}
