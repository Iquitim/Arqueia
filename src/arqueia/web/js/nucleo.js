/* O núcleo de um agente: o modelo de linguagem que decide. Aqui se escolhe, se ensina e se vê o que ele decidiu. */
import { $, $$, api, avisar, esc, ic, num, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, atualizar, garantir, mudou, treinando, treinar, usar } from "./estado.js";
import { barras } from "./graficos.js";
import { exemplosDoAgente, paraDecidir } from "./slm.js";
import { A, C } from "./canvas.js";
import { faltaLlm, nomeLlm } from "./abertos/bloco.js";

const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;

/* ---------------------------------------------------------------- em Detalhes */
/* Um núcleo que já está no canvas, mas solto. */
const soltos = (cap) => P.nos.filter((n) => (n.tipo === "llm" || P.decide(n)) && P.combina(n.id, cap) && !P.fios.some((f) => f.de === n.id && P.familia(P.no(f.para)) === "agente"));
export function secaoNucleo(n) {
  const q = P.nucleo(n.id), s = S.sit[n.id]?.nucleo, slm = q && q.tipo !== "llm", outros = `${soltos(n.id).map((k) => botao(`data-poe-nucleo="${k.id}"`, "agente", `Ligar ${esc(P.nomeDe(k))}`)).join("")}`;
  if (!q) return `<section class="nucleo-agente"><h3>Núcleo</h3><div class="nota-aviso"><b>Só regras, sem IA.</b> Sem um modelo de linguagem, ele compara palavras do pedido com o nome dos blocos, e entende só pedidos diretos.</div><div class="linha">${outros}${botao("data-cria-decisor", "atencao", "Criar um SLM que decide", outros ? "" : "principal")}${botao("data-usa-llm", "fala", "Usar um LLM aberto")}</div><p class="sec">O SLM é seu, treina em segundos e roda sem instalar nada. O LLM aberto conversa livremente. É um download de 0,4 a 5 GB nos que costumam rodar bem, sem instalar mais nada.</p></section>`;
  const topo = `<div class="nucleo-quem"><span class="chapa" style="--cor:var(--cat-${P.bloco(q).cat})">${ic(P.bloco(q).icone)}</span><div><button class="botao leve" data-ir="${q.id}"><b>${esc(P.nomeDe(q))}</b></button><small class="sec">${slm ? "SLM seu, ensinado a decidir" : `LLM aberto${q.params.modelo ? `, ${esc(nomeLlm(q))}` : ""}`}</small></div></div>`;
  let estado = "";
  if (slm) {
    const sit = S.sit[q.id], pronto = s?.pronto, falta = s?.faltam || [];
    if (treinando(q.id)) estado = '<p class="sec">Aprendendo agora…</p>';
    else if (!P.fonteDe(q.id).params.arquivo) estado = `<div class="problema"><span>Ele ainda não tem exemplos para estudar.</span>${botao("data-completa", "novo", "Criar exemplos e treinar", "principal")}</div>`;
    else if (falta.length) estado = `<div class="problema"><span>Ele ainda não aprendeu a usar <b>${falta.map(esc).join(", ")}</b>.</span>${botao("data-completa", "novo", "Acrescentar exemplos e treinar", "principal")}</div>`;
    else if (!pronto || (sit && !sit.salva && !sit.problemas.length)) estado = `<div class="nota-aviso"><span>${pronto ? "Há exemplos ou ajustes novos que ele ainda não estudou." : "Falta treinar."}</span></div><div class="linha">${botao("data-ensina", "tocar", "Treinar e usar", "principal")}</div>`;
    else if (sit?.em_uso) estado = `<p class="sec">${esc(sit.em_uso.leitura.placar[0].toUpperCase() + sit.em_uso.leitura.placar.slice(1))}.</p>`;
  }
  else { const f = faltaLlm(q); if (f) estado = `<div class="nota-aviso"><span>${esc(f)}</span></div><div class="linha">${botao(`data-ir="${q.id}"`, "seta", "Resolver", "principal")}</div>`; }
  return `<section class="nucleo-agente"><h3>Núcleo</h3>${topo}${estado}<div class="linha">${slm ? botao("data-usa-llm", "fala", "Trocar por um LLM aberto", "leve") : botao("data-cria-decisor", "atencao", "Trocar por um SLM seu", "leve")}</div></section>`;
}
/* Quem lê o prompt de sistema, dito sem rodeios. */
export function notaPrompt(n) {
  const q = P.nucleo(n.id);
  return `<p class="sec nota-prompt">${q?.tipo === "llm" ? `${esc(P.nomeDe(q))} lê estas instruções antes de cada conversa.` : q ? `<b>${esc(P.nomeDe(q))} não lê estas instruções.</b> Um SLM deste tamanho decide pelo que viu nos exemplos: para mudar o jeito dele, mude os exemplos. O prompt passa a valer quando o núcleo for um LLM.` : "<b>Sem núcleo, ninguém lê estas instruções.</b> Elas passam a valer quando o núcleo for um LLM."}</p>`;
}
async function criarDecisor(ag) {
  await garantir();
  const ja = P.nos.find((n) => P.decide(n) && !P.fios.some((f) => f.de === n.id && P.no(f.para).id !== ag));
  if (ja) { P.guardar(); P.ligar(ja.id, ag); mudou(); A.selecionou(); await completar(ag); return; }
  const a = P.no(ag), fs = P.nos.filter((n) => !n.pai && n.x < a.x), x = Math.min(a.x - 640, ...fs.map((n) => n.x)), y = Math.max(a.y, ...fs.map((n) => n.y + P.tamanho(n).a)) + 34;
  P.guardar();
  const dado = P.novo("decisoes", { x, y: y + 23 }), slm = P.criarCapsula("texto", x + 300, y, "Decisor");
  P.ligar(dado.id, slm.id); paraDecidir(slm.id); P.ligar(slm.id, ag);
  mudou(); A.selecionou(); C.enquadrar(null);
  await garantir();
  await completar(ag);
}
/* Escreve os exemplos que faltam e já treina. */
async function completar(ag) {
  await garantir();
  const q = P.nucleo(ag);
  if (await exemplosDoAgente(ag, P.fonteDe(q.id))) await ensinar(q.id);
}
export async function ensinar(slm) {
  await garantir();
  if (!(await treinar(slm))) return;
  const s = S.sit[slm], n = s?.salva;
  if (n && s.uso !== n) { const ag = P.nos.find((q) => q.tipo === "cap_agente" && P.nucleo(q.id)?.id === slm); if (ag) await trocar(ag.id, slm, n); else await usar(slm, n); } else recado(`${P.nomeDe(P.no(slm))} ${s.em_uso.leitura.placar}. Já dá para conversar.`);
}
/* A versão nova só entra sozinha se não for pior que a atual nos mesmos pedidos. */
async function trocar(ag, slm, n) {
  const { usou, contra: k } = await api(`/projetos/${P.id}/agente/${ag}/avaliacoes/trocar`, { corpo: { n } }), nome = P.nomeDe(P.no(slm));
  await atualizar(); avisar("versoes", slm);
  const placar = k?.total ? `acerta ${num(k.depois, 0)} de ${num(k.total, 0)} pedidos novos, e a anterior acertava ${num(k.antes, 0)}` : "";
  const ver = { nome: "Ver a comparação", faz: () => A.aba("avaliacoes", ag) };
  if (usou) recado(`${nome}: a versão ${n} está em uso${placar ? `. Ela ${placar}` : ""}.${k?.novas.length ? ` Agora ele conhece ${k.novas.join(", ")}.` : ""}`);
  else recado(k?.total ? `${nome}: a versão ${n} foi pior e ficou guardada, sem uso. Ela ${placar}.` : `${nome}: a versão ${n} está pronta, sem uso. Não há pedidos em comum para comparar com a atual.`, ver);
}
export function ligarNucleo(c, n) {
  const q = (s, f) => { const b = $(s, c); if (b) b.onclick = () => { b.disabled = true; tentar(() => f(b)).finally(() => { b.disabled = false; }); }; };
  q("[data-cria-decisor]", () => criarDecisor(n.id));
  q("[data-completa]", () => completar(n.id)); q("[data-ensina]", () => ensinar(P.nucleo(n.id).id));
  q("[data-usa-llm]", async () => { const l = P.nos.find((k) => k.tipo === "llm"); if (l) { P.guardar(); P.ligar(l.id, n.id); mudou(); avisar("selecao"); A.ir(l.id); } else { P.sel = n.id; const novo = A.acrescentar("llm", { x: n.x - 300, y: n.y + P.tamanho(n).a + 40, sel: n.id }); if (P.nucleo(n.id) !== novo) { P.ligar(novo.id, n.id); mudou(); } A.ir(novo.id); } });
  $$("[data-poe-nucleo]", c).forEach((b) => { b.onclick = () => A.ligar(b.dataset.poeNucleo, n.id); });
}

/* ---------------------------------------------------------------- na conversa */
export const chancesHtml = (l) => barras(l, "largas");
export const foraDoVocabulario = (l) => (l?.length ? `<p class="aviso-texto">Não conhece: ${esc(l.join(", "))}.</p>` : "");
export function decisaoHtml(i) {
  const n = i.no && P.no(i.no);
  const s = i.situacao || (i.duvida ? "duvida" : "sei"), [icone, diz] = { sei: ["caminhos", `escolheu ${esc(i.chances[0][0])}`], duvida: ["ajuda", `ficou em dúvida: ${i.chances[0][1] >= 0.6 ? "há palavras que ele não conhece" : "nenhuma opção se destacou"}`], nao_sei: ["fechar", `não sabe responder: ${i.chances[0][0] === "Fora do assunto" ? "parece fora do assunto" : "não conhece nenhuma palavra do pedido"}`] }[s];
  return `<details class="passo-agente decisao ${s}" open><summary>${ic(icone)}<b>${esc(n ? P.nomeDe(n) : "Núcleo")}</b><span>${diz}</span></summary>${chancesHtml(i.chances)}${foraDoVocabulario(i.desconhecidas)}</details>`;
}
/* Na dúvida, as opções aparecem abertas. Depois de uma resposta, dá para corrigir. */
export function escolhasHtml(i, livre) {
  if (!i.opcoes) return "";
  if (i.escolhido) return `<small>Você escolheu ${esc(i.escolhido)}.</small>`;
  const um = (o, c = "") => `<button class="botao mini-b ${c}" data-escolhe="${i.i}" data-opcao-de="${esc(o)}" ${livre ? "" : "disabled"}>${esc(o)}</button>`, resto = i.opcoes.filter((o) => !(i.sugere || [i.decidiu]).includes(o));
  if (i.sugere) return `<div class="linha">${i.sugere.map((o) => um(o)).join("")}</div>${resto.length ? `<details class="corrige"><summary>Outra opção</summary><div class="linha">${resto.map((o) => um(o)).join("")}</div></details>` : ""}`;
  return `<details class="corrige"><summary>Não era isso?</summary><p class="sec">Diga o que ele devia ter usado. Ele refaz a resposta, e a correção fica em Avaliações.</p><div class="linha">${resto.map((o) => um(o)).join("")}</div></details>`;
}
