/* O que mudou com um fine-tuning: erro na prova, respostas lado a lado e se ele ainda usa ferramentas. */
import { duracao, esc, num, plural } from "../base.js";
import { curvaTreino } from "../graficos.js";

export const RECEITA = {
  passos: ["Passos", "", "Quantas vezes ele corrige o que errou. Muitos passos com poucos pares fazem decorar."],
  taxa: ["Taxa de aprendizado", " × 10⁻⁵", "O tamanho de cada correção. Alta demais, ele esquece o que sabia."],
  r: ["Posto do adaptador", "", "O nome técnico é rank. Maior guarda mais, ocupa mais memória e decora mais fácil."],
  lote: ["Pares por passo", "", "Quantos pares ele lê antes de cada correção."],
  ferramentas: ["Lembrar das ferramentas", "%", "Parte do estudo em que ele repete como já usava ferramentas. Sem isso, um treino curto costuma apagar essa habilidade."],
};
const TECNICA = { lora: "LoRA", qlora: "QLoRA, com o modelo em 4 bits para caber na memória" };
export function avisoFerramentas([antes, depois, total]) {
  if (depois >= antes) return antes ? `<p class="sec">Continua usando ferramentas: ${depois} de ${total} no nosso teste.</p>` : "";
  return `<div class="nota-aviso"><b>Ele usa menos ferramentas agora.</b> Antes acertava ${antes} de ${total} pedidos do nosso teste, e agora ${depois}. Para um agente com ferramentas, aumente Lembrar das ferramentas na receita ou use menos passos.</div>`;
}
export const pares = (l) => `<div class="aj-respostas">${l.map((r) => `<article><p class="aj-pedido">${esc(r.pedido)}</p><div><div><small>Antes</small><p>${esc(r.antes || "Não respondeu")}</p></div><div class="depois"><small>Depois</small><p>${esc(r.depois || "Não respondeu")}</p></div></div>${r.certa ? `<details><summary>A resposta dos seus dados</summary><p>${esc(r.certa)}</p></details>` : ""}</article>`).join("")}</div>`;
export function resultadoHtml(a) {
  const [e0, e1] = a.erro, c = a.receita, f = a.fonte;
  return `<div class="aj-placar"><div class="medida"><strong>${num(e0)} → ${num(e1)}</strong><small>erro na prova, menor é melhor</small></div><div class="medida"><strong>${num(a.pares, 0)}</strong><small>pares estudados</small></div><div class="medida"><strong>${duracao(a.segundos)}</strong><small>do começo ao fim</small></div></div>
    ${avisoFerramentas(a.ferramentas)}<h3>Pedidos que ele não estudou</h3><p class="sec">As mesmas perguntas, com o fine-tuning desligado e ligado.</p>${pares(a.respostas)}
    <details class="cat-sec"><summary>Como foi o treino</summary><div>${a.na_prova?.length > 1 ? curvaTreino({ estudo: [], prova: a.na_prova, total: c.passos }, 560, 170) : ""}<dl class="cat-fatos"><dt>Técnica</dt><dd>${TECNICA[c.tecnica] || esc(c.tecnica)}</dd><dt>Onde</dt><dd>${c.onde === "placa" ? "Na placa de vídeo" : "No processador"}</dd>${Object.entries(RECEITA).filter(([k]) => c[k] !== undefined).map(([k, [n, u]]) => `<dt>${n}</dt><dd>${num(c[k], 0)}${u}</dd>`).join("")}<dt>Melhor ponto</dt><dd>Passo ${num(a.melhor_passo, 0)}. É ele que fica guardado</dd><dt>Prova</dt><dd>${plural(a.prova, "par", "pares")} fora do estudo</dd>${f ? `<dt>Dados</dt><dd>${esc(f.nome)}, ${esc(f.licenca)}. ${esc(f.citar)}</dd>` : ""}</dl></div></details>`;
}
