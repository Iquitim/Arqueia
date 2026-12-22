/* As abas do alto: os projetos abertos, um ao lado do outro. Cada aba lembra o desfazer, o bloco escolhido e a posição do canvas. */
import { $, $$, api, avisar, dialogo, esc, ic, lembrar, ouvir, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, abrirProjeto, treinando } from "./estado.js";
import { C } from "./canvas.js";
import { F, salvar } from "./arquivo.js";

/* ``l``: { id, nome, falta: o arquivo está atrás do projeto, treino: { bloco: nome } } */
let l = [], el = null, espia = null, trocando = false;
const vistas = {};
const da = (id) => l.find((a) => a.id === id), vazia = () => P.id && !P.nos.length && !P.pode().desfazer && !F.arquivo && /^Novo projeto( \d+)?$/.test(P.nome);
export const abertas = () => l.map((a) => a.id);

function guardar() { lembrar("abas", l.map(({ id, nome }) => ({ id, nome }))); api("/abas", { method: "PUT", corpo: { ids: abertas() } }).catch(() => {}); }
function pintar() {
  if (!el) return;
  const foco = document.activeElement?.dataset?.aba, um = l.length === 1;
  el.innerHTML = `<div class="abas-lista" role="tablist" aria-label="Projetos abertos">${l.map((a) => { const eu = a.id === P.id, treina = Object.keys(a.treino || {}).length || (eu && P.capsulas().some((c) => treinando(c.id))); return `<div class="aba-p${eu ? " eu" : ""}"><button role="tab" data-aba="${a.id}" aria-selected="${eu}" tabindex="${eu ? 0 : -1}" data-dica="${esc(a.nome)}${treina ? ": treinando" : a.falta ? ": falta salvar no arquivo" : ""}">${treina ? '<i class="aba-sinal treina"></i>' : a.falta ? '<i class="aba-sinal"></i>' : ""}<span>${esc(a.nome)}</span></button><button class="icone aba-x" data-fecha-aba="${a.id}" aria-label="Fechar a aba ${esc(a.nome)}" data-dica="Fechar a aba. O projeto continua guardado" ${um && vazia() ? "disabled" : ""}>${ic("fechar")}</button></div>`; }).join("")}</div><button class="icone mini-i" data-nova-aba aria-label="Novo projeto em outra aba" data-dica="Novo projeto em outra aba (Ctrl+N)">${ic("mais")}</button>`;
  $$("[data-aba]", el).forEach((b) => {
    b.onclick = () => ir(b.dataset.aba);
    b.onauxclick = (e) => { if (e.button === 1) fechar(b.dataset.aba); };
    b.onkeydown = (e) => { const k = l.findIndex((a) => a.id === b.dataset.aba), n = { ArrowRight: k + 1, ArrowLeft: k - 1 + l.length, Home: 0, End: l.length - 1 }[e.key]; if (n !== undefined) { e.preventDefault(); $$("[data-aba]", el)[n % l.length].focus(); } else if (e.key === "Delete") { e.preventDefault(); e.stopPropagation(); fechar(b.dataset.aba); } };
  });
  $$("[data-fecha-aba]", el).forEach((b) => { b.onclick = () => fechar(b.dataset.fechaAba); });
  $("[data-nova-aba]", el).onclick = nova;
  if (foco) $(`[data-aba="${CSS.escape(foco)}"]`, el)?.focus({ preventScroll: true });
  $(".eu", el)?.scrollIntoView({ block: "nearest", inline: "nearest" });
}

/* ---------------------------------------------------------------- trocar, abrir e fechar */
async function com(f) { if (trocando) return; trocando = true; try { await tentar(f); } finally { trocando = false; } }
/* A troca termina quando o projeto aparece. A execução dos blocos segue, e não prende as abas. */
let apareceu = null;
const abrir = (id) => new Promise((certo, errado) => { apareceu = certo; abrirProjeto(id).then(certo, (e) => { if (P.id === id) recado(e.message); errado(e); }); });
export const ir = (id) => com(async () => { if (id !== P.id) await abrir(id); });
export const vizinha = (passo) => { if (l.length > 1) ir(l[(l.findIndex((a) => a.id === P.id) + passo + l.length) % l.length].id); };
/* Um projeto novo que ficou vazio é aproveitado, para o botão não encher a lista de projetos sem nada. */
export const nova = () => com(async () => {
  const ps = await api("/projetos"), livre = ps.find((p) => !p.estragado && !p.blocos && !p.modelos && /^Novo projeto( \d+)?$/.test(p.nome) && !da(p.id));
  if (livre) { await abrir(livre.id); return; }
  let n = 1; const nome = () => (n === 1 ? "Novo projeto" : `Novo projeto ${n}`);
  while (ps.some((p) => p.nome === nome())) n++;
  await abrir((await api("/projetos", { corpo: { nome: nome() } })).id);
});
export const fechar = (id = P.id) => com(async () => {
  const a = da(id); if (!a || (l.length === 1 && vazia())) return;
  if (a.falta) {
    if (id !== P.id) await abrir(id);
    const quer = !F.arquivo || F.arquivo.salvo ? "nao" : await perguntar(F.arquivo.nome);
    if (!quer || (quer === "sim" && !(await salvar()))) return;
  }
  const k = l.indexOf(a), outra = l[k + 1] || l[k - 1];
  if (id === P.id) {
    if (outra) await abrir(outra.id);
    else { trocando = false; await nova(); if (P.id === id) return; }
  }
  tirar(id);
  recado(`${a.nome} saiu das abas. Ele continua em Projetos.`);
});
const perguntar = (nome) => new Promise((r) => {
  let q = null;
  const d = dialogo("Salvar no arquivo antes de fechar?", `<p>${esc(nome)} está atrás do projeto. Sem salvar, as mudanças continuam guardadas na Arqueia, em Projetos.</p><div class="linha fim"><button class="botao" data-cancela>Cancelar</button><button class="botao" data-nao>Fechar sem salvar</button><button class="botao principal" data-sim>Salvar e fechar</button></div>`, (e) => { for (const [k, v] of [["cancela", null], ["nao", "nao"], ["sim", "sim"]]) $(`[data-${k}]`, e).onclick = () => { q = v; e.close(); }; }, "pequeno");
  (d || $("#dialogo")).addEventListener("close", () => r(q), { once: true });
});
/* Também para o projeto que foi excluído. */
export function tirar(id) { l = l.filter((a) => a.id !== id); delete vistas[id]; guardar(); pintar(); }
export const depoisDe = (id) => { const k = l.findIndex((a) => a.id === id); return (l[k + 1] || l[k - 1])?.id; };

/* ---------------------------------------------------------------- o que cada aba lembra */
/* Ligados ao montar, para virem depois dos do app: a posição guardada vale mais que o enquadramento inicial. */
function ligar() {
  ouvir("saindo", () => {
    const a = da(P.id); if (!a) return;
    if (vazia()) { a.vazia = true; return; }
    vistas[P.id] = { visao: C.visao(), sel: P.sel, historia: P.historia() };
    a.treino = Object.fromEntries(P.capsulas().filter((c) => treinando(c.id)).map((c) => [c.id, P.nomeDe(c)]));
  });
  ouvir("projeto", () => {
    let a = da(P.id);
    const v = vistas[P.id];
    if (v) { P.lembrar(v.historia); if (P.no(v.sel)) P.sel = v.sel; avisar("selecao"); C.voltarA(v.visao); }
    /* O projeto novo e intocado dá o lugar ao que foi aberto por cima dele. */
    if (!a) { a = { id: P.id }; const k = l.findIndex((q) => q.vazia); if (k >= 0 && !trocando) l[k] = a; else l.push(a); }
    l.forEach((q) => { delete q.vazia; });
    a.nome = P.nome; a.treino = {}; guardar(); pintar(); apareceu?.(); apareceu = null; espiar();
  });
  ouvir("situacao", () => { const a = da(P.id); if (a && a.nome !== P.nome) { a.nome = P.nome; guardar(); pintar(); } });
  ouvir("arquivo", () => { const a = da(P.id), f = !!(F.arquivo && !F.arquivo.salvo); if (a && !!a.falta !== f) { a.falta = f; pintar(); } });
  ouvir("treino", (cap, comecou, fim) => { if (comecou || fim) pintar(); });
}
/* Um treino continua com a aba atrás das outras. Quando termina, a Arqueia avisa. */
function espiar() {
  if (espia || !l.some((a) => a.id !== P.id && Object.keys(a.treino || {}).length)) return;
  espia = setTimeout(async () => {
    for (const a of l) for (const [cap, nome] of Object.entries(a.id === P.id ? {} : a.treino || {})) {
      const t = await api(`/projetos/${a.id}/modelos/${cap}/andamento?desde=999999999`).catch(() => null);
      if (t && ["na fila", "preparando", "executando", "pausando", "guardando"].includes(t.estado)) continue;
      if (!a.treino?.[cap]) continue;
      delete a.treino[cap]; pintar();
      if (a.id !== P.id && ["concluído", "falhou"].includes(t?.estado)) { recado(`${nome}, em ${a.nome}, ${t.estado === "falhou" ? "parou com um erro" : "terminou o treino"}.`, { nome: "Ir para a aba", faz: () => ir(a.id) }); avisar("terminou", nome, t.estado); }
    }
    espia = null; espiar();
  }, 2500);
}

export function montar(raiz, ps) {
  el = raiz; ligar();
  const vivos = new Map(ps.filter((p) => !p.estragado).map((p) => [p.id, p.nome]));
  l = (lembrar("abas") || []).filter((a) => vivos.has(a?.id)).map((a) => ({ id: a.id, nome: vivos.get(a.id) }));
  pintar();
}
