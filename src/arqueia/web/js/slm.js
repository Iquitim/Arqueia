/* Montar um SLM em três passos: o que ele cria, com quais dados, e o treino. As peças de dentro continuam à disposição de quem quiser. */
import { $, $$, api, avisar, clone, esc, ic, lembrar, num, plural, recado, tentar } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, mudou } from "./estado.js";
import { guardarPrevia, pedirPrevia, previaDe } from "./dados.js";
import { modelosDeBase } from "./campos.js";
import { A } from "./canvas.js";

const CRIA = [["texto", "texto", "Textos", "Continua o que você escrever, no estilo do que estudou."], ["imagem", "imagem", "Imagens", "Desenha imagens pequenas, um quadradinho de cada vez."], ["som", "som", "Sons", "Cria sons curtos, uma fatia de cada vez."], ["video", "tocar", "Vídeos", "Cria vídeos curtos, quadro a quadro."], ["decisoes", "caminhos", "Decisões de um agente", "Lê um pedido e escolhe o que o agente deve usar."]];
const TREINO = { texto: { passos: 1500, lote: 16, taxa: 5 }, imagem: { passos: 900, lote: 16, taxa: 5 }, som: { passos: 700, lote: 16, taxa: 5 }, video: { passos: 700, lote: 16, taxa: 5 }, decisoes: { passos: 300, lote: 32, taxa: 3 } };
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
function tamanhoDe(cap) {
  const l = fila(cap); if (!l) return null;
  const b = (l.length - 4) / 2, molde = ["tokenizador", "embedding", ...Array(Math.max(0, Math.floor(b))).fill(["atencao", "densa"]).flat(), "norma", "proxima"];
  return l.map((n) => n.tipo).join() === molde.join() ? Object.keys(TAMANHOS).find((k) => TAMANHOS[k][1] === l[1].params.d && TAMANHOS[k][2] === b) || null : null;
}
function porTamanho(cap, qual) {
  const [, d, camadas] = TAMANHOS[qual], fs = P.filhos(cap), um = (t) => fs.find((n) => n.tipo === t) || P.novo(t, { pai: cap }), igual = (t, i) => { const l = fs.filter((n) => n.tipo === t); return l[i] || P.novo(t, { pai: cap, ...(l.length ? { params: clone(l.at(-1).params) } : {}) }); };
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
  antes[id] ||= { passos: c.params.passos, taxa: c.params.taxa, lote: c.params.lote };
  Object.assign(c.params, { partida: "ajuste", base, lote: d.params.lote, taxa: Math.max(1, Math.round(d.params.taxa / 3)), passos: Math.max(100, Math.round(d.params.passos / 150) * 50) });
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

/* ---------------------------------------------------------------- a receita, com os nomes usados na área */
function receita(n) {
  const r = cat.receita, p = n.params, decide = P.decide(n), ajuste = p.partida === "ajuste", base = ajuste && p.base && P.no(p.base.cap), aquece = Math.max(10, Math.floor(p.passos * r.aquece));
  const l = [
    [ajuste ? "Fine-tuning" : "Treino do zero", ajuste ? (base ? `de ${esc(P.nomeDe(base))}` : "") : "pesos sorteados", ajuste ? "Começa com os pesos de um SLM pronto e continua com os seus dados." : "O modelo começa sem saber nada. Tudo o que ele aprende vem dos seus dados."],
    decide ? ["Aprendizado supervisionado", "a opção certa", "Cada exemplo traz a resposta. Só o erro na escolha conta, e não o resto da frase."] : ["Aprendizado autossupervisionado", "próximo token", "O próprio dado é a resposta: ele tenta adivinhar cada token e confere com o que veio."],
    ["Entropia cruzada", "a medida do erro", "Pune mais quando ele dá pouca chance ao que era certo."],
    ["Retropropagação", "gradientes", "Volta do erro até cada peso, para saber para que lado corrigir."],
    ["AdamW", `taxa ${num(p.taxa)} ‰`, `O otimizador, que corrige os pesos. Também os encolhe um pouco (weight decay de ${num(100 * r.decai)}%), contra a decoreba.`],
    ["Aquecimento e cosseno", `${num(aquece, 0)} passos subindo`, `A taxa de aprendizado sobe no começo e depois desce até ${num(100 * r.piso)}% do topo.`],
    ["Lotes", `${p.lote} por passo`, `Lê ${p.lote} ${decide ? "pedidos" : "trechos"} antes de cada correção.`],
    ["Corte de gradiente", `em ${num(r.limite)}`, "Impede que um lote estranho estrague os pesos."],
    ...(decide ? [["Omissão de tokens", `${num(100 * r.omite, 0)}%`, "Esconde palavras ao acaso no estudo, para ele aguentar palavras que não conhece."]] : []),
    ["Melhor ponto da prova", "80 / 10 / 10", `Estuda com 80%, escolhe o melhor ponto com 10% e tira a nota nos 10% finais.${decide ? " Depois da nota, treina de novo com tudo." : ""}`],
  ];
  return `<details class="p-secao receita" ${lembrar("receita") === false ? "" : "open"}><summary>Receita do treino</summary><p class="sec">As técnicas que este treino usa, com os ajustes de agora.</p><dl>${l.map(([a, b, c]) => `<div><dt>${a}<em>${b}</em></dt><dd>${c}</dd></div>`).join("")}</dl><p class="sec">Não usa LoRA, destilação nem RLHF: são técnicas que partem de modelos grandes já prontos.</p></details>`;
}

/* ---------------------------------------------------------------- mostrar */
const passo = (i, titulo, html, feito) => `<section class="passo-slm"><h3><span class="${feito ? "feito" : ""}">${feito ? "✓" : i}</span>${titulo}</h3>${html}</section>`;
const agenteDe = (id) => P.fios.filter((f) => f.de === id).map((f) => P.no(f.para)).find((q) => P.familia(q) === "agente");
function dadosDe(n) {
  const f = P.fonteDe(n.id), b = (dado, i, t, c = "") => `<button class="botao ${c}" ${dado}>${ic(i)}${t}</button>`;
  if (!f) return '<p class="sec">Escolha acima o que ele vai criar.</p>';
  if (!f.params.arquivo) {
    if (f.tipo !== "decisoes") return `<div class="linha">${b(`data-trazer-de="${f.id}"`, "subir", "Escolher arquivo", "principal")}${b(`data-exemplo-pronto="${f.id}"`, "novo", "Usar um exemplo pronto")}</div>`;
    const ag = agenteDe(n.id);
    return ag ? `<p class="sec">A Arqueia escreve pedidos para cada bloco ligado a <b>${esc(P.nomeDe(ag))}</b>. Depois, você corrige e acrescenta os seus.</p><div class="linha">${b(`data-exemplos-do-agente="${ag.id}"`, "novo", "Criar os exemplos", "principal")}${b(`data-trazer-de="${f.id}"`, "subir", "Escolher arquivo")}</div>` : `<p class="sec">Ligue este SLM a um agente, e a Arqueia cria os exemplos com o que ele pode usar.</p><div class="linha">${b(`data-trazer-de="${f.id}"`, "subir", "Escolher arquivo")}</div>`;
  }
  const p = previaDe(f); if (!p) pedirPrevia(f);
  const diz = !p ? "Abrindo…" : p.erro ? esc(p.erro) : f.tipo === "decisoes" ? plural(p.resumo.linhas, "exemplo", "exemplos") : p.tipo === "midia" ? plural(p.desc.exemplos, "exemplo", "exemplos") : `${num(p.palavras, 0)} palavras`;
  return `<div class="dado-slm"><button class="botao leve" data-ir="${f.id}"><b>${esc(P.nomeDe(f))}</b></button><small class="sec">${diz}</small><span class="linha junta"><button class="botao mini-b" data-abrir-de="${f.id}">${ic("planilha")}Abrir</button><button class="botao mini-b" data-trazer-de="${f.id}">Trocar</button></span></div>`;
}
/* ``campos``: os ajustes do catálogo. ``fim``: o que o treino mostra (tempo previsto, botão, resultado). */
export function passosSlm(n, campos, fim) {
  const cria = P.cria(n.id), t = tamanhoDe(n.id), f = P.fonteDe(n.id), info = CRIA.find(([k]) => k === cria), ajuste = n.params.partida === "ajuste";
  const tam = `<div class="campo"><span class="rotulo">Tamanho do modelo</span><div class="segmento">${Object.entries(TAMANHOS).map(([k, [nome]]) => `<button data-tamanho="${k}" aria-pressed="${k === t}" ${ajuste ? "disabled" : ""}>${nome}</button>`).join("")}</div><small>${ajuste ? "No fine-tuning, o tamanho é o do modelo de partida." : t ? `${TAMANHOS[t][1]} dimensões e ${plural(TAMANHOS[t][2], "camada", "camadas")} de atenção e feed-forward. Maior aprende mais e demora mais.` : "Sob medida: você mudou as peças de dentro. Escolher um tamanho refaz o desenho."}</small></div>`;
  return `${passo(1, "O que ele vai criar?", `<div class="cria">${CRIA.map(([k, i, nome]) => `<button data-cria="${k}" aria-pressed="${k === cria}">${ic(i)}<span>${nome}</span></button>`).join("")}</div>${info ? `<p class="sec">${info[3]}</p>` : ""}`, !!cria)}
    ${passo(2, "Com quais dados?", dadosDe(n), !!f?.params.arquivo)}
    ${passo(3, "Treinar", `${tam}${campos}${fim}`, !!S.sit[n.id]?.salva)}${receita(n)}`;
}
export function ligarSlm(c, n) {
  $$("[data-cria]", c).forEach((b) => { b.onclick = () => criar(n.id, b.dataset.cria); });
  $$("[data-tamanho]", c).forEach((b) => { b.onclick = () => { const sob = !tamanhoDe(n.id); P.guardar(); porTamanho(n.id, b.dataset.tamanho); mudou(); avisar("selecao"); if (sob) recado("Refiz o desenho de dentro. Ctrl+Z volta ao seu."); }; });
  $$("[data-abrir-de]", c).forEach((b) => { b.onclick = () => A.abrirDados(b.dataset.abrirDe); });
  const ex = $("[data-exemplos-do-agente]", c); if (ex) ex.onclick = () => tentar(() => exemplosDoAgente(ex.dataset.exemplosDoAgente, P.fonteDe(n.id)));
  const r = $(".receita", c); if (r) r.ontoggle = () => lembrar("receita", r.open);
}
/* Cria os exemplos de decisão, ou completa os que já existem com o que ainda falta. */
export async function exemplosDoAgente(ag, fonte) {
  const r = await api(`/projetos/${P.id}/agente/${ag}/exemplos`, { corpo: { arquivo: fonte.params.arquivo || null } }), f = P.no(fonte.id);
  if (!f) return false;
  P.guardar();
  f.params.arquivo = r.arquivo; guardarPrevia(f, r.previa);
  mudou(); avisar("selecao");
  recado(r.avisos.length ? `Exemplos criados, mas falta um bloco: ${r.avisos[0]}` : `${plural(r.previa.resumo.linhas, "exemplo pronto", "exemplos prontos")}. Agora é só treinar.`);
  return true;
}
