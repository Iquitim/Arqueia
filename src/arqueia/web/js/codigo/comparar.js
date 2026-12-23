/* O que muda ao sair daqui, dito antes de levar, e o vocabulário de cada framework ao lado do da Arqueia. */
import { esc, ic, plural } from "../base.js";
import { P } from "../projeto.js";

const NIVEL = { igual: ["✓", "Igual", "bom"], parecido: ["≈", "Parecido", "aviso"], nao: ["✕", "Não vai", "erro"] };
export const conta = (notas) => Object.keys(NIVEL).map((k) => [k, notas.filter((n) => n.nivel === k).length]).filter(([, n]) => n);
export const resumo = (notas) => conta(notas).map(([k, n]) => `<span class="selo ${NIVEL[k][2]}">${NIVEL[k][0]} ${n} ${{ igual: n === 1 ? "igual" : "iguais", parecido: n === 1 ? "parecido" : "parecidos", nao: n === 1 ? "não vai" : "não vão" }[k]}</span>`).join("");
/* Os termos na mesma ordem dos dois lados, para as linhas da comparação se corresponderem. */
const SEM = { "Passar a conversa": "sem palavra própria: é uma função em Python", "Chamar um colega": "ferramenta (tool) que roda o agente", "Prompt de sistema": "vai na criação do agente", "Limite de passos": "vai na criação do agente" };
export function termos(ts) { const out = ["Agente", "Prompt de sistema", "Chamar um colega", "Passar a conversa"]; for (const t of ts) for (const k of Object.keys(t.palavras)) if (!out.includes(k)) out.push(k); return out; }
const palavra = (t, k) => (t.palavras[k] ? `<b>${esc(t.palavras[k])}</b>` : `<span class="sec">${esc(SEM[k] || "sem palavra própria")}</span>`);

export function mudaHtml(t, c, ts) {
  const notas = ["nao", "parecido", "igual"].flatMap((k) => c.notas.filter((n) => n.nivel === k));
  return `<div class="cd-muda"><p>${esc(t.ideia)}</p><section><h3>As palavras do ${esc(t.nome)}</h3><table class="compacta"><thead><tr><th>Na Arqueia</th><th>No ${esc(t.nome)}</th></tr></thead><tbody>
    <tr><td>Quem decide</td><td>${esc(t.formas[c.forma]?.texto || "Um agente só, com as ferramentas dele.")}</td></tr>${termos(ts).map((k) => `<tr><td>${esc(k)}</td><td>${palavra(t, k)}</td></tr>`).join("")}<tr><td>Memória</td><td>${c.arquivos["memoria.py"] ? "uma ferramenta em Python, no arquivo <b>memoria.py</b>" : '<span class="sec">esta equipe não usa</span>'}</td></tr></tbody></table></section>
    <section><h3>O que muda ao sair da Arqueia</h3>${notas.map((n) => `<div class="cd-nota"><span class="selo ${NIVEL[n.nivel][2]}">${NIVEL[n.nivel][0]} ${NIVEL[n.nivel][1]}</span><div><b>${esc(n.assunto)}</b><p>${esc(n.texto)}</p>${n.blocos.some((b) => P.no(b)) ? `<div class="linha">${n.blocos.filter((b) => P.no(b)).slice(0, 4).map((b) => `<button class="botao mini-b leve" data-ir="${b}">${ic("dentro")}${esc(P.nomeDe(P.no(b)))}</button>`).join("")}</div>` : ""}</div></div>`).join("")}</section>
    <small class="sec">Testado com ${t.pacotes.map((p) => `<code>${esc(p)}</code>`).join(", ")}. Licença ${esc(t.licenca)}. Versões mais novas podem mudar o jeito de escrever.</small></div>`;
}
/* Resposta, passos, tokens e tempo da mesma pergunta. */
export function medidasHtml(r) {
  const falas = r.passos.filter((p) => p.tipo === "fala").length;
  return `<div class="cd-medidas"><span><b>${String(r.segundos).replace(".", ",")} s</b></span><span>${plural(r.passos.length, "passo", "passos")}, ${plural(falas, "chamada ao LLM", "chamadas ao LLM")}</span><span>${plural(r.leu, "token lido", "tokens lidos")}, ${plural(r.escreveu, "escrito", "escritos")}</span></div>`;
}
