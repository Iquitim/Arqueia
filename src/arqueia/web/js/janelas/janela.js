/* Janelas de dados sobre o canvas: abrir, mover, mudar de tamanho, salvar e fechar. O miolo de cada tipo mora ao lado. */
import { $, $$, api, avisar, confirmar, esc, ic, lembrar, ouvir, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { S, mudou } from "../estado.js";
import { guardarPrevia } from "../dados.js";
import * as grade from "./grade.js";
import * as texto from "./texto.js";
import * as midia from "./midia.js";

/* Textos com instrução são guardados como tabela. */
const MIOLO = { tabela: grade, serie: grade, decisoes: grade, textos: texto, midia }, mioloDe = (j) => (j.tipo === "textos" && j.arquivo.endsWith(".npz") ? grade : MIOLO[j.tipo]), MIN = [420, 300];
const abertas = [];
let casa, frente = 25;

export function montar(onde) {
  casa = onde;
  S.perguntar = podeFechar;
  /* O bloco pode ter mudado por fora: apagado, com outro arquivo, ou de volta por um Desfazer. */
  for (const e of ["grafo", "selecao"]) ouvir(e, conferir);
  ouvir("projeto", () => { [...abertas].forEach(tirar); });
  addEventListener("resize", () => abertas.forEach(caber));
}
const pendentes = () => abertas.filter((j) => j.m?.sujo());
async function podeFechar() { return !pendentes().length || confirmar("Mudanças não salvas", "Há dados mudados e ainda não salvos. Sair deste projeto e perder essas mudanças?", "Perder as mudanças", true); }
function conferir() {
  for (const j of [...abertas]) {
    if (j.pid !== P.id || j.salvando) continue;
    const n = P.no(j.id), arq = n?.params.arquivo;
    if (!arq) { if (!j.m?.sujo()) tirar(j); continue; }
    if ($(".jn-nome", j.el).textContent !== P.nomeDe(n)) $(".jn-nome", j.el).textContent = P.nomeDe(n);
    if (arq !== j.arquivo && !j.m?.sujo()) { j.arquivo = arq; tentar(() => encher(j)); }
  }
}

/* ``ir``: o que mostrar primeiro, como uma busca ou um tipo. */
export async function abrir(id, ir = {}) {
  const n = P.no(id);
  if (!n?.params.arquivo) { recado("Este bloco ainda está sem dados. Escolha um arquivo em Detalhes."); return; }
  const ja = abertas.find((j) => j.id === id && j.pid === P.id);
  if (ja) { subir(ja); ja.el.focus(); procurar(ja, ir); return; }
  const j = { id, pid: P.id, tipo: n.tipo, arquivo: n.params.arquivo, volta: document.activeElement }, b = P.bloco(n);
  j.el = document.createElement("section");
  j.el.className = "janela"; j.el.tabIndex = -1; j.el.setAttribute("role", "dialog"); j.el.setAttribute("aria-label", `Dados de ${P.nomeDe(n)}`);
  j.el.style.setProperty("--cor", `var(--cat-${b.cat})`);
  j.el.innerHTML = `<header class="jn-topo"><span class="chapa">${ic(b.icone)}</span><div class="jn-titulo"><b class="jn-nome">${esc(P.nomeDe(n))}</b><small class="jn-resumo" role="status"></small></div><span class="vao"></span><button class="icone" data-desfaz aria-label="Desfazer" data-dica="Desfazer (Ctrl+Z)">${ic("desfazer")}</button><button class="icone" data-refaz aria-label="Refazer" data-dica="Refazer (Ctrl+Y)">${ic("refazer")}</button><button class="botao principal" data-salva>${ic("salvar")}Salvar</button><button class="icone" data-cheia aria-label="Ocupar a tela" data-dica="Ocupar a tela">${ic("foco")}</button><button class="icone" data-fecha aria-label="Fechar" data-dica="Fechar">${ic("fechar")}</button></header><div class="jn-corpo"><p class="sec jn-espera">Abrindo os dados…</p></div>${["l", "o", "s", "so", "se"].map((l) => `<i class="jn-borda ${l}" data-borda="${l}"></i>`).join("")}`;
  const q = lembrar("janela") || { l: 900, a: 580 }, k = abertas.length * 30;
  Object.assign(j, { l: q.l, a: q.a, x: (innerWidth - Math.min(q.l, innerWidth - 24)) / 2 + k, y: 74 + k, cheia: innerWidth < 900 });
  casa.append(j.el); abertas.push(j);
  caber(j); ligar(j); subir(j); j.el.focus({ preventScroll: true });
  try { await encher(j); procurar(j, ir); } catch (e) { tirar(j); throw e; }
}
function procurar(j, ir) {
  const c = ir.busca ? $(".gr-barra input[type=search]", j.el) : ir.rotulo ? $("[data-filtro]", j.el) : null;
  if (!c) return;
  c.value = ir.busca || ir.rotulo; c.dispatchEvent(new Event(ir.busca ? "input" : "change"));
}
async function encher(j) {
  const vez = (j.vez = (j.vez || 0) + 1), corpo = document.createElement("div"), antes = j.m;
  corpo.className = "jn-corpo";
  const m = await mioloDe(j).montar({ ...j, corpo, raiz: () => `/projetos/${j.pid}/dados/${j.arquivo}`, mudou: () => situar(j), antes: antes?.lembranca?.() });
  if (vez !== j.vez || !abertas.includes(j)) { m.fechar?.(); return; }
  antes?.fechar?.();
  $(".jn-corpo", j.el).replaceWith(corpo);
  j.m = m; m.pronto?.(); situar(j);
}
function situar(j) {
  if (!j.m) return;
  const sujo = j.m.sujo();
  $(".jn-resumo", j.el).textContent = `${j.m.resumo()}${sujo ? " · mudanças não salvas" : ""}`;
  j.el.classList.toggle("sujo", sujo);
  $("[data-salva]", j.el).disabled = !sujo;
  const p = j.m.pode?.();
  for (const [k, v] of [["desfaz", p?.desfazer], ["refaz", p?.refazer]]) { const b = $(`[data-${k}]`, j.el); b.classList.toggle("oculto", !p); b.disabled = !v; }
  document.body.dataset.pendente = pendentes().length ? "1" : "";
}

/* ---------------------------------------------------------------- salvar e fechar */
async function salvar(j) {
  if (j.salvando || !j.m) return false;
  if (!(await j.m.assentar?.() ?? true) || !j.m.sujo()) return false;
  const n = P.no(j.id);
  if (!n || j.pid !== P.id) { recado("Este bloco não está mais no projeto, então não há onde salvar."); return false; }
  if (n.params.arquivo !== j.arquivo && !(await confirmar("Os dados deste bloco mudaram", "O bloco passou a usar outros dados depois que esta janela abriu. Salvar põe os desta janela no lugar.", "Salvar mesmo assim"))) return false;
  j.salvando = true; j.el.classList.add("salvando");
  try {
    const r = await tentar(() => api(`/projetos/${j.pid}/dados/${j.arquivo}/salvar?tipo=${j.tipo}`, { corpo: j.m.corpo() }));
    if (!r || j.pid !== P.id || !P.no(j.id)) return false;
    P.guardar();
    const q = P.no(j.id), nomes = j.m.trocas?.() || {};
    q.params.arquivo = j.arquivo = r.arquivo;
    renomear(q, nomes); guardarPrevia(q, r.previa);
    j.m.limpar?.();
    await encher(j);
    mudou(); avisar("selecao");
    recado("Dados salvos. O que depende deles está sendo refeito. Ctrl+Z no canvas volta aos de antes.");
    return true;
  } finally { j.salvando = false; j.el.classList.remove("salvando"); }
}
/* Coluna com nome novo: quem apontava para ela continua apontando. */
function renomear(n, nomes) {
  if (!Object.keys(nomes).length) return;
  const troca = (p, k) => { if (typeof p[k] === "string" && nomes[p[k]]) p[k] = nomes[p[k]]; };
  troca(n.params, "valor"); troca(n.params, "data");
  for (const f of P.fios.filter((q) => q.de === n.id)) {
    const c = P.no(f.para);
    if (P.familia(c)) { troca(c.params, "alvo"); for (const p of P.filhos(c.id)) if (Array.isArray(p.params.fora)) p.params.fora = p.params.fora.map((x) => nomes[x] || x); }
    else for (const k of P.bloco(c).campos) if (k.tipo === "coluna") troca(c.params, k.k);
  }
}
async function fechar(j) {
  if (j.m?.sujo() && !(await confirmar("Fechar sem salvar?", `As mudanças em ${P.nomeDe(P.no(j.id) || {}) || "estes dados"} ainda não foram salvas.`, "Perder as mudanças", true))) { j.el.focus(); return; }
  tirar(j);
  if (j.volta?.isConnected) j.volta.focus({ preventScroll: true });
}
function tirar(j) { const i = abertas.indexOf(j); if (i < 0) return; abertas.splice(i, 1); j.m?.fechar?.(); j.el.remove(); document.body.dataset.pendente = pendentes().length ? "1" : ""; }

/* ---------------------------------------------------------------- lugar e tamanho */
function subir(j) { if (Number(j.el.style.zIndex) !== frente) j.el.style.zIndex = frente === 29 ? renumerar(j) : ++frente; }
/* Explorar fica acima de todas, no 30. Ao chegar perto, as janelas voltam ao começo na mesma ordem. */
function renumerar(j) { const l = abertas.filter((q) => q !== j).sort((a, b) => a.el.style.zIndex - b.el.style.zIndex); l.forEach((q, i) => { q.el.style.zIndex = Math.min(28, 21 + i); }); frente = 29; return 29; }
function caber(j) {
  const M = 12, topo = 8;
  j.el.classList.toggle("cheia", j.cheia);
  if (!j.cheia) {
    j.l = Math.max(Math.min(MIN[0], innerWidth - 2 * M), Math.min(j.l, innerWidth - 2 * M)); j.a = Math.max(Math.min(MIN[1], innerHeight - 2 * topo), Math.min(j.a, innerHeight - 2 * topo));
    j.x = Math.max(120 - j.l, Math.min(j.x, innerWidth - 120)); j.y = Math.max(topo, Math.min(j.y, innerHeight - 52));
    Object.assign(j.el.style, { left: `${j.x}px`, top: `${j.y}px`, width: `${j.l}px`, height: `${j.a}px` });
  } else Object.assign(j.el.style, { left: "", top: "", width: "", height: "" });
  $("[data-cheia]", j.el).setAttribute("aria-pressed", j.cheia);
}
function ligar(j) {
  const el = j.el, q = (s, f) => { $(s, el).onclick = f; }, cheia = () => { j.cheia = !j.cheia; caber(j); };
  el.addEventListener("pointerdown", () => subir(j), true);
  q("[data-fecha]", () => fechar(j)); q("[data-salva]", () => salvar(j)); q("[data-cheia]", cheia);
  q("[data-desfaz]", () => j.m?.desfazer()); q("[data-refaz]", () => j.m?.refazer());
  const topo = $(".jn-topo", el);
  topo.ondblclick = (e) => { if (!e.target.closest("button")) cheia(); };
  topo.onpointerdown = (e) => {
    if (e.button !== 0 || e.target.closest("button") || j.cheia) return;
    const x = e.clientX - j.x, y = e.clientY - j.y;
    puxar(topo, e, (ev) => { j.x = ev.clientX - x; j.y = ev.clientY - y; caber(j); });
  };
  $$("[data-borda]", el).forEach((b) => { b.onpointerdown = (e) => {
    if (e.button !== 0 || j.cheia) return;
    const l = b.dataset.borda, x0 = e.clientX, y0 = e.clientY, a = { ...j };
    puxar(b, e, (ev) => {
      const dx = ev.clientX - x0, dy = ev.clientY - y0;
      if (l === "l" || l === "se") j.l = a.l + dx;
      if (l === "o" || l === "so") { j.l = Math.max(MIN[0], a.l - dx); j.x = a.x + a.l - j.l; }
      if (l !== "l" && l !== "o") j.a = a.a + dy;
      caber(j);
    }, () => lembrar("janela", { l: j.l, a: j.a }));
  }; });
  el.addEventListener("keydown", (e) => {
    const k = e.key.toLowerCase();
    if (e.ctrlKey && k === "s") { e.preventDefault(); salvar(j); }
    else if (e.ctrlKey && (k === "z" || k === "y") && j.m?.pode && !/INPUT|TEXTAREA/.test(e.target.tagName)) { e.preventDefault(); if (k === "y" || e.shiftKey) j.m.refazer(); else j.m.desfazer(); }
    else if (e.key === "Escape" && !e.defaultPrevented) { e.preventDefault(); fechar(j); }
  });
}
function puxar(alvo, e, anda, fim) {
  e.preventDefault(); alvo.setPointerCapture(e.pointerId);
  const sai = () => { alvo.removeEventListener("pointermove", anda); alvo.removeEventListener("pointerup", sai); alvo.removeEventListener("pointercancel", sai); fim?.(); };
  alvo.addEventListener("pointermove", anda); alvo.addEventListener("pointerup", sai); alvo.addEventListener("pointercancel", sai);
}
