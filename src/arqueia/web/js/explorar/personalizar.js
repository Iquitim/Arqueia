/* Personalizar o Transformer no próprio diagrama. Tudo acontece em um rascunho: o canvas e as versões treinadas só mudam quando a pessoa pede. */
import { $, $$, api, clone, confirmar, duracao, esc, ic, num, recado, tentar } from "../base.js";
import { cat, P } from "../projeto.js";
import { S, doModelo, garantir, mudou } from "../estado.js";
import { camposHtml, ligarCampos } from "../campos.js";
import { A } from "../canvas.js";
import { COR, camadas } from "./diagrama.js";

const MEIO = ["atencao", "densa", "vizinhanca", "norma"], PONTAS = ["tokenizador", "embedding", "proxima"];
const nomeDe = (p) => cat.blocos[p.tipo].nome;
/* As mesmas peças do catálogo, montadas de três jeitos conhecidos. */
const PARTIDAS = {
  classico: ["Clássico", "Como no artigo de 2017: posição aprendida, normalização depois e ReLU.", { posicao: "aprendida" }, [["atencao", { norma: "depois" }], ["densa", { norma: "depois", ativacao: "relu" }]], false],
  atual: ["Atual", "Como nos modelos abertos de hoje: RoPE, RMSNorm antes e SwiGLU.", { posicao: "rotativa" }, [["atencao", { norma: "antes" }], ["densa", { norma: "antes", ativacao: "swiglu" }]], true],
  ollama: ["Compatível com Ollama", "O desenho Atual, com tokens por parte (BPE) e sem viés na saída. Depois do treino, ele pode ir para o Ollama.", { posicao: "rotativa" }, [["atencao", { norma: "antes", atalho: true }], ["densa", { norma: "antes", atalho: true, ativacao: "swiglu" }]], true, { modo: "parte" }, { vies: false }],
  sem: ["Sem atenção", "Só convolução causal e feed-forward. É leve, e não enxerga longe.", { posicao: "sem" }, [["vizinhanca", { janela: 4 }], ["densa", {}]], true],
};

/* ---------------------------------------------------------------- o rascunho */
let conta = 0;
const nova = (tipo, params = {}) => ({ id: `rascunho${++conta}`, tipo, params: { ...clone(cat.blocos[tipo].params), ...params } });
const doCanvas = (cap) => ({ nos: P.filhos(cap).map((n) => ({ id: n.id, tipo: n.tipo, nome: n.nome, params: clone(n.params) })), fios: P.fiosDentro(cap).map((f) => ({ de: f.de, para: f.para })) });
/* As peças em fila, ou null quando o desenho tem caminhos paralelos. */
function fila(s) {
  const l = s.nos.filter((n) => n.tipo === "tokenizador");
  if (l.length !== 1) return null;
  for (;;) { const q = s.fios.filter((f) => f.de === l.at(-1).id).map((f) => s.nos.find((n) => n.id === f.para)); if (!q.length) break; if (q.length > 1 || l.includes(q[0])) return null; l.push(q[0]); }
  return l.length === s.nos.length && PONTAS.every((t) => l.some((n) => n.tipo === t)) ? l : null;
}
function enfileirar(s, l) { s.nos = l; s.fios = l.slice(1).map((n, i) => ({ de: l[i].id, para: n.id })); }
const grupos = (l) => camadas(l);
const doMeio = (g) => g.every((p) => MEIO.includes(p.tipo));

function mudar(s, f, chave = null) {
  const agora = Date.now();
  if (!chave || chave !== s.chave || agora - s.hora > 1500) { s.passado.push(clone({ nos: s.nos, fios: s.fios })); if (s.passado.length > 60) s.passado.shift(); }
  s.chave = chave; s.hora = agora;
  f(); calcular(s);
}
function desfazer(s) { const q = s.passado.pop(); if (!q) return; Object.assign(s, q, { chave: null }); if (!s.nos.some((n) => n.id === s.sel)) s.sel = null; pintar(s); calcular(s); }
const mexeu = (s) => JSON.stringify([s.nos, s.fios]) !== s.inicio;

function partir(s, qual) {
  const [, , emb, camada, norma, tk = {}, fim = { vies: true }] = PARTIDAS[qual], um = (t) => clone(s.nos.find((n) => n.tipo === t) || nova(t)), l = fila(s), n = Math.max(1, Math.min(8, l ? grupos(l).filter((g) => g.some((p) => ["atencao", "vizinhanca"].includes(p.tipo))).length : 2));
  const cabecas = s.nos.find((q) => q.tipo === "atencao")?.params.cabecas || 4, tok = um("tokenizador"), e = um("embedding"), ultima = um("proxima"), guardadas = {};
  Object.assign(e.params, emb); Object.assign(tok.params, tk); Object.assign(ultima.params, fim);
  /* A peça que continua do mesmo tipo e no mesmo lugar continua sendo a mesma: as diferenças ficam curtas. */
  const pega = (t, p) => { const k = guardadas[t] = (guardadas[t] ?? -1) + 1, velha = s.nos.filter((q) => q.tipo === t)[k], out = nova(t, { ...(t === "atencao" ? { cabecas } : {}), ...p }); if (velha) { out.id = velha.id; out.nome = velha.nome; } return out; };
  enfileirar(s, [tok, e, ...Array.from({ length: n }, () => camada.map(([t, p]) => pega(t, p))).flat(), ...(norma ? [pega("norma", {})] : []), ultima]);
}
function acrescentar(s, tipos) {
  const l = fila(s), gs = grupos(l), onde = gs.findIndex((g) => g.some((p) => p.id === s.sel) && doMeio(g)), ps = tipos.map((t) => { const igual = l.filter((p) => p.tipo === t).at(-1); return nova(t, igual ? clone(igual.params) : {}); });
  /* Depois do que está escolhido. Sem escolha, no alto, mas antes da normalização final. */
  let i = onde >= 0 ? l.indexOf(gs[onde].at(-1)) + 1 : l.length - 1;
  if (onde < 0 && l[i - 1].tipo === "norma") i--;
  enfileirar(s, [...l.slice(0, i), ...ps, ...l.slice(i)]); s.sel = ps[0].id;
}
function emGrupo(s, k, acao) {
  const gs = grupos(fila(s)), g = gs[k];
  if (acao === "tira") { gs.splice(k, 1); if (g.some((p) => p.id === s.sel)) s.sel = null; }
  else if (acao === "copia") { const c = g.map((p) => nova(p.tipo, clone(p.params))); gs.splice(k + 1, 0, c); s.sel = c[0].id; }
  else { const d = acao === "sobe" ? 1 : -1; [gs[k], gs[k + d]] = [gs[k + d], gs[k]]; }
  enfileirar(s, gs.flat());
}

const ehCamada = (g) => doMeio(g) && g.some((p) => p.tipo !== "norma");
/* A camada que o botão de menos tira: a escolhida ou, sem escolha, a do alto. A vizinha fica escolhida, para tirar outra em seguida. */
function qualSai(s) { const gs = grupos(fila(s)), k = gs.findIndex((g) => ehCamada(g) && g.some((p) => p.id === s.sel)); return k >= 0 ? k : gs.findLastIndex(ehCamada); }
function tirarCamada(s, k = qualSai(s)) {
  const gs = grupos(fila(s)); if (gs.filter(ehCamada).length < 2) return;
  const viz = [gs[k - 1], gs[k + 1]].find((g) => g && ehCamada(g));
  mudar(s, () => { emGrupo(s, k, "tira"); s.sel = viz?.[0].id || null; }); pintar(s);
}

/* ---------------------------------------------------------------- abrir */
export async function montar(s) {
  await garantir();
  Object.assign(s, doCanvas(s.cap), { sel: null, passado: [], r: null, chave: null, hora: 0 });
  s.inicio = JSON.stringify([s.nos, s.fios]);
  s.sel = (s.nos.find((n) => n.tipo === "atencao") || s.nos.find((n) => n.tipo === "vizinhanca") || s.nos[0])?.id || null;
  s.el.innerHTML = '<div class="ex-texto pz"><aside class="ex-diagrama" aria-label="Desenho do rascunho"></aside><section class="ex-centro"><div class="ex-area"></div></section><aside class="ex-lado" aria-live="polite"></aside></div>';
  pintar(s); await calcular(s);
}
async function calcular(s) {
  const vez = (s.vez = (s.vez || 0) + 1);
  await new Promise((r) => setTimeout(r, 120));
  if (vez !== s.vez || !s.vivo) return;
  try { const r = await api(`${doModelo(s.cap)}/rascunho`, { corpo: { nos: s.nos.map(({ id, tipo, params }) => ({ id, tipo, params, pai: s.cap })), fios: s.fios } }); if (vez === s.vez && s.vivo) { s.r = r; s.falha = null; lado(s); diagrama(s); } } catch (e) { if (vez === s.vez && s.vivo) { s.r = null; s.falha = e.message; lado(s); } }
}
export function pintar(s) { if (!$(".pz", s.el)) return; diagrama(s); centro(s); lado(s); }

/* ---------------------------------------------------------------- o diagrama que se edita */
const DIZ = { atencao: (p) => `${p.cabecas} ${p.cabecas === 1 ? "cabeça" : "cabeças"}`, densa: (p) => `${p.expansao}×, ${{ gelu: "GELU", relu: "ReLU", swiglu: "SwiGLU" }[p.ativacao]}`, vizinhanca: (p) => `vê ${p.janela} tokens`, tokenizador: (p) => `vê ${p.contexto} tokens`, embedding: (p) => `${p.d} dimensões, ${{ aprendida: "posição aprendida", rotativa: "RoPE", sem: "sem posição" }[p.posicao]}`, norma: () => "RMSNorm", proxima: () => "logits e softmax", somar: () => "soma" };
function diagrama(s) {
  const el = $(".ex-diagrama", s.el), l = fila(s), ruins = new Set((s.r?.problemas || []).map((p) => p.no)), foco = document.activeElement?.dataset?.f;
  const caixa = (p) => `<button class="tf-peca ${COR[p.tipo]}${ruins.has(p.id) ? " ruim" : ""}" data-peca="${p.id}" data-f="p${p.id}" aria-pressed="${s.sel === p.id}"><b>${esc(p.nome || nomeDe(p))}</b><small>${esc(DIZ[p.tipo](p.params))}${p.params.norma && p.params.norma !== "sem" ? `, norma ${p.params.norma}` : ""}</small></button>`;
  let html;
  if (!l) html = `<p class="nota-aviso">Este desenho tem caminhos paralelos ou peças soltas. Aqui dá para mudar os ajustes de cada peça. Para mudar a ordem, use o canvas ou um ponto de partida.</p>${s.nos.map((p) => caixa(p)).join("")}`;
  else {
    const gs = grupos(l), total = gs.filter(ehCamada).length; let n = 0;
    html = gs.map((g, k) => {
      if (!doMeio(g)) return g.map(caixa).join("");
      const eh = g.some((p) => p.tipo !== "norma"), nome = eh ? `Camada ${++n}` : "Normalização", b = (a, icone, t, pode) => `<button class="icone mini-i ${a}" data-g="${k}" data-acao-g="${a}" data-f="${a}${g[0].id}" aria-label="${t} ${nome}" data-dica="${pode || a !== "tira" ? t : "O desenho precisa de pelo menos uma camada"}" ${pode ? "" : "disabled"}>${ic(icone)}</button>`;
      return `<div class="pz-camada"><div class="pz-topo"><small>${eh && total > 1 ? `${nome} de ${total}` : nome}</small><span>${b("sobe", "abre", "Subir", gs[k + 1] && doMeio(gs[k + 1]))}${b("desce", "desce", "Descer", gs[k - 1] && doMeio(gs[k - 1]))}${b("copia", "copiar", "Duplicar", total < 24)}${b("tira", "lixo", "Remover", eh ? total > 1 : true)}</span></div>${[...g].reverse().map(caixa).join("")}</div>`;
    }).reverse().join('<i class="pz-seta"></i>');
    html = `<div class="linha junta pz-mais"><span class="pz-conta-c" role="group" aria-label="Número de camadas"><button class="icone mini-i" data-menos-camada aria-label="Tirar uma camada" data-dica="${total > 1 ? "Tirar a camada escolhida (Delete)" : "O desenho precisa de pelo menos uma camada"}" ${total > 1 ? "" : "disabled"}>${ic("menos")}</button><output aria-live="polite">${total} ${total === 1 ? "camada" : "camadas"}</output><button class="icone mini-i" data-mais-camada aria-label="Acrescentar uma camada" data-dica="Acrescentar uma camada" ${total < 24 ? "" : "disabled"}>${ic("mais")}</button></span><select class="curta" data-mais-peca aria-label="Acrescentar uma peça"><option value="">Peça…</option>${MEIO.map((t) => `<option value="${t}">${esc(cat.blocos[t].nome)}</option>`).join("")}</select><span class="vao"></span><button class="icone mini-i" data-desfaz-r aria-label="Desfazer" data-dica="Desfazer (Ctrl+Z)" ${s.passado.length ? "" : "disabled"}>${ic("desfazer")}</button></div>${html}`;
  }
  const desce = el.scrollTop;
  el.innerHTML = `<div class="pz-pilha">${html}</div>`; el.scrollTop = desce;
  if (foco) $(`[data-f="${CSS.escape(foco)}"]`, el)?.focus({ preventScroll: true });
  $$("[data-peca]", el).forEach((b) => { b.onclick = () => { s.sel = b.dataset.peca; diagrama(s); centro(s); }; });
  $$("[data-acao-g]", el).forEach((b) => { b.onclick = () => { const k = Number(b.dataset.g); if (b.dataset.acaoG === "tira" && ehCamada(grupos(fila(s))[k])) { tirarCamada(s, k); return; } mudar(s, () => emGrupo(s, k, b.dataset.acaoG)); pintar(s); }; });
  $("[data-menos-camada]", el)?.addEventListener("click", () => tirarCamada(s));
  const q = (sel, f) => { const b = $(sel, el); if (b) f(b); };
  q("[data-mais-camada]", (b) => { b.onclick = () => { mudar(s, () => acrescentar(s, ["atencao", "densa"])); pintar(s); }; });
  q("[data-mais-peca]", (b) => { b.onchange = () => { const t = b.value; if (t) { mudar(s, () => acrescentar(s, [t])); pintar(s); } }; });
  q("[data-desfaz-r]", (b) => { b.onclick = () => desfazer(s); });
}
/* ---------------------------------------------------------------- a peça escolhida */
function centro(s) {
  const el = $(".ex-area", s.el), p = s.nos.find((n) => n.id === s.sel);
  if (!p) { el.innerHTML = '<p class="ex-guia">Escolha uma peça no desenho para mudar os ajustes dela.</p>'; return; }
  const b = cat.blocos[p.tipo], iguais = s.nos.filter((n) => n.tipo === p.tipo && n !== p), l = fila(s), sozinha = l && MEIO.includes(p.tipo), desce = el.scrollTop;
  el.innerHTML = `<div class="pz-peca"><div class="ex-nome"><h3>${esc(p.nome || b.nome)}</h3>${b.tecnico ? `<small class="sec">${esc(b.tecnico)}</small>` : ""}</div><p class="ex-guia">${esc(b.como)}</p>${b.campos.length ? camposHtml(p, true) : '<p class="sec">Esta peça não tem ajustes.</p>'}<div class="linha">${iguais.length && b.campos.length ? `<button class="botao" data-iguais>${ic("copiar")}Usar estes ajustes nas outras ${iguais.length === 1 ? "" : `${iguais.length} `}peças iguais</button>` : ""}${sozinha ? `<button class="botao" data-tira-peca>${ic("lixo")}Remover só esta peça</button>` : ""}</div></div>`;
  el.scrollTop = desce;
  ligarCampos(el, p, (k, v, refaz) => { if (!k) return; mudar(s, () => { p.params[k] = v; }, `${p.id}.${k}`); diagrama(s); if (refaz) { const f = document.activeElement?.dataset; centro(s); if (f?.opcao) $(`[data-opcao="${f.opcao}"][data-valor="${f.valor}"]`, el)?.focus({ preventScroll: true }); } });
  const i = $("[data-iguais]", el), t = $("[data-tira-peca]", el);
  if (i) i.onclick = () => { mudar(s, () => { for (const n of iguais) n.params = clone(p.params); }); diagrama(s); recado("Ajustes copiados para as peças iguais."); };
  if (t) t.onclick = () => { mudar(s, () => { enfileirar(s, l.filter((n) => n !== p)); s.sel = null; }); pintar(s); };
}
/* ---------------------------------------------------------------- o que muda */
const muda = (a, b) => { if (!a || a === b) return ""; const d = Math.round((100 * (b - a)) / a); return Math.abs(d) < 1 ? "" : `<em>${d > 0 ? "+" : "−"}${num(Math.abs(d), 0)}%</em>`; };
function lado(s) {
  const el = $(".ex-lado", s.el), r = s.r, k = r?.custo, a = r?.antes, uso = S.sit[s.cap]?.uso, mudou2 = mexeu(s);
  const linha = (nome, de, para, f, sinal) => `<div class="pz-conta"><span>${nome}</span><b>${f(para)}</b><small>${de && de !== para ? `era ${f(de)}` : "como no canvas"}</small>${sinal}</div>`;
  const conserto = (p) => Object.entries(p.conserto || {}).map(([c, v]) => { const n = s.nos.find((q) => q.id === p.no), campo = n && cat.blocos[n.tipo].campos.find((q) => q.k === c); return campo ? `${campo.nome.toLowerCase()}: ${campo.opcoes?.find?.(([o]) => o === v)?.[1] ?? v}` : ""; }).filter(Boolean).join(", ");
  el.innerHTML = `<div class="pilha"><h3>Pontos de partida</h3><div class="pz-partidas">${Object.entries(PARTIDAS).map(([q, [nome, diz]]) => `<button data-partida="${q}"><b>${nome}</b><small>${diz}</small></button>`).join("")}</div></div>
    ${s.falha ? `<div class="problema">${esc(s.falha)}</div>` : ""}${(r?.problemas || []).map((p, i) => `<div class="problema"><span>${esc(p.texto)}</span>${conserto(p) ? `<button class="botao mini-b" data-conserta="${i}">Consertar: ${esc(conserto(p))}</button>` : ""}</div>`).join("")}
    ${k ? `<div class="pilha"><h3>Tamanho e tempo</h3>${linha("Parâmetros", a?.parametros, k.parametros, (v) => num(v, 0), muda(a?.parametros, k.parametros))}${linha("Treino, cerca de", a?.segundos, k.segundos, duracao, muda(a?.segundos, k.segundos))}</div>` : !r && !s.falha ? '<p class="sec">Conferindo o desenho…</p>' : ""}
    ${r ? `<div class="pilha"><h3>Diferenças para o canvas</h3>${r.diferencas.length ? `<ul class="pz-dif">${r.diferencas.slice(0, 12).map((d) => `<li>${esc(d)}</li>`).join("")}${r.diferencas.length > 12 ? `<li>e mais ${r.diferencas.length - 12}</li>` : ""}</ul>` : `<p class="sec">${r.igual || !mudou2 ? "Nenhuma. O rascunho é igual ao desenho do canvas." : "Só a ordem das peças mudou."}</p>`}</div>` : ""}
    <div class="pilha">${r && !r.problemas.length && !r.igual ? `<p class="${r.salva ? "sec" : "nota-aviso"}">${r.salva ? `Esta arquitetura já foi treinada: é a versão ${r.salva}.` : `<b>Uma arquitetura nova precisa de treino.</b> Os pesos de hoje não servem para ela. ${uso ? `O fluxo continua com a versão ${uso} até você trocar.` : ""}`}</p>` : ""}${r?.igual || r?.salva ? "" : `<button class="botao principal" data-treina-r ${r && !r.problemas.length ? "" : "disabled"}>${ic("tocar")}Treinar esta arquitetura</button>`}<button class="botao" data-usa-r ${r && !r.igual && mudou2 ? "" : "disabled"}>${ic("certo")}Usar no canvas</button>${mudou2 ? `<button class="botao leve" data-volta-r>${ic("desfazer")}Voltar ao desenho do canvas</button>` : ""}</div>`;
  $$("[data-partida]", el).forEach((b) => { b.onclick = () => { mudar(s, () => partir(s, b.dataset.partida)); s.sel = s.nos.find((n) => MEIO.includes(n.tipo))?.id || null; pintar(s); }; });
  $$("[data-conserta]", el).forEach((b) => { b.onclick = () => { const p = r.problemas[b.dataset.conserta], n = s.nos.find((q) => q.id === p.no); mudar(s, () => { Object.assign(n.params, p.conserto); }); s.sel = n.id; pintar(s); }; });
  const q = (sel, f) => { const b = $(sel, el); if (b) b.onclick = f; };
  q("[data-usa-r]", () => { aplicar(s); s.fechar(); recado("O canvas agora tem este desenho. Ctrl+Z volta ao de antes."); });
  q("[data-treina-r]", () => tentar(() => treinar(s)));
  q("[data-volta-r]", () => { mudar(s, () => Object.assign(s, doCanvas(s.cap))); if (!s.nos.some((n) => n.id === s.sel)) s.sel = null; pintar(s); });
}

/* ---------------------------------------------------------------- levar para o canvas */
function aplicar(s) {
  const c = P.no(s.cap), aberta = !!c.aberta, mapa = {}, velhas = Object.fromEntries(P.filhos(s.cap).map((n) => [n.id, n]));
  P.guardar(); P.abrir(s.cap, false);
  P.nos = P.nos.filter((n) => n.pai !== s.cap); P.fios = P.fios.filter((f) => !velhas[f.de] && !velhas[f.para]);
  for (const n of s.nos) { const v = velhas[n.id], q = P.novo(n.tipo, { ...(v ? { id: n.id } : {}), pai: s.cap, params: clone(n.params), ...(n.nome ? { nome: n.nome } : {}) }); mapa[n.id] = q.id; }
  s.fios.forEach((f) => P.fio(mapa[f.de], mapa[f.para]));
  P.arrumarDentro(s.cap); P.abrir(s.cap, aberta);
  P.sel = s.cap; P.selFio = null;
  mudou(); A.selecionou();
}
async function treinar(s) {
  const { cap } = s, antes = S.sit[cap]?.uso;
  if (mexeu(s)) aplicar(s);
  s.fechar();
  await garantir();
  const pid = P.id, foi = await A.treinar(cap);
  if (!foi || pid !== P.id) return;
  const n = S.sit[cap]?.salva;
  if (antes && n && n !== antes) A.comparar(cap, antes, n);
}
export const podeSair = async (s) => !mexeu(s) || confirmar("Sair sem usar o rascunho?", "O desenho que você montou ainda não está no canvas e será perdido.", "Perder o rascunho", true);
export function tecla(s, e) { if (e.ctrlKey && e.key.toLowerCase() === "z") { e.preventDefault(); desfazer(s); } else if (e.key === "Delete" && fila(s) && !/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) { e.preventDefault(); tirarCamada(s); } }
