/* Montar um SLM em três passos: o que ele cria, com quais dados, e o treino. As peças de dentro continuam à disposição de quem quiser. */
import { $, $$, api, avisar, clone, esc, ic, num, plural, recado, tentar } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, mudou } from "./estado.js";
import { guardarPrevia, pedirPrevia, previaDe } from "./dados.js";
import { modelosDeBase } from "./campos.js";
import { A } from "./canvas.js";
import { TREINO, ligarReceita, receita } from "./receita.js";
import { conferencia, guia, ligarConferencia, ligarGuia } from "./guia-dados.js";
import { ligarPrompt, secaoPrompt } from "./prompt.js";
import { fonteHtml } from "./abertos/fonte.js";

const CRIA = [["texto", "texto", "Textos", "Continua o que você escrever, no estilo do que estudou."], ["imagem", "imagem", "Imagens", "Desenha imagens pequenas, um quadradinho de cada vez."], ["som", "som", "Sons", "Cria sons curtos, uma fatia de cada vez."], ["video", "tocar", "Vídeos", "Cria vídeos curtos, quadro a quadro."], ["decisoes", "caminhos", "Decisões de um agente", "Lê um pedido e escolhe o que o agente deve usar."]];
/* Tamanho: dimensões do embedding e quantas camadas de atenção com feed-forward. */
const TAMANHOS = { pequeno: ["Pequeno", 48, 1], medio: ["Médio", 64, 2], grande: ["Grande", 128, 4] };
const DECISOR = { contexto: 24, vocabulario: 900, modo: "palavra" };
const antes = {};

/* ---------------------------------------------------------------- o desenho de dentro */
/* As peças em fila, ou null se o desenho tem caminhos paralelos. */
function fila(cap) {
  const l = P.filhos(cap).filter((n) => n.tipo === "tokenizador");
  if (l.length !== 1) return null;
  for (;;) { const s = P.fios.filter((f) => f.de === l.at(-1).id).map((f) => P.no(f.para)); if (!s.length) return l; if (s.length > 1 || l.includes(s[0])) return null; l.push(s[0]); }
}
/* As dimensões e as camadas do desenho comum, ou null se as peças de dentro foram trocadas. */
function medidasDe(cap) {
  const l = fila(cap); if (!l) return null;
  const b = (l.length - 4) / 2, molde = ["tokenizador", "embedding", ...Array(Math.max(0, Math.floor(b))).fill(["atencao", "densa"]).flat(), "norma", "proxima"];
  return l.map((n) => n.tipo).join() === molde.join() ? { d: l[1].params.d, camadas: b } : null;
}
function tamanhoDe(cap) { const m = medidasDe(cap); return m && (Object.keys(TAMANHOS).find((k) => TAMANHOS[k][1] === m.d && TAMANHOS[k][2] === m.camadas) || null); }
const porTamanho = (cap, qual) => redesenhar(cap, TAMANHOS[qual][1], TAMANHOS[qual][2]);
function redesenhar(cap, d, camadas) {
  const fs = P.filhos(cap), um = (t) => fs.find((n) => n.tipo === t) || P.novo(t, { pai: cap }), igual = (t, i) => { const l = fs.filter((n) => n.tipo === t); return l[i] || P.novo(t, { pai: cap, ...(l.length ? { params: clone(l.at(-1).params) } : {}) }); };
  const ordem = [um("tokenizador"), um("embedding"), ...Array.from({ length: camadas }, (_, i) => [igual("atencao", i), igual("densa", i)]).flat(), um("norma"), um("proxima")], ids = new Set(ordem.map((n) => n.id)), dentro = new Set(P.filhos(cap).map((n) => n.id));
  ordem[1].params.d = d;
  for (const n of ordem) if (n.tipo === "atencao" && d % n.params.cabecas) n.params.cabecas = 4;
  P.fios = P.fios.filter((f) => !dentro.has(f.de));
  P.nos = P.nos.filter((n) => n.pai !== cap || ids.has(n.id));
  ordem.slice(1).forEach((n, i) => P.fio(ordem[i].id, n.id));
  P.arrumar(cap);
}
const pecaDe = (cap, tipo) => P.filhos(cap).find((n) => n.tipo === tipo);
/* O desenho que serve para decidir: frases curtas, poucas palavras e uma camada. */
export function paraDecidir(cap) {
  porTamanho(cap, "pequeno");
  Object.assign(pecaDe(cap, "tokenizador").params, DECISOR); pecaDe(cap, "embedding").params.posicao = "rotativa";
  Object.assign(P.no(cap).params, TREINO.decisoes);
}

/* ---------------------------------------------------------------- passo 1: o que ele cria */
const soMinha = (f, cap) => P.fios.filter((q) => q.de === f.id).every((q) => q.para === cap);
function criar(cap, qual) {
  const era = P.cria(cap); if (era === qual) return;
  P.guardar();
  const c = P.no(cap), f = P.fonteDe(cap), tipo = { texto: "textos", decisoes: "decisoes" }[qual] || "midia", serve = (n) => n.tipo === tipo && (tipo !== "midia" || n.params.quer === qual);
  let nova = P.nos.find((n) => serve(n) && n !== f && (n.params.arquivo || !P.fios.some((q) => q.de === n.id)));
  if (!nova && f && !f.params.arquivo && soMinha(f, cap)) { f.tipo = tipo; delete f.nome; f.params = clone(cat.blocos[tipo].params); nova = f; }
  /* Dados que a pessoa já trouxe ficam no canvas: o novo bloco entra logo abaixo. */
  nova ||= P.novo(tipo, f ? { x: f.x, y: Math.max(...P.nos.filter((n) => !n.pai && Math.abs(n.x - f.x) < 200).map((n) => n.y + P.tamanho(n).a)) + 34 } : { x: c.x - 300, y: c.y + 23 });
  if (tipo === "midia") nova.params.quer = qual;
  P.ligar(nova.id, cap);
  if (f && f !== nova && !f.params.arquivo && !P.fios.some((q) => q.de === f.id)) P.nos = P.nos.filter((n) => n !== f);
  if (qual === "decisoes") {
    paraDecidir(cap);
    const ag = P.capsulas().find((q) => P.familia(q) === "agente" && (P.nucleo(q.id) === c || !P.nucleo(q.id)));
    if (ag) P.ligar(cap, ag.id);
    P.fios = P.fios.filter((q) => q.de !== cap || P.no(q.para).tipo !== "escrever");
  } else {
    if (era === "decisoes") { porTamanho(cap, "medio"); Object.assign(pecaDe(cap, "tokenizador").params, { contexto: 32, vocabulario: 800 }); }
    Object.assign(c.params, TREINO[qual]);
  }
  Object.assign(c.params, { partida: "zero", base: null });
  mudou(); avisar("selecao");
}

/* ---------------------------------------------------------------- passo 3: técnica */
/* Fine-tuning precisa do mesmo desenho do modelo de partida, então ele é copiado. */
async function continuar(id, base) {
  const d = await api(`/projetos/${P.id}/modelos/${base.cap}/versoes/${base.n}/desenho`), c = P.no(id);
  if (!c) return;
  P.guardar();
  const dentro = new Set(P.filhos(id).map((q) => q.id)), aberta = !!c.aberta, mapa = {};
  P.abrir(id, false);
  P.nos = P.nos.filter((q) => !dentro.has(q.id)); P.fios = P.fios.filter((f) => !dentro.has(f.de));
  for (const n of d.desenho.nos) { const q = P.novo(n.tipo, { ...clone(n), id: undefined, pai: id }); mapa[n.id] = q.id; }
  d.desenho.fios.forEach((f) => { if (mapa[f.de] && mapa[f.para]) P.fio(mapa[f.de], mapa[f.para]); });
  P.abrir(id, aberta);
  antes[id] ||= { passos: c.params.passos, taxa: c.params.taxa, lote: c.params.lote, otimizador: c.params.otimizador };
  /* A taxa só faz sentido junto com o otimizador para o qual foi escolhida. */
  Object.assign(c.params, { partida: "ajuste", base, lote: d.params.lote, otimizador: d.params.otimizador || "adamw", taxa: Math.max(1, Math.round(d.params.taxa / 3)), passos: Math.max(100, Math.round(d.params.passos / 150) * 50) });
  mudou(); avisar("selecao");
  recado(`Copiei o desenho de ${P.no(base.cap) ? P.nomeDe(P.no(base.cap)) : "partida"} e diminuí a taxa e os passos, para ele não esquecer o que já sabe.`);
}
/* Mudanças em Técnica e em Continuar de. */
export function tecnica(n, k, v) {
  if (k === "base" && v) { tentar(() => continuar(n.id, v)); return; }
  const l = k === "partida" && v === "ajuste" && !n.params.base ? modelosDeBase(n) : [];
  if (l.length === 1) { const [cap, q] = l[0][0].split("/"); tentar(() => continuar(n.id, { cap, n: Number(q) })); return; }
  P.guardar();
  n.params[k] = v;
  if (k === "partida" && v === "zero" && antes[n.id]) { Object.assign(n.params, antes[n.id]); delete antes[n.id]; }
  mudou(); avisar("selecao");
}

/* ---------------------------------------------------------------- mostrar */
const passo = (i, titulo, html, feito) => `<section class="passo-slm"><h3><span class="${feito ? "feito" : ""}">${feito ? "✓" : i}</span>${titulo}</h3>${html}</section>`;
function dadosDe(n) {
  const f = P.fonteDe(n.id);
  if (!f) return '<p class="sec">Escolha acima o que ele vai criar.</p>';
  if (!f.params.arquivo) return guia(f);
  const p = previaDe(f); if (!p) pedirPrevia(f);
  const diz = !p ? "Abrindo…" : p.erro ? esc(p.erro) : p.tipo === "tabela" ? `${plural(p.resumo.linhas, "exemplo", "exemplos")}${f.tipo === "textos" ? ", com instrução" : ""}` : p.tipo === "midia" ? plural(p.desc.exemplos, "exemplo", "exemplos") : `${num(p.palavras, 0)} palavras`;
  return `<div class="dado-slm"><button class="botao leve" data-ir="${f.id}"><b>${esc(P.nomeDe(f))}</b></button><small class="sec">${diz}</small><span class="linha junta"><button class="botao mini-b" data-abrir-de="${f.id}">${ic("planilha")}Abrir</button><button class="botao mini-b" data-trazer-de="${f.id}">Trocar</button></span></div>${fonteHtml(f)}${p && !p.erro ? conferencia(n.id) : ""}`;
}
/* ``campos``: os ajustes do catálogo. ``fim``: o que o treino mostra (tempo previsto, botão, resultado). */
export function passosSlm(n, campos, fim) {
  const cria = P.cria(n.id), t = tamanhoDe(n.id), m = medidasDe(n.id), f = P.fonteDe(n.id), info = CRIA.find(([k]) => k === cria), ajuste = n.params.partida === "ajuste";
  const tam = `<div class="campo"><span class="rotulo">Tamanho do modelo</span><div class="segmento">${Object.entries(TAMANHOS).map(([k, [nome]]) => `<button data-tamanho="${k}" aria-pressed="${k === t}" ${ajuste ? "disabled" : ""}>${nome}</button>`).join("")}</div><small>${ajuste ? "No fine-tuning, o tamanho é o do modelo de partida." : t ? `${m.d} dimensões e ${plural(m.camadas, "camada", "camadas")}. Maior aprende mais e demora mais.` : m ? `Sob medida: ${m.d} dimensões e ${plural(m.camadas, "camada", "camadas")}.` : "Sob medida: você mudou as peças de dentro. Escolher um tamanho refaz o desenho."}</small></div>
    ${m ? `<div class="campo"><label for="c-camadas"><span>Camadas</span><output>${m.camadas}</output></label><input type="range" id="c-camadas" data-camadas min="1" max="8" step="1" value="${m.camadas}" ${ajuste ? "disabled" : ""}><small>Uma camada é uma atenção com um feed-forward. O tempo de treino cresce quase na mesma proporção, e mais camadas nem sempre acertam mais. ${cria === "imagem" ? "Nos nossos testes com desenhos, até 4 ajudaram um pouco." : "Nos nossos testes com textos curtos, de 1 a 3 acertaram quase o mesmo."}</small></div>` : ""}
    ${ajuste ? "" : `<button class="botao" data-personalizar>${ic("ajuste")}Personalizar o desenho</button>`}`;
  return `${passo(1, "O que ele vai criar?", `<div class="cria">${CRIA.map(([k, i, nome]) => `<button data-cria="${k}" aria-pressed="${k === cria}">${ic(i)}<span>${nome}</span></button>`).join("")}</div>${info ? `<p class="sec">${info[3]}</p>` : ""}`, !!cria)}
    ${passo(2, "Com quais dados?", dadosDe(n), !!f?.params.arquivo)}
    ${passo(3, "Treinar", `${tam}${campos}${fim}`, !!S.sit[n.id]?.salva)}${receita(n)}${cria === "texto" ? secaoPrompt(n) : ""}`;
}
export function ligarSlm(c, n) {
  $$("[data-cria]", c).forEach((b) => { b.onclick = () => criar(n.id, b.dataset.cria); });
  $$("[data-tamanho]", c).forEach((b) => { b.onclick = () => { const sob = !tamanhoDe(n.id); P.guardar(); porTamanho(n.id, b.dataset.tamanho); mudou(); avisar("selecao"); if (sob) recado("Refiz o desenho de dentro. Ctrl+Z volta ao seu."); }; });
  const cam = $("[data-camadas]", c);
  if (cam) { cam.oninput = () => { $("output", cam.parentElement).textContent = cam.value; }; cam.onchange = () => { const m = medidasDe(n.id); if (!m || Number(cam.value) === m.camadas) return; P.guardar(); redesenhar(n.id, m.d, Number(cam.value)); mudou(); avisar("selecao"); }; }
  const per = $("[data-personalizar]", c); if (per) per.onclick = () => A.personalizar(n.id);
  $$("[data-abrir-de]", c).forEach((b) => { b.onclick = () => A.abrirDados(b.dataset.abrirDe); });
  const ex = $("[data-exemplos-do-agente]", c); if (ex) ex.onclick = () => tentar(() => exemplosDoAgente(ex.dataset.exemplosDoAgente, P.fonteDe(n.id)));
  ligarReceita(c, n); ligarGuia(c); ligarConferencia(c, n.id); ligarPrompt(c, n);
}
/* Cria os exemplos de decisão, ou completa os que já existem com o que ainda falta. */
export async function exemplosDoAgente(ag, fonte) {
  const r = await api(`/projetos/${P.id}/agente/${ag}/exemplos`, { corpo: { arquivo: fonte.params.arquivo || null } }), f = P.no(fonte.id);
  if (!f) return false;
  P.guardar();
  Object.assign(f.params, { arquivo: r.arquivo, fonte: null }); guardarPrevia(f, r.previa);
  mudou(); avisar("selecao");
  recado(r.avisos.length ? `Exemplos criados, mas falta um bloco: ${r.avisos[0]}` : `${plural(r.previa.resumo.linhas, "exemplo pronto", "exemplos prontos")}. Agora é só treinar.`);
  return true;
}
