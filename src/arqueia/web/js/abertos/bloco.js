/* O bloco LLM aberto em Detalhes: o modelo escolhido, o que falta para ele funcionar e o fine-tuning ligado a ele. */
import { $, $$, api, avisar, esc, ic, ouvir, tentar } from "../base.js";
import { P, cat } from "../projeto.js";
import { A, C } from "../canvas.js";
import * as B from "./baixas.js";

const lidos = {}, pedindo = {};
const chave = (n) => `${n.params.modelo}|${n.params.ajuste}`;
const doMotor = (ref) => /^(aberto|gguf):/.test(ref);
/* O nome que se mostra no lugar da referência. */
export const nomeLlm = (n) => infoLlm(n)?.nome || (doMotor(n.params.modelo) ? "Conferindo o modelo" : n.params.modelo);
cat.nomeLlm = nomeLlm;
export function infoLlm(n) {
  const k = chave(n);
  if (n.params.modelo && !lidos[k]) pedindo[k] ||= api(`/abertos/llm?ref=${encodeURIComponent(n.params.modelo)}&ajuste=${encodeURIComponent(n.params.ajuste || "")}`).then((r) => { lidos[k] = r; if (r.aberto) B.acompanhar(); }).catch((e) => { lidos[k] = { nome: n.params.modelo, falta: e.message, ajustes: [] }; }).finally(() => { delete pedindo[k]; avisar("previa"); if (P.id) C.desenhar(); });
  return lidos[k];
}
const esquecer = () => { for (const k of Object.keys(lidos)) delete lidos[k]; avisar("previa"); };
ouvir("abertos", esquecer);
ouvir("baixas", (mudou) => { if (mudou) esquecer(); else B.andar($("[data-painel=detalhes]")); });
export const aceitaPensar = (n) => { const m = infoLlm(n)?.modelo; return !!m?.pensa && !m.sempre_pensa; };
export const aceitaAjuste = (n) => !!infoLlm(n)?.modelo?.ajusta;

const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
export function campoModelo(n) {
  const ref = n.params.modelo;
  if (!ref) return `<div class="campo llm-vazio"><span class="rotulo">Modelo</span><p class="sec">São modelos prontos, com licença livre, que rodam neste computador. O catálogo mostra quais rodam bem aqui.</p>${botao("data-escolhe-llm", "agente", "Escolher um modelo", "principal")}</div>`;
  const i = infoLlm(n), m = i?.modelo, a = m?.arquivos.find((q) => q.ref === ref), b = B.baixaDe(ref), topo = `<div class="llm-quem"><span class="chapa">${ic(doMotor(ref) ? "agente" : "copo")}</span><div><b>${esc(nomeLlm(n))}</b><small>${esc(!i ? "Conferindo…" : m ? `${m.criador}, ${m.licenca}` : doMotor(ref) ? "Arquivo seu" : "Do seu Ollama")}</small></div>${botao("data-escolhe-llm", "refazer", "Trocar", "mini-b")}</div>`;
  let estado = "";
  if (i?.no_ar === false) estado = `<div class="nota-aviso">O Ollama não está aberto neste computador. Abra o Ollama, ou escolha um modelo do catálogo, que não precisa dele.</div>${botao("data-reler-llm", "refazer", "Procurar de novo", "mini-b")}`;
  else if (i && b && (B.viva(b) || ["pausado", "falhou"].includes(b.estado))) estado = `${B.barra(b)}<div class="linha">${B.controles(b)}</div>`;
  else if (i?.falta) estado = a ? `<div class="nota-aviso">Este modelo ainda não está neste computador. O download tem ${B.gb(a.tamanho)} e vem de huggingface.co.</div>${botao(`data-baixa-ja="${esc(ref)}"`, "baixar", `Baixar, ${B.gb(a.tamanho)}`, "principal")}` : `<div class="problema">${esc(i.falta)}</div>`;
  else if (a) estado = `<p class="sec">${esc(a.selo.nome)} neste computador. ${esc(a.selo.motivo)}</p>`;
  return `<div class="campo llm-modelo">${topo}${estado}</div>`;
}
export function campoAjuste(n) {
  const i = infoLlm(n); if (!i?.modelo?.ajusta) return "";
  const falta = i.falta_ajuste ? `<option value="${esc(n.params.ajuste)}" selected>Não está neste computador</option>` : "";
  return `<div class="campo"><label for="c-ajuste">Fine-tuning</label>${i.ajustes.length || falta ? `<select id="c-ajuste" data-campo="ajuste"><option value="">Nenhum, o modelo original</option>${falta}${i.ajustes.map((a) => `<option value="${esc(a.id)}" ${a.id === n.params.ajuste ? "selected" : ""}>${esc(a.nome)}</option>`).join("")}</select>` : ""}${falta ? '<small class="aviso-texto">O fine-tuning não viaja com o projeto. Escolha outro, ou use o original.</small>' : ""}${botao("data-ajusta-llm", "ajuste", "Fazer fine-tuning")}<small>Um treino curto, com os seus pares de pedido e resposta. O original não muda.</small></div>`;
}
export function ligarLlm(el, n) {
  const q = (s, f) => { const b = $(s, el); if (b) b.onclick = () => tentar(() => f(b)); }, id = () => infoLlm(n)?.modelo?.id;
  q("[data-escolhe-llm]", () => A.catalogo("modelos", { no: n.id, item: id() }));
  q("[data-ajusta-llm]", () => A.ajustar(id(), n.id));
  q("[data-reler-llm]", esquecer);
  $$("[data-baixa-ja]", el).forEach((b) => { b.onclick = () => tentar(async () => { b.disabled = true; await B.baixar(b.dataset.baixaJa); }).finally(() => { b.disabled = false; }); });
  $$("[data-pausa]", el).forEach((b) => { b.onclick = () => B.pausar(b.dataset.pausa); });
  $$("[data-desiste]", el).forEach((b) => { b.onclick = () => B.esquecer(b.dataset.desiste); });
}
/* Para o núcleo do agente dizer se dá para conversar. */
export const faltaLlm = (n) => { if (!n.params.modelo) return "Falta escolher o modelo."; const i = infoLlm(n); return i?.no_ar === false ? "O Ollama não está aberto." : i?.falta ? "O modelo ainda não está neste computador." : ""; };
