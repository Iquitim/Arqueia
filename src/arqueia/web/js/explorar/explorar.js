/* Explorar: tela cheia que mostra como um modelo treinado chega à resposta. "Ver" desenha e "Conta" preenche a fórmula. */
import { $, $$, api, esc, ic, lembrar, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { doModelo } from "../estado.js";
import * as tabela from "./tabela.js";
import * as serie from "./serie.js";
import * as texto from "./texto.js";
import * as desenho from "./personalizar.js";

const TELAS = { tabela, serie, texto };
let el, s = null;
export const aberto = () => !!s;
export const repintar = () => { if (s) s.tela.pintar(s); };
export async function abrir(cap, qual, peca, antiga) {
  const pid = P.id, pede = (o, x = {}) => api(`/projetos/${pid}/modelos/${cap}/ver`, { corpo: { qual, o, ...x } }), f = await pede("ficha");
  const tela = TELAS[f.familia], abas = tela.abas(f);
  s = { cap, qual, f, m: f.modelo, tela, peca, aba: abas.some(([k]) => k === lembrar("explorar")) ? lembrar("explorar") : abas[0][0], volta: document.activeElement, pede: (o, x) => tentar(() => pede(o, x)), nomes: nomear(f, P.no(cap)), vivo: true };
  if (peca && !s.m.pecas.some((p) => p.id === peca)) s.peca = null;
  if (peca && !["ver", "conta"].includes(s.aba)) s.aba = "ver";
  const n = f.n, nome = P.no(cap) ? P.nomeDe(P.no(cap)) : f.nome;
  casca(nome, `${n ? `Versão ${n}` : "Rascunho, ainda não salvo"}${antiga ? ", de antes das suas mudanças" : ""} · ${esc(f.leitura.placar)}`, `${f.familia === "texto" && P.no(cap) ? `<button class="botao" data-personaliza data-dica="Mudar o desenho deste modelo">${ic("ajuste")}Personalizar</button>` : ""}<div class="segmento" role="tablist">${abas.map(([k, t, d]) => `<button role="tab" data-ex="${k}" data-dica="${d}">${t}</button>`).join("")}</div>`);
  $$("[data-ex]", el).forEach((b) => { b.onclick = () => trocar(b.dataset.ex); });
  const per = $("[data-personaliza]", el); if (per) per.onclick = () => tentar(() => personalizar(cap));
  marcar(); tela.montar(s);
}
function casca(nome, sub, direita) {
  el.classList.remove("oculto"); $("#app").inert = true; $("#recado").classList.add("oculto");
  el.innerHTML = `<header class="ex-topo"><button class="botao" data-sair>${ic("anterior")}Voltar ao canvas</button><div><h2 id="ex-titulo">${esc(nome)}</h2><small class="sec">${sub}</small></div><span class="vao"></span>${direita}</header><div class="ex-miolo"></div>`;
  $("[data-sair]", el).onclick = pedirFechar;
  s.el = $(".ex-miolo", el);
  $("[data-sair]", el).focus({ preventScroll: true });
}
/* Mudar o desenho não pede um modelo treinado, e parte sempre do que está no canvas. */
export async function personalizar(cap) {
  const c = P.no(cap);
  if (c.params.partida === "ajuste") { recado("No fine-tuning, o desenho é o do modelo de partida. Para personalizar, mude a técnica para Do zero."); return; }
  if (!P.fonteDe(cap)?.params.arquivo) { recado("Traga os dados primeiro. Sem eles, não dá para saber o tamanho nem o tempo de cada desenho."); return; }
  s = { cap, tela: desenho, volta: s?.volta || document.activeElement, vivo: true, fechar };
  casca(`Personalizar ${P.nomeDe(c)}`, "Um rascunho. O canvas e as versões treinadas só mudam quando você pedir.", "");
  await desenho.montar(s);
}
async function pedirFechar() { const q = s; if (!q || q.saindo) return; q.saindo = true; const pode = (await q.tela.podeSair?.(q)) ?? true; q.saindo = false; if (pode && s === q) fechar(); }
const marcar = () => $$("[data-ex]", el).forEach((b) => b.setAttribute("aria-pressed", b.dataset.ex === s.aba));
export function trocar(aba) { s.aba = aba; lembrar("explorar", aba); marcar(); s.tela.pintar(s); }
/* Peças repetidas ganham número: Atenção 1, Atenção 2. */
function nomear(f, cap) {
  const total = {}, conta = {}, out = {}, bl = (p) => { const n = cap && P.no(p.id); return n?.nome || P.bloco(p).nome; };
  f.modelo.pecas.forEach((p) => { total[p.tipo] = (total[p.tipo] || 0) + 1; });
  f.modelo.pecas.forEach((p) => { conta[p.tipo] = (conta[p.tipo] || 0) + 1; out[p.id] = bl(p) + (total[p.tipo] > 1 ? ` ${conta[p.tipo]}` : ""); });
  return out;
}
export function fechar() { if (!s) return; s.vivo = false; const v = s.volta; s = null; el.classList.add("oculto"); el.innerHTML = ""; $("#app").inert = false; if (v?.isConnected) v.focus(); }
export function tecla(e) { if (e.key === "Escape") { e.preventDefault(); if (s.tela.escapar?.(s)) return; pedirFechar(); } else if (e.key === "F1") { e.preventDefault(); recado("Volte ao canvas para abrir o manual."); } else s.tela.tecla?.(s, e); }
export function montar(onde) { el = onde; let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(repintar, 150); }); }
/* Tira de peças no alto: mostra o caminho e escolhe qual olhar. */
export const tira = (s, sel) => `<nav class="ex-pecas" aria-label="Peças">${s.m.pecas.map((p, i) => `${i ? ic("seta") : ""}<button data-peca="${p.id}" aria-pressed="${p.id === sel}" style="--cor:var(--cat-${P.bloco(p).cat})"><span class="chapa">${ic(P.bloco(p).icone)}</span>${esc(s.nomes[p.id])}</button>`).join("")}</nav>`;
