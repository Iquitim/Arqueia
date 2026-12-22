/* Temperatura, top-k e top-p: como o modelo escolhe um token depois de dar uma chance a cada um. */
import { $, num, pct } from "../base.js";

const CAMPOS = {
  temperatura: { nome: "Temperatura", max: 2, passo: 0.1, diz: (v) => num(v, 1), ajuda: "Baixa: quase sempre o token mais provável. Alta: dá chance aos outros. Em 0, não há sorteio." },
  top_k: { nome: "Top-k", max: 100, passo: 1, diz: (v) => (v ? `${v} ${v === 1 ? "token" : "tokens"}` : "sem corte"), ajuda: "Sorteia só entre os K tokens mais prováveis. Zero não corta." },
  top_p: { nome: "Top-p", min: 0.05, max: 1, passo: 0.05, diz: (v) => (v < 1 ? pct(v) : "sem corte"), ajuda: "Sorteia só entre os mais prováveis, até as chances somarem P. Em 1, não corta." },
};
export const padrao = (temperatura = 0.7) => ({ temperatura, top_k: 0, top_p: 1 });
/* ``curto``: a explicação de cada um vai para a dica, onde falta altura. */
export const controles = (a, vocab = 100, curto = false) => `<div class="amostra">${Object.entries(CAMPOS).map(([k, c]) => `<div class="campo" ${curto ? `data-dica="${c.ajuda}"` : ""}><label for="am-${k}"><span>${c.nome}</span><output>${c.diz(a[k])}</output></label><input type="range" id="am-${k}" data-am="${k}" min="${c.min || 0}" max="${k === "top_k" ? Math.min(c.max, vocab) : c.max}" step="${c.passo}" value="${a[k]}">${curto ? "" : `<small>${c.ajuda}</small>`}</div>`).join("")}</div>`;
/* ``a`` muda no lugar. ``mudou`` é avisado a cada movimento. */
export function ligarControles(el, a, mudou = () => {}) {
  const trava = () => ["top_k", "top_p"].forEach((k) => { $(`[data-am="${k}"]`, el).disabled = a.temperatura < 0.05; });
  for (const [k, c] of Object.entries(CAMPOS)) { const i = $(`[data-am="${k}"]`, el); i.oninput = () => { a[k] = Number(i.value); $("output", i.parentElement).textContent = c.diz(a[k]); trava(); mudou(); }; }
  trava();
}
/* O que os cortes deixaram, em uma frase. */
export const sobra = (ficaram, total, a) => (a.temperatura < 0.05 ? "Temperatura 0: vence sempre o mais provável, sem sorteio." : ficaram < total ? `O sorteio fica entre ${num(ficaram, 0)} ${ficaram === 1 ? "token" : "tokens"}, de ${num(total, 0)}.` : `O sorteio inclui todos os ${num(total, 0)} tokens.`);
