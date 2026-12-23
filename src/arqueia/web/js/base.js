/* Ferramentas comuns: DOM, números, avisos, caixas de diálogo e conversa com o motor. */
import { icones } from "./icones.js";

export const $ = (s, el = document) => el.querySelector(s);
export const $$ = (s, el = document) => [...el.querySelectorAll(s)];
export const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
export const ic = (n) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${icones[n] || icones.lista}"/></svg>`;
export const clone = (x) => JSON.parse(JSON.stringify(x));
export const semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
export const semAcento = (t) => String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
export const tema = () => document.documentElement.dataset.tema;

export function num(v, casas = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return "vazio";
  const a = Math.abs(v), c = a >= 1000 ? Math.min(casas, 0) : a >= 100 ? Math.min(casas, 1) : casas;
  if (a > 0 && a < 0.5 * 10 ** -c) return Number(v).toLocaleString("pt-BR", { maximumSignificantDigits: 2 });
  return Number(v).toLocaleString("pt-BR", { maximumFractionDigits: c });
}
export const pct = (p) => (p > 0.99 && p < 1 ? "> 99%" : p > 0 && p < 0.01 ? "< 1%" : `${num(p * 100, 0)}%`);
export const valor = (v) => (v === null || v === undefined ? "" : typeof v === "number" ? num(v) : String(v));
export const plural = (n, um, varios) => `${num(n, 0)} ${n === 1 ? um : varios}`;
export function quando(iso) {
  const d = new Date(iso), dias = Math.floor((new Date().setHours(0, 0, 0, 0) - new Date(d).setHours(0, 0, 0, 0)) / 864e5), h = d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  return dias === 0 ? `hoje, ${h}` : dias === 1 ? `ontem, ${h}` : d.toLocaleDateString("pt-BR");
}
export const duracao = (s) => (s < 60 ? `${num(Math.max(1, s), 0)} s` : s < 3600 ? `${num(s / 60, 0)} min` : `${num(s / 3600, 1)} h`);

/* ---------------------------------------------------------------- avisos */
let relogio;
export function recado(texto, acao) {
  const r = $("#recado");
  r.textContent = texto;
  if (acao) { const b = document.createElement("button"); b.textContent = acao.nome; b.onclick = () => { r.classList.add("oculto"); acao.faz(); }; r.append(b); }
  r.classList.remove("oculto");
  /* Uma caixa de diálogo cobre a página inteira. Como popover, o aviso aparece por cima dela. */
  if (r.matches(":popover-open")) r.hidePopover();
  if ($("dialog[open]")) { r.popover = "manual"; r.showPopover(); } else r.removeAttribute("popover");
  clearTimeout(relogio);
  relogio = setTimeout(() => r.classList.add("oculto"), acao ? 7000 : 2500 + texto.length * 45);
}
let vez = 0;
/* O aviso de que uma caixa fechou chega depois, quando a seguinte já pode estar aberta no mesmo lugar. Cada uma só ouve o seu. */
export function aoFechar(d, f) { const eu = d.dataset.vez, ouve = () => { if (d.open && d.dataset.vez === eu) return; d.removeEventListener("close", ouve); f(); }; d.addEventListener("close", ouve); }
/* ``montar`` recebe a caixa já aberta, para ligar os botões. */
export function dialogo(titulo, html, montar, classe = "") {
  const d = $("#dialogo");
  if (d.open) d.close();
  d.className = classe; d.dataset.vez = ++vez;
  d.innerHTML = `<div class="linha entre d-cabeca"><h2 id="dialogo-titulo">${esc(titulo)}</h2><button class="icone" data-fechar aria-label="Fechar">${ic("fechar")}</button></div><div class="d-miolo">${html}</div>`;
  $("[data-fechar]", d).onclick = () => d.close();
  d.onclick = (e) => { if (e.target === d) d.close(); };
  d.showModal();
  montar?.(d);
  return d;
}
export const confirmar = (titulo, texto, sim, perigo = false) => new Promise((r) => {
  let ok = false;
  const d = dialogo(titulo, `<p>${esc(texto)}</p><div class="linha fim"><button class="botao" data-nao>Cancelar</button><button class="botao ${perigo ? "perigo" : "principal"}" data-sim>${esc(sim)}</button></div>`, (q) => { $("[data-nao]", q).onclick = () => q.close(); $("[data-sim]", q).onclick = () => { ok = true; q.close(); }; $("[data-sim]", q).focus(); }, "pequeno");
  aoFechar(d, () => r(ok));
});

/* Dica ao pousar o ponteiro ou o foco em algo com ``data-dica``. */
export function ligarDicas() {
  const d = $("#dica");
  let el = null, t;
  const some = () => { clearTimeout(t); el = null; d.classList.add("oculto"); };
  const mostra = (alvo) => {
    el = alvo; clearTimeout(t);
    t = setTimeout(() => {
      if (!el?.isConnected) return;
      d.textContent = el.dataset.dica; d.classList.remove("oculto");
      const r = el.getBoundingClientRect(), q = d.getBoundingClientRect(), y = r.bottom + 8 + q.height > innerHeight ? r.top - q.height - 8 : r.bottom + 8;
      d.style.left = `${Math.max(6, Math.min(innerWidth - q.width - 6, r.left + r.width / 2 - q.width / 2))}px`; d.style.top = `${Math.max(6, y)}px`;
    }, 350);
  };
  addEventListener("pointerover", (e) => { const a = e.target.closest?.("[data-dica]"); if (a === el) return; some(); if (a && a.dataset.dica) mostra(a); });
  addEventListener("focusin", (e) => { const a = e.target.closest?.("[data-dica]"); if (a && e.target.matches(":focus-visible")) mostra(a); });
  addEventListener("focusout", some); addEventListener("pointerdown", some, true); addEventListener("keydown", some, true);
}

/* ---------------------------------------------------------------- motor */
export class Falha extends Error { constructor(m, detalhe, codigo) { super(m); this.detalhe = detalhe; this.codigo = codigo; } }
export async function api(caminho, op = {}) {
  let r;
  const { corpo, ...resto } = op;
  try {
    r = await fetch(`/api${caminho}`, { ...resto, method: op.method || (corpo === undefined ? "GET" : "POST"), ...(corpo instanceof FormData ? { body: corpo } : corpo === undefined ? {} : { body: JSON.stringify(corpo), headers: { "content-type": "application/json" } }) });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Falha("O motor da Arqueia parou de responder. Feche e abra o programa. O que você fez até agora está salvo.", String(e), 0);
  }
  if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Falha(j.mensagem || "Algo deu errado. Tente de novo.", j.detalhe, r.status); }
  return op.bruto ? r : r.json();
}
/* Para ações: mostra a falha e devolve ``undefined``. */
export async function tentar(f) { try { return await f(); } catch (e) { if (e.name !== "AbortError") { if (!(e instanceof Falha)) console.error(e); recado(e instanceof Falha ? e.message : "Algo deu errado na tela. Tente de novo."); } return undefined; } }
export function baixar(caminho) { const a = document.createElement("a"); a.href = `/api${caminho}`; a.download = ""; document.body.append(a); a.click(); a.remove(); }
export const lembrar = (k, v) => { try { if (v === undefined) return JSON.parse(localStorage.getItem(`arqueia.${k}`)); localStorage.setItem(`arqueia.${k}`, JSON.stringify(v)); } catch { /* sem lembrança, segue com o padrão */ } return null; };
export function escolherArquivos(aceita, varios) { return new Promise((r) => { const i = document.createElement("input"); i.type = "file"; i.accept = aceita; i.multiple = varios; i.onchange = () => r([...i.files]); i.addEventListener("cancel", () => r([])); i.click(); }); }

/* Avisa quem pediu quando algo acontece, sem que as partes se conheçam. */
const ouvintes = {};
export const ouvir = (nome, f) => { (ouvintes[nome] ||= []).push(f); };
export const avisar = (nome, ...x) => { for (const f of ouvintes[nome] || []) try { f(...x); } catch (e) { console.error(e); } }; // uma parte que falha não para as outras
