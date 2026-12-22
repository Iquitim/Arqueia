/* O diagrama do Transformer, de baixo para cima como no artigo original, montado com as peças reais do modelo. */
import { $, $$, esc, ic, pct } from "../base.js";
import { P } from "../projeto.js";
import { mostraPedaco } from "../graficos.js";

const INGLES = { tokenizador: "Inputs", embedding: "Input Embedding", atencao: "Masked Multi-Head Attention", densa: "Feed Forward", vizinhanca: "Causal Convolution", norma: "Norm", somar: "Add", proxima: "Linear + Softmax" };
export const COR = { tokenizador: "neutra", embedding: "rosa", atencao: "laranja", densa: "azul", vizinhanca: "azul", norma: "amarela", somar: "amarela", proxima: "verde" };
const LIGAVEIS = ["atencao", "densa", "vizinhanca"];
/* Cada atenção, ou vizinhança, abre uma camada nova. É o N× do diagrama original. */
export function camadas(pecas) {
  const out = []; let atual = null;
  for (const p of pecas) { if (["atencao", "vizinhanca"].includes(p.tipo) && (!atual || atual.some((q) => q.tipo === "densa") || p.tipo === "atencao")) { atual = [p]; out.push(atual); } else if (atual && ["densa", "vizinhanca"].includes(p.tipo)) atual.push(p); else { atual = null; out.push([p]); } }
  return out;
}
export function desenhar(s, el) {
  const { m, r } = s, ps = m.pecas, fora = s.fora, pos = s.pos, emb = ps.find((p) => p.tipo === "embedding");
  const palpite = (p) => { const f = r.faixas.find((q) => q.id === p.id), q = p.tipo === "proxima" ? [r.diz[pos], r.proximos[pos][0][1]] : f?.palpites[pos]; return q ? `<span class="tf-palpite${q[1] > 0.5 ? " firme" : ""}" data-dica="Se o modelo parasse aqui, diria “${esc(q[0])}”, com ${pct(q[1])}"><b>${mostraPedaco(q[0])}</b>${pct(q[1])}</span>` : ""; };
  const caixa = (p, extra = "") => `<button class="tf-peca ${COR[p.tipo]}" data-peca="${p.id}" aria-pressed="${s.peca === p.id}"><b>${esc(s.nomes[p.id])}</b><small>${INGLES[p.tipo]}${extra}</small></button>`;
  const um = (p) => {
    const i = ps.indexOf(p), longe = p.de.length > 1 || (i && p.de[0] !== ps[i - 1].id) ? `<small class="tf-de">recebe de ${p.de.map((q) => esc(s.nomes[q])).join(" e ")}</small>` : "";
    if (!LIGAVEIS.includes(p.tipo)) return `<div class="tf-linha" data-l="${p.id}">${caixa(p, p.tipo === "embedding" ? `, d = ${r.d}` : "")}${p.tipo === "tokenizador" ? "" : palpite(p)}${longe}</div>`;
    const a = p.params, desl = fora.has(p.id), ju = a.atalho || a.norma === "depois";
    return `<div class="tf-linha${desl ? " fora" : ""}" data-l="${p.id}"><div class="tf-ramo${a.atalho ? " atalho" : ""}">${ju ? `<span class="tf-mini amarela">${[a.atalho && "Add", a.norma === "depois" && "Norm"].filter(Boolean).join(" & ")}</span>` : ""}${caixa(p, p.tipo === "atencao" ? `, ${a.cabecas}×` : "")}${a.norma === "antes" ? '<span class="tf-mini amarela">Norm</span>' : ""}</div>${palpite(p)}<input type="checkbox" role="switch" data-liga="${p.id}" ${desl ? "" : "checked"} aria-label="${esc(s.nomes[p.id])} ligada" data-dica="Desligue e veja o palpite mudar">${longe}</div>`;
  };
  const cs = camadas(ps), nCorpo = cs.filter((c) => c.some((p) => LIGAVEIS.includes(p.tipo))).length; let k = 0;
  const html = cs.map((c) => (c.some((p) => LIGAVEIS.includes(p.tipo)) ? `<div class="tf-camada"><span class="tf-n">${nCorpo > 1 ? `Camada ${++k} de ${nCorpo}` : "Camada"}</span>${[...c].reverse().map(um).join('<i class="tf-seta"></i>')}</div>` : `${c.map(um).join("")}${c[0] === emb ? `<div class="tf-pos">${ic("ciclo")}<small>${{ aprendida: "Positional Encoding: soma uma lista por posição", rotativa: "Positional Encoding: gira os números na atenção (RoPE)", sem: "Sem informação de ordem" }[emb.params.posicao]}</small></div>` : ""}`)).reverse().join('<i class="tf-seta"></i>');
  const desce = el.scrollTop, primeiro = !el.firstChild;
  el.innerHTML = `<div class="tf"><div class="tf-topo"><small>Output Probabilities</small></div>${html}</div>`;
  if (primeiro) el.scrollTop = 1e5; else el.scrollTop = desce;
  $$("[data-peca]", el).forEach((b) => { b.onclick = () => s.escolher(b.dataset.peca); });
  $$("[data-liga]", el).forEach((b) => { b.onchange = () => s.ligar(b.dataset.liga, b.checked); });
}
export const mostrarPeca = (el, id) => $(`[data-l="${id}"]`, el)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
