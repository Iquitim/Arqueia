/* Três painéis em três posições. Trocam de lugar por arraste ou menu, mudam de tamanho, recolhem e somem. */
import { $, $$, avisar, ic, lembrar, recado } from "./base.js";

const NOMES = { blocos: "Blocos", detalhes: "Detalhes", doca: "Resultados" }, ICONES = { blocos: "lista", detalhes: "ajuste", doca: "comparar" };
const LUGARES = { esquerda: ["À esquerda", "painel_e"], direita: ["À direita", "painel_d"], embaixo: ["Embaixo", "painel_b"] };
const PADRAO = () => ({ lugar: { blocos: "esquerda", detalhes: "direita", doca: "embaixo" }, tam: { esquerda: 226, direita: 344, embaixo: 290 }, estado: { blocos: "aberto", detalhes: "aberto", doca: "aberto" } });
const LIMITES = { esquerda: [180, 620], direita: [180, 720], embaixo: [120, 900] }, CENTRO = 300;
/* ``meu``: a pessoa arrumou os painéis, e a arrumação dela manda. Antes disso, eles se ajustam ao tamanho da janela. */
let st = PADRAO(), foco = false, raiz, meu = false, porte = "", codigo = null;
function arranjo() {
  const { width: w, height: h } = raiz.getBoundingClientRect(), p = PADRAO();
  p.tam = { esquerda: w < 1200 ? 200 : w >= 2200 ? 280 : 226, direita: w < 1200 ? 300 : w >= 2200 ? 430 : 344, embaixo: h > w ? 480 : h >= 1200 ? 400 : h >= 860 ? 320 : h < 700 ? 230 : 290 };
  p.estado = { blocos: w < 1100 ? "faixa" : "aberto", detalhes: w < 860 ? "faixa" : "aberto", doca: h < 540 ? "faixa" : "aberto" };
  return p;
}
function ajustar() { if (meu) return; const p = arranjo(), novo = JSON.stringify(p); if (novo !== porte) { porte = novo; st = p; } }

const valido = (q) => { const p = PADRAO(); try { return Object.keys(p.lugar).every((k) => q.lugar[k] in LUGARES && ["aberto", "faixa", "oculto"].includes(q.estado[k])) && new Set(Object.values(q.lugar)).size === 3 && Object.keys(LUGARES).every((l) => q.tam[l] > 0); } catch { return false; } };
const guardar = () => { if (!foco) { meu = true; lembrar("paineis", st); } };
const painel = (k) => $(`[data-painel="${k}"]`, raiz);
export const em = (lugar) => Object.keys(st.lugar).find((k) => st.lugar[k] === lugar);
export const lugarDe = (k) => st.lugar[k];

/* O canvas nunca some: embaixo cabe até metade da altura, e os lados deixam sempre um tanto no meio. */
function teto(l) {
  const { width: w, height: h } = raiz.getBoundingClientRect(), [min, max] = LIMITES[l];
  if (l === "embaixo") return Math.max(min, Math.min(max, h * 0.55));
  const o = l === "esquerda" ? "direita" : "esquerda", e = st.estado[em(o)], outra = e === "oculto" ? 0 : e === "faixa" ? 38 : Math.min(st.tam[o], w * 0.4);
  return Math.max(min, Math.min(max, w - CENTRO - outra));
}
/* A vista Código usa a direita. À esquerda ficam o canvas e, embaixo dele, Detalhes. ``largura`` é quanto ela tem para cada parte do canvas. */
export function comCodigo(op) { codigo = op; document.body.classList.toggle("com-codigo", !!op); if (op) foco = false; aplicar(); }
function aplicarCodigo() {
  const baixa = raiz.getBoundingClientRect().height < 560;
  raiz.style.gridTemplateColumns = `0px minmax(0, 1fr) minmax(0, ${codigo.largura}fr)`; raiz.style.gridTemplateRows = `minmax(0, 1fr) ${baixa ? "0px" : "minmax(0, .85fr)"}`;
  for (const [k, l] of [["blocos", "esquerda"], ["detalhes", "embaixo"], ["doca", "direita"]]) { const p = painel(k), e = k === "detalhes" && !baixa ? "aberto" : "oculto"; p.dataset.lugar = l; p.dataset.estado = e; p.inert = e === "oculto"; }
  avisar("paineis");
}
export function aplicar() {
  if (codigo) { aplicarCodigo(); return; }
  const medida = (l) => { const e = st.estado[em(l)]; return foco || e === "oculto" ? "0px" : e === "faixa" ? "38px" : `${Math.min(teto(l), st.tam[l])}px`; };
  raiz.style.gridTemplateColumns = `${medida("esquerda")} minmax(0, 1fr) ${medida("direita")}`;
  raiz.style.gridTemplateRows = `minmax(0, 1fr) ${medida("embaixo")}`;
  for (const k of Object.keys(st.lugar)) {
    const p = painel(k), e = foco ? "oculto" : st.estado[k];
    p.dataset.lugar = st.lugar[k]; p.dataset.estado = e; p.inert = e === "oculto";
    const b = $("[data-recolher]", p), abre = e === "faixa";
    b.innerHTML = ic({ esquerda: abre ? "seta" : "anterior", direita: abre ? "anterior" : "seta", embaixo: abre ? "abre" : "desce" }[st.lugar[k]]);
    b.dataset.dica = b.ariaLabel = abre ? `Abrir ${NOMES[k]}` : `Recolher ${NOMES[k]}`;
  }
  document.body.classList.toggle("em-foco", foco);
  avisar("paineis");
}
export function mover(k, lugar) {
  const antes = st.lugar[k];
  if (antes === lugar) return;
  st.lugar[em(lugar)] = antes; st.lugar[k] = lugar;
  if (antes !== "embaixo" && lugar !== "embaixo") [st.tam[antes], st.tam[lugar]] = [st.tam[lugar], st.tam[antes]]; /* a largura vai com o painel */
  guardar(); aplicar();
}
export function mudar(k, estado) { if (codigo) codigo.fechar(); st.estado[k] = estado; guardar(); aplicar(); }
export const abrir = (k) => { if (codigo) { if (k === "detalhes") return; codigo.fechar(); } if (foco) alternarFoco(); if (st.estado[k] === "aberto") return; if (meu) mudar(k, "aberto"); else { st.estado[k] = "aberto"; aplicar(); } };
export const alternar = (k) => mudar(k, st.estado[k] === "aberto" ? "oculto" : "aberto");
export const estado = (k) => st.estado[k];
export function alternarFoco() { if (codigo) codigo.fechar(); foco = !foco; aplicar(); if (foco) recado("Modo foco. F11 volta aos painéis."); }
export function padrao() { if (codigo) codigo.fechar(); meu = false; porte = ""; foco = false; lembrar("paineis", null); ajustar(); aplicar(); recado("Os painéis voltaram ao lugar de origem e se ajustam à janela."); }

/* Menus. Um item pode fazer algo, ligar e desligar (``liga``), ser uma escolha (``marca``) ou abrir outros ao lado (``sub``). */
let menuAberto = null;
const val = (x) => (typeof x === "function" ? x() : x);
export function fecharMenu() { if (!menuAberto) return; for (const m of $$(".menu")) m.remove(); menuAberto = null; }
function tela1(itens, nivel) {
  const m = document.createElement("div");
  m.className = "menu"; m.setAttribute("role", "menu"); m.nivel = nivel;
  m.innerHTML = itens.map((i, n) => { if (!i) return "<hr>"; const on = val(i.liga ?? i.marca), papel = i.liga !== undefined ? "menuitemcheckbox" : i.marca !== undefined ? "menuitemradio" : "menuitem"; return `<button role="${papel}" data-i="${n}" class="${i.perigo ? "perigo" : ""}" ${papel === "menuitem" ? "" : `aria-checked="${!!on}"`} ${i.sub ? 'aria-haspopup="menu" aria-expanded="false"' : ""} ${i.dica ? `data-dica="${i.dica}"` : ""} ${i.fora ? "disabled" : ""}>${i.liga !== undefined ? `<i class="marca-m">${ic("certo")}</i>` : i.marca !== undefined && !i.ic ? `<i class="marca-r"></i>` : ic(i.ic || "certo")}<span>${i.nome}</span>${i.valor ? `<em>${val(i.valor)}</em>` : ""}${i.tecla ? `<kbd>${i.tecla}</kbd>` : i.sub ? ic("seta") : i.marca !== undefined && i.ic && on ? ic("certo") : ""}</button>`; }).join("");
  const fecharSub = () => { for (const q of $$(".menu")) if (q.nivel > nivel) q.remove(); $$('[aria-expanded="true"]', m).forEach((b) => b.setAttribute("aria-expanded", "false")); };
  const abrirSub = (b, foca) => {
    if (b.getAttribute("aria-expanded") !== "true") {
      fecharSub();
      const s = tela1(itens[b.dataset.i].sub, nivel + 1), r = b.getBoundingClientRect(); m.parentElement.append(s); b.setAttribute("aria-expanded", "true"); s.dono = b;
      const q = s.getBoundingClientRect(); s.style.left = `${r.right + 4 + q.width > innerWidth ? Math.max(6, r.left - q.width - 4) : r.right + 4}px`; s.style.top = `${Math.max(6, Math.min(innerHeight - q.height - 6, r.top - 6))}px`;
    }
    if (foca) $$(".menu").find((q) => q.dono === b)?.querySelector("button")?.focus();
  };
  const bs = $$("button", m);
  bs.forEach((b) => {
    const i = itens[b.dataset.i];
    /* O que liga e desliga deixa o menu aberto, para mudar mais de um. */
    b.onclick = () => { if (i.sub) abrirSub(b, true); else if (i.liga !== undefined) { i.faz(); b.setAttribute("aria-checked", String(!!val(i.liga))); } else { fecharMenu(); i.faz(); } };
    b.onpointerenter = (e) => { if (e.pointerType !== "mouse") return; if (i.sub) abrirSub(b, false); else fecharSub(); };
  });
  m.onkeydown = (e) => {
    const l = bs.filter((b) => !b.disabled), k = l.indexOf(document.activeElement), b = l[k], ir = { ArrowDown: k + 1, ArrowUp: k - 1 + l.length, Home: 0, End: l.length - 1 }[e.key];
    if (ir !== undefined) { e.preventDefault(); e.stopPropagation(); fecharSub(); l[ir % l.length].focus(); }
    else if (e.key === "ArrowRight" && b && itens[b.dataset.i].sub) { e.preventDefault(); e.stopPropagation(); abrirSub(b, true); }
    else if (nivel && ["ArrowLeft", "Escape"].includes(e.key)) { e.preventDefault(); e.stopPropagation(); const d = m.dono; m.remove(); d.setAttribute("aria-expanded", "false"); d.focus(); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); const d = m.ancora; fecharMenu(); d.focus(); }
    else if (e.key === "Tab") fecharMenu();
  };
  return m;
}
export function menu(ancora, itens, onde = document.body) {
  const de = menuAberto?.ancora;
  fecharMenu();
  if (de === ancora) return;
  const m = tela1(itens, 0); m.ancora = ancora;
  onde.append(m); /* dentro de uma caixa de diálogo, o menu precisa ficar nela para aparecer por cima */
  const r = ancora.getBoundingClientRect(), q = m.getBoundingClientRect();
  m.style.left = `${Math.max(6, Math.min(innerWidth - q.width - 6, r.right - q.width))}px`; m.style.top = `${r.bottom + 4 + q.height > innerHeight ? Math.max(6, r.top - q.height - 4) : r.bottom + 4}px`;
  menuAberto = m;
  $("button", m)?.focus();
}
const menuPainel = (k, b) => menu(b, [
  ...Object.entries(LUGARES).map(([l, [nome, i]]) => ({ nome, ic: i, marca: st.lugar[k] === l, faz: () => mover(k, l) })), null,
  { nome: st.estado[k] === "faixa" ? "Abrir" : "Recolher", ic: "menos", faz: () => mudar(k, st.estado[k] === "faixa" ? "aberto" : "faixa") }, { nome: "Esconder", ic: "fechar", faz: () => { mudar(k, "oculto"); recado(`${NOMES[k]} escondido. Volta pelo menu Exibir, no topo.`); } }, null, { nome: "Voltar todos ao padrão", ic: "desfazer", faz: padrao },
]);
export const itensGerais = () => [...Object.keys(NOMES).map((k) => ({ nome: NOMES[k], liga: () => st.estado[k] !== "oculto", faz: () => mudar(k, st.estado[k] === "oculto" ? "aberto" : "oculto") })), null, { nome: "Voltar ao padrão", ic: "desfazer", faz: padrao }];

/* Arrastar pela alça mostra os três lugares. Soltar em um deles troca com quem estava lá. */
function arrastar(e, k) {
  if (e.button !== 0) return;
  e.preventDefault();
  const x0 = e.clientX, y0 = e.clientY, zonas = document.createElement("div");
  let andou = false, alvo = null;
  zonas.className = "zonas";
  zonas.innerHTML = Object.entries(LUGARES).map(([l, [n]]) => `<div data-zona="${l}"><span>${st.lugar[k] === l ? "Fica aqui" : `${n}`}</span></div>`).join("");
  const anda = (ev) => {
    if (!andou) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return; andou = true; raiz.append(zonas); painel(k).classList.add("viajando"); }
    const r = raiz.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width, y = (ev.clientY - r.top) / r.height;
    alvo = x < 0.24 ? "esquerda" : x > 0.76 ? "direita" : y > 0.55 ? "embaixo" : null;
    $$("[data-zona]", zonas).forEach((z) => z.classList.toggle("alvo", z.dataset.zona === alvo));
  };
  const solta = () => { removeEventListener("pointermove", anda); removeEventListener("pointerup", solta); removeEventListener("pointercancel", solta); zonas.remove(); painel(k).classList.remove("viajando"); if (andou && alvo) mover(k, alvo); };
  addEventListener("pointermove", anda); addEventListener("pointerup", solta); addEventListener("pointercancel", solta);
}
function esticar(e, lugar) {
  e.preventDefault();
  const x0 = e.clientX, y0 = e.clientY, t0 = Math.min(teto(lugar), st.tam[lugar]);
  document.body.classList.add("esticando");
  const anda = (ev) => {
    const q = lugar === "esquerda" ? t0 + ev.clientX - x0 : lugar === "direita" ? t0 - ev.clientX + x0 : t0 - ev.clientY + y0, k = em(lugar);
    if (q < LIMITES[lugar][0] * 0.55) { if (st.estado[k] !== "faixa") { st.estado[k] = "faixa"; aplicar(); } return; }
    st.estado[k] = "aberto"; st.tam[lugar] = Math.round(Math.max(LIMITES[lugar][0], Math.min(teto(lugar), q))); aplicar();
  };
  const solta = () => { removeEventListener("pointermove", anda); removeEventListener("pointerup", solta); removeEventListener("pointercancel", solta); document.body.classList.remove("esticando"); guardar(); };
  addEventListener("pointermove", anda); addEventListener("pointerup", solta); addEventListener("pointercancel", solta);
}
export function montar(el) {
  raiz = el;
  const q = lembrar("paineis");
  if (q && valido(q) && JSON.stringify(q) !== JSON.stringify(PADRAO())) { st = q; meu = true; }
  for (const k of Object.keys(NOMES)) {
    const p = painel(k), topo = document.createElement("header");
    topo.className = "pn-topo";
    topo.innerHTML = `<span class="pega-painel" data-dica="Arraste para mudar de lugar">${ic("pega")}<b>${NOMES[k]}</b></span><div class="pn-extra"></div><button class="icone mini-i" data-menu aria-label="Opções de ${NOMES[k]}" aria-haspopup="menu">${ic("lista")}</button><button class="icone mini-i" data-recolher></button>`;
    p.prepend(topo);
    topo.onpointerdown = (e) => { if (!e.target.closest("button, input")) arrastar(e, k); };
    topo.ondblclick = (e) => { if (!e.target.closest("button, input")) mudar(k, st.estado[k] === "faixa" ? "aberto" : "faixa"); };
    $("[data-menu]", topo).onclick = (e) => menuPainel(k, e.currentTarget);
    $("[data-recolher]", topo).onclick = () => mudar(k, st.estado[k] === "faixa" ? "aberto" : "faixa");
    topo.onclick = (e) => { if (st.estado[k] === "faixa" && !e.target.closest("button")) mudar(k, "aberto"); };
  }
  for (const l of Object.keys(LUGARES)) {
    const b = document.createElement("div");
    b.className = "borda-painel"; b.dataset.borda = l; b.tabIndex = 0; b.setAttribute("role", "separator"); b.setAttribute("aria-label", `Tamanho do painel ${LUGARES[l][0].toLowerCase()}`);
    b.onpointerdown = (e) => esticar(e, l);
    b.ondblclick = () => { st.tam[l] = arranjo().tam[l]; guardar(); aplicar(); };
    b.onkeydown = (e) => { const d = { ArrowLeft: -20, ArrowUp: 20, ArrowRight: 20, ArrowDown: -20 }[e.key]; if (!d) return; e.preventDefault(); st.tam[l] = Math.max(LIMITES[l][0], Math.min(teto(l), st.tam[l] + (l === "direita" ? -d : d))); guardar(); aplicar(); };
    raiz.append(b);
  }
  addEventListener("pointerdown", (e) => { if (menuAberto && !e.target.closest?.(".menu") && !menuAberto.ancora.contains(e.target)) fecharMenu(); }, true);
  addEventListener("resize", () => { ajustar(); aplicar(); });
  ajustar();
  aplicar();
}
