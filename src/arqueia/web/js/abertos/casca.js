/* A casca dos catálogos abertos: menu com contagens, busca, cartões e a página do item. É o molde do catálogo de dados públicos do Desata. */
import { $, $$, api, avisar, esc, ic, lembrar, ouvir, plural, semAcento, tentar } from "../base.js";
import * as B from "./baixas.js";

/* ``op``: de onde a pessoa veio. ``pagina``: uma tela que ocupa o lugar das três colunas. */
export const T = { qual: null, op: {}, filtro: "", q: "", sel: null, pagina: null };
const vistas = {}, paginas = {}, abertas = new Set();
export const vista = (k, v) => { vistas[k] = v; };
export const pagina = (k, f) => { paginas[k] = f; };
export const favoritos = new Set();
const d = () => $("#catalogo"), v = () => vistas[T.qual];
export const aberto = () => d().open;
export const fechar = () => d().close();
export const origem = () => T.op;

/* ---------------------------------------------------------------- partes que os dois catálogos usam */
export const secao = (k, titulo, html, abre = false) => `<details class="cat-sec" data-sec="${k}" ${abertas.has(`${T.qual}/${k}`) || (abre && !abertas.has(`-${T.qual}/${k}`)) ? "open" : ""}><summary>${titulo}</summary><div>${html}</div></details>`;
export const fatos = (l) => `<dl class="cat-fatos">${l.filter(([, x]) => x).map(([a, x]) => `<dt>${a}</dt><dd>${x}</dd>`).join("")}</dl>`;
export const elo = (url, nome) => (/^https:\/\//.test(url || "") ? `<a href="${esc(url)}" target="_blank" rel="noreferrer noopener">${esc(nome)}</a>` : esc(nome));
export const estrela = (id, extra = "") => `<button class="cat-estrela" data-favorito="${esc(id)}" aria-pressed="${favoritos.has(id)}" aria-label="${favoritos.has(id) ? "Tirar dos favoritos" : "Pôr nos favoritos"}" ${extra}>${ic("estrela")}</button>`;
export const cartao = ({ id, icone, nome, meta, resumo, pe }) => `<article class="cat-cartao" tabindex="0" role="option" aria-selected="${id === T.sel}" data-item="${esc(id)}"><div class="cat-c-topo"><span class="chapa">${ic(icone)}</span><div><h3>${esc(nome)}</h3><p>${esc(meta)}</p></div>${estrela(id, 'tabindex="-1"')}</div><p class="cat-resumo">${esc(resumo)}</p><div class="cat-c-pe">${pe}</div></article>`;
export const cabeca = (icone, nome, meta) => `<div class="cat-d-topo"><span class="chapa">${ic(icone)}</span><div><h2>${esc(nome)}</h2><p>${esc(meta)}</p></div></div>`;

/* ---------------------------------------------------------------- pintar */
const achados = () => { const q = semAcento(T.q.trim()); return v().itens().filter((i) => (q ? q.split(/\s+/).every((w) => semAcento(v().texto(i)).includes(w)) : v().passa(i, T.filtro))); };
function menu() {
  const el = $(".cat-menu", d()), desce = el.scrollTop;
  el.innerHTML = `${v().menu().map((m) => (m.secao ? `<span class="cat-m-titulo">${esc(m.secao)}</span>` : `<button data-filtro="${esc(m.k)}" class="${m.k === T.filtro && !T.q ? "eu" : ""}" ${m.k === T.filtro && !T.q ? 'aria-current="true"' : ""}>${ic(m.ic)}<span>${esc(m.nome)}</span><em>${m.n}</em></button>`)).join("")}${v().rodape?.() || ""}`;
  $$("[data-filtro]", el).forEach((b) => { b.onclick = () => { T.filtro = b.dataset.filtro; T.q = ""; $("#cat-q", d()).value = ""; pintar(); $(".cat-meio", d()).scrollTop = 0; }; });
  v().ligarMenu?.(el); el.scrollTop = desce;
}
function meio() {
  const el = $(".cat-meio", d()), l = achados(), foco = document.activeElement?.closest?.("[data-item]")?.dataset.item, m = v().menu().find((q) => q.k === T.filtro);
  el.innerHTML = `<div class="cat-m-topo"><h2>${T.q ? "Resultado da busca" : esc(m?.nome || "")}</h2><span class="sec">${plural(l.length, ...v().un)}</span>${T.q ? "" : v().nota?.(T.filtro) || ""}</div>${l.length ? `<div class="cat-grade" role="listbox" aria-label="${esc(v().titulo)}">${l.map((i) => v().cartao(i)).join("")}</div>` : `<div class="cat-vazio">${ic("lupa")}<b>Nada por aqui</b><p>${esc(T.q ? "Tente outra palavra, ou veja a lista inteira no menu." : v().vazio(T.filtro))}</p></div>`}`;
  $$("[data-item]", el).forEach((c) => {
    c.onclick = () => escolher(c.dataset.item);
    c.onkeydown = (e) => { if (e.target !== c) return; if (e.key === "Enter" || e.key === " ") { e.preventDefault(); escolher(c.dataset.item); } const i = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (i) { e.preventDefault(); const cs = $$("[data-item]", el); cs[cs.indexOf(c) + i]?.focus(); } };
  });
  ligarEstrelas(el);
  if (foco) $(`[data-item="${CSS.escape(foco)}"]`, el)?.focus({ preventScroll: true });
}
function escolher(id) {
  T.sel = id; $$("[data-item]", d()).forEach((c) => c.setAttribute("aria-selected", String(c.dataset.item === id)));
  detalhe(); $(".cat-detalhe", d()).scrollTop = 0;
}
export function detalhe() {
  const el = $(".cat-detalhe", d()), i = v().itens().find((q) => q.id === T.sel), desce = el.scrollTop, foco = el.contains(document.activeElement) && document.activeElement.dataset;
  $(".cat-colunas", d()).classList.toggle("com-item", !!i);
  el.innerHTML = i ? `<button class="botao leve cat-volta" data-volta>${ic("anterior")}Voltar à lista</button>${v().detalhe(i)}` : `<div class="cat-vazio">${ic(v().icone)}<b>${esc(v().convite[0])}</b><p>${esc(v().convite[1])}</p></div>`;
  if (!i) return;
  $("[data-volta]", el).onclick = () => escolher(null);
  $$("details[data-sec]", el).forEach((s) => { s.ontoggle = () => { const k = `${T.qual}/${s.dataset.sec}`; abertas[s.open ? "add" : "delete"](k); abertas[s.open ? "delete" : "add"](`-${k}`); }; });
  ligarEstrelas(el); ligarBaixas(el); v().ligar(el, i); el.scrollTop = desce;
  const k = foco && Object.keys(foco)[0]; if (k) $(`[data-${k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`)}]`, el)?.focus({ preventScroll: true });
}
function ligarEstrelas(el) { $$("[data-favorito]", el).forEach((b) => { b.onclick = (e) => { e.stopPropagation(); tentar(async () => { const id = b.dataset.favorito, r = await api("/abertos/favorito", { corpo: { id } }); favoritos[r.favorito ? "add" : "delete"](id); pintar(); }); }; }); }
export function ligarBaixas(el) {
  $$("[data-pausa]", el).forEach((b) => { b.onclick = () => { b.disabled = true; B.pausar(b.dataset.pausa); }; });
  $$("[data-desiste]", el).forEach((b) => { b.onclick = () => B.esquecer(b.dataset.desiste).then(recarregar); });
}
function situacao() {
  const el = $(".cat-baixas", d()), l = B.vivas(), b = l[0];
  el.innerHTML = b ? `<button class="cat-indo" data-ver-baixa="${esc(b.id)}">${ic("baixar")}<b>${esc(b.nome)}</b> ${b.total ? `${Math.floor((100 * b.feito) / b.total)}%` : esc(B.situacao(b))}${l.length > 1 ? ` e mais ${l.length - 1}` : ""}</button>` : `<span class="sec">${v().aviso()}</span>`;
}
export function pintar() {
  if (!aberto()) return;
  const p = T.pagina;
  d().classList.toggle("com-pagina", !!p);
  if (p) { $("#cat-titulo", d()).textContent = p.titulo; paginas[p.k]($(".cat-pagina", d()), p); return; }
  $("#cat-titulo", d()).textContent = v().titulo; $("#cat-q", d()).placeholder = v().busca;
  $$("[data-qual]", d()).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.qual === T.qual)));
  situacao(); menu(); meio(); detalhe();
}
export const recarregar = () => tentar(async () => { await v().carregar(); if (!T.pagina) pintar(); });

/* ---------------------------------------------------------------- abrir */
export function abrirPagina(k, titulo, x = {}) { T.pagina = { k, titulo, ...x }; $(".cat-pagina", d()).innerHTML = ""; $(".cat-pagina", d()).scrollTop = 0; pintar(); }
export function voltar() { T.pagina = null; pintar(); recarregar(); }
export async function trocar(qual, op = {}) {
  lembrar("catalogo", qual);
  Object.assign(T, { qual, op, q: "", sel: op.item || null, pagina: null }); $("#cat-q", d()).value = "";
  d().classList.remove("com-pagina");
  const c = $(".cat-colunas", d());
  if (!v().pronto()) { c.classList.add("espera"); $(".cat-meio", d()).innerHTML = `<p class="sec">${esc(v().lendo)}</p>`; $(".cat-menu", d()).innerHTML = ""; $(".cat-detalhe", d()).innerHTML = ""; }
  await v().carregar(); c.classList.remove("espera");
  if (T.qual !== qual) return;
  T.filtro = op.filtro && v().menu().some((m) => m.k === op.filtro) ? op.filtro : v().comeco(op);
  pintar();
}
export async function abrir(qual, op = {}) {
  const e = d();
  if (!e.dataset.pronto) montar(e);
  if (!e.open) e.showModal();
  B.acompanhar();
  await trocar(qual, op);
  if (e.open && !T.pagina && !op.item) $("#cat-q", e).focus();
}
function montar(e) {
  e.dataset.pronto = "1";
  e.innerHTML = `<header class="cat-topo"><h1 id="cat-titulo"></h1><button class="botao leve cat-de-volta" data-de-volta>${ic("anterior")}Voltar ao catálogo</button><div class="segmento" role="group" aria-label="Catálogo">${Object.entries(vistas).map(([k, x]) => `<button data-qual="${k}">${esc(x.nome)}</button>`).join("")}</div><label class="cat-busca">${ic("lupa")}<input type="search" id="cat-q" aria-label="Buscar no catálogo" autocomplete="off"></label><div class="cat-baixas" role="status"></div><button class="icone" data-fecha aria-label="Fechar">${ic("fechar")}</button></header><div class="cat-colunas"><nav class="cat-menu" aria-label="Categorias"></nav><section class="cat-meio"></section><aside class="cat-detalhe" aria-label="Sobre o item escolhido"></aside></div><div class="cat-pagina"></div>`;
  $("[data-fecha]", e).onclick = () => e.close();
  $("[data-de-volta]", e).onclick = voltar;
  $$("[data-qual]", e).forEach((b) => { b.onclick = () => { if (b.dataset.qual !== T.qual) tentar(() => trocar(b.dataset.qual)); }; });
  $("#cat-q", e).oninput = (x) => { T.q = x.target.value; menu(); meio(); };
  $(".cat-baixas", e).onclick = (x) => { const id = x.target.closest("[data-ver-baixa]")?.dataset.verBaixa; if (id) tentar(async () => { const i = vistas.modelos.daBaixa(id); if (!i) return; if (T.qual !== "modelos") await trocar("modelos"); T.filtro = "todos"; T.sel = i; pintar(); }); };
  e.onclick = (x) => { if (x.target === e) e.close(); };
  e.addEventListener("close", () => { T.pagina = null; avisar("catalogo-fechou"); });
}
ouvir("baixas", (mudou) => { if (!aberto()) return; if (mudou) { if (T.pagina) pintar(); else recarregar(); return; } B.andar(d()); if (!T.pagina) situacao(); });
ouvir("tema", pintar);
