/* Painel de resultados: resultado do fluxo, conversa com o agente, treino ao vivo e versões. */
import { $, $$, api, baixar, confirmar, duracao, esc, ic, num, quando, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, atual, atualizar, doModelo, garantir, mudou, parar, rapido, treinando, usar } from "./estado.js";
import { curvaTreino, veredito } from "./graficos.js";
import { exemploMidia } from "./dados.js";
import { quadro } from "./resultado.js";
import { A, C } from "./canvas.js";

const ABAS = [["resultado", "Resultado"], ["conversa", "Conversa"], ["treino", "Treino"], ["versoes", "Versões"]];
const st = { aba: "resultado", cap: null, ag: null, so: null };
let el;
export const aba = () => st.aba;
const corpo = () => $(".d-corpo", el);
function capAtual(serve) { const n = P.sel && P.no(P.sel), c = n && (P.familia(n) ? n : n.pai ? P.no(n.pai) : null); if (c && serve(c)) st.cap = c.id; if (!P.no(st.cap) || !serve(P.no(st.cap))) st.cap = P.capsulas().find((q) => serve(q) && treinando(q.id))?.id || P.capsulas().find(serve)?.id || null; return st.cap && P.no(st.cap); }
const aprende = (c) => P.familia(c) !== "agente";

/* ---------------------------------------------------------------- conversa */
const cv = {};
const agente = () => { const n = P.sel && P.no(P.sel), c = n && (n.tipo === "cap_agente" ? n : n.pai && P.no(n.pai).tipo === "cap_agente" ? P.no(n.pai) : null); if (c) st.ag = c.id; if (!P.no(st.ag)) st.ag = P.capsulas().find((q) => q.tipo === "cap_agente")?.id || null; return st.ag && P.no(st.ag); };
const conversaDe = (id) => (cv[`${P.id}/${id}`] ||= { itens: [], estado: "livre", pedido: null, sugestoes: null, avisos: [], lida: false });
const doAgente = (id) => `/projetos/${P.id}/agente/${id}`;
/* Linhas com barras viram tabela. O resto é texto puro. */
function texto(t) {
  const out = []; let tab = [];
  const fecha = () => { if (tab.length > 1) out.push(`<div class="rolavel"><table class="compacta"><thead><tr>${tab[0].map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${tab.slice(1).map((l) => `<tr>${l.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`); else if (tab.length) out.push(`<p>${esc(tab[0].join(" | "))}</p>`); tab = []; };
  let solto = [];
  const solta = () => { if (solto.length) out.push(`<p>${esc(solto.join("\n"))}</p>`); solto = []; };
  for (const l of String(t).split("\n")) { const cs = l.split(" | "); if (cs.length > 1 && (!tab.length || tab[0].length === cs.length)) { solta(); tab.push(cs); } else { fecha(); solto.push(l); } }
  fecha(); solta();
  return out.join("");
}
function item(i) {
  if (i.quem === "eu") return `<div class="fala eu">${esc(i.texto)}</div>`;
  if (i.quem === "ele") return `<div class="fala ele">${texto(i.texto)}${i.fonte ? `<small>Fonte: ${esc(i.fonte)}</small>` : ""}</div>`;
  const n = i.no && P.no(i.no), det = [i.com && Object.keys(i.com).length ? `Mandou: ${esc(JSON.stringify(i.com, null, 1))}` : "", i.voltou ? `Voltou: ${esc(i.voltou)}` : ""].filter(Boolean).join("\n");
  return `<details class="passo-agente${i.erro ? " ruim" : ""}"><summary>${ic(i.negado ? "fechar" : i.erro ? "aviso" : n ? P.bloco(n).icone : "ferramenta")}<b>${esc(n ? P.nomeDe(n) : i.ferramenta || "Passo")}</b><span>${esc(i.texto || i.ferramenta || "")}</span>${i.fora ? '<em class="selo">de fora</em>' : ""}</summary>${det ? `<pre>${det}</pre>` : ""}</details>`;
}
const permissao = (p) => `<div class="permissao" role="alertdialog" aria-label="Pedido de permissão"><b>${esc(p.titulo)}</b><small>Para onde vai: <code>${esc(p.para)}</code></small>${p.dado ? `<pre>${esc(typeof p.dado === "string" ? p.dado : JSON.stringify(p.dado, null, 1))}</pre>` : ""}<div class="linha"><button class="botao principal" data-dec="uma">Permitir uma vez</button>${p.o_que === "abrir" ? '<button class="botao" data-dec="sempre">Sempre neste computador</button>' : ""}<button class="botao" data-dec="nao">Não permitir</button></div></div>`;
function pintarFalas() {
  const a = agente(), f = $("#falas", el);
  if (!a || !f) return;
  const c = conversaDe(a.id), perto = f.scrollHeight - f.scrollTop - f.clientHeight < 60, abertos = $$("details", f).map((d) => d.open);
  f.innerHTML = (c.itens.map(item).join("") || `<p class="sec">Pergunte algo a <b>${esc(P.nomeDe(a))}</b>. Ele só alcança o que está ligado a ele.</p>`) + (c.pedido ? permissao(c.pedido) : c.estado === "pensando" ? '<p class="pensando" aria-label="Pensando"><i></i><i></i><i></i></p>' : "");
  $$("details", f).forEach((d, i) => { d.open = !!abertos[i]; });
  if (perto || c.estado !== "livre") f.scrollTop = f.scrollHeight;
  $$("[data-dec]", f).forEach((b) => { b.onclick = () => tentar(() => api(`${doAgente(a.id)}/decidir`, { corpo: { pedido: c.pedido.id, sim: b.dataset.dec !== "nao", sempre: b.dataset.dec === "sempre" } })); });
  const livre = c.estado === "livre", env = $("[data-enviar]", el);
  if (env) { env.innerHTML = livre ? "Enviar" : `${ic("parar")}Parar`; env.classList.toggle("principal", livre); }
  $(".sugestoes", el).innerHTML = c.itens.length > 40 ? "" : (c.sugestoes || []).map((s) => `<button ${livre ? "" : "disabled"}>${esc(s)}</button>`).join("");
  $$(".sugestoes button", el).forEach((b) => { b.onclick = () => falar(a.id, b.textContent); });
}
async function lerConversa(id) {
  const c = conversaDe(id), pid = P.id, v = await api(`${doAgente(id)}?desde=${c.itens.at(-1)?.i ?? -1}`);
  if (pid !== P.id) return c;
  c.itens.push(...v.itens); c.estado = v.estado; c.pedido = v.pedido; c.lida = true;
  for (const i of v.itens) if (i.mudou && c.falando) { const n = P.no(i.mudou.no); if (n) { P.guardar(); n.params = { ...n.params, ...i.mudou.params }; mudou(true); C.desenhar(); if (P.sel === n.id) A.pintarDetalhes(); } }
  return c;
}
async function falar(id, texto) {
  const c = conversaDe(id), pid = P.id;
  if (c.estado !== "livre" || !texto.trim()) return;
  await tentar(async () => {
    await garantir();
    if (!c.lida) await lerConversa(id);
    await api(`${doAgente(id)}/falar`, { corpo: { texto } });
    c.falando = true; c.estado = "pensando";
    while (c.estado !== "livre" && pid === P.id) { await lerConversa(id); pintarFalas(); if (c.estado !== "livre") await new Promise((r) => setTimeout(r, 250)); }
    c.falando = false;
    if (pid === P.id) { await sugerir(id); pintarFalas(); }
  });
  c.falando = false;
}
async function sugerir(id) { const c = conversaDe(id), s = await api(`${doAgente(id)}/sugestoes`); c.sugestoes = s.sugestoes; c.avisos = s.avisos; }
function conversa(c) {
  const a = agente();
  if (!a) { c.innerHTML = `<div class="d-vazio"><p>Este projeto ainda não tem um agente. Ele usa os seus modelos e decisões para responder perguntas.</p><button class="botao principal" data-novo>${ic("agente")}Acrescentar agente</button></div>`; $("[data-novo]", c).onclick = () => A.acrescentar("cap_agente"); return; }
  const v = conversaDe(a.id), ruim = S.sit[a.id]?.problemas[0];
  if ($("#fala-form", c)?.dataset.de === a.id) { pintarFalas(); return; }
  c.innerHTML = `<div class="conversa"><div class="falas" id="falas" aria-live="polite"></div>${ruim ? `<p class="problema">${esc(ruim.texto)}</p>` : ""}<div class="sugestoes"></div><form id="fala-form" data-de="${a.id}"><input type="text" id="fala" placeholder="Escreva para ${esc(P.nomeDe(a))}" aria-label="Mensagem" maxlength="4000" autocomplete="off"><button class="botao principal" data-enviar>Enviar</button><button type="button" class="icone" data-limpar aria-label="Limpar conversa" data-dica="Limpar conversa">${ic("lixo")}</button></form></div>`;
  $("#fala-form", c).onsubmit = (e) => { e.preventDefault(); if (v.estado !== "livre") { tentar(() => api(`${doAgente(a.id)}/cancelar`, { method: "POST" })); return; } const i = $("#fala", c), t = i.value.trim(); if (t) { i.value = ""; falar(a.id, t); } };
  $("[data-limpar]", c).onclick = () => tentar(async () => { if (!v.itens.length || !await confirmar("Limpar a conversa?", "As mensagens somem. A memória do agente continua.", "Limpar")) return; await api(doAgente(a.id), { method: "DELETE" }); v.itens = []; pintarFalas(); });
  pintarFalas();
  tentar(async () => { await garantir(); if (!v.lida) await lerConversa(a.id); if (!v.sugestoes || v.velhas) { await sugerir(a.id); v.velhas = false; } pintarFalas(); });
}

/* ---------------------------------------------------------------- treino */
const cacheModelo = {};
async function modeloDe(cap, qual) { const k = `${P.id}/${cap}/${qual}/${S.sit[cap]?.assinatura}`; return (cacheModelo[k] ||= await api(`${doModelo(cap)}/ver`, { corpo: { qual, o: "ficha" } })); }
function frase(t) {
  const [, erro] = t.curva_prova.at(-1) || [], b = t.basico?.[0], melhor = Math.min(...t.curva_prova.map((p) => p[1]));
  if (!t.curva_prova.length || t.passo < t.total * 0.08) return ["", "Começando", "Ele ainda chuta. O erro costuma cair depressa no início."];
  if (b && erro > b) return ["aviso", "Ainda abaixo do básico", "Olhar só o pedaço anterior erra menos, por enquanto."];
  if (erro > melhor * 1.05) return ["aviso", "Começou a decorar", "O erro na prova parou de cair. O melhor ponto já está guardado."];
  return ["bom", "Aprendendo", "Já erra menos que o básico em trechos que nunca viu."];
}
const escritos = (l, midia) => `<ol class="escritos">${l.map(([p, s]) => `<li><small>passo ${num(p, 0)}</small>${typeof s === "string" ? `<span>${esc(s || "(nada)")}</span>` : s ? exemploMidia(s, "pequeno") : "<span>(nada)</span>"}</li>`).join("")}</ol>${midia ? "" : ""}`;
function encher(c, cap) {
  const t = S.treinos[cap], [k, titulo, texto] = frase(t), sel = $("[data-curva]", c), falta = t.passo > 20 ? (t.segundos / t.passo) * (t.total - t.passo) : null;
  sel.innerHTML = curvaTreino({ estudo: t.curva_estudo, prova: t.curva_prova, basico: t.basico?.[0], total: t.total }, Math.max(340, sel.clientWidth), 200);
  $("[data-leitura]", c).innerHTML = `<span class="selo ${k}">${titulo}</span>`; $("[data-frase]", c).textContent = texto;
  $("[data-pct]", c).textContent = `${num((100 * t.passo) / Math.max(1, t.total), 0)}%${falta && treinando(cap) ? `, faltam ${duracao(falta)}` : ""}`;
  $("[data-estado]", c).textContent = { "na fila": "Esperando a vez", preparando: "Lendo os dados", pausando: "Pausando", guardando: "Fazendo a prova final e guardando" }[t.estado] || "";
  if (t.comeco) $("[data-comeco]", c).textContent = `Continuando “${t.comeco.length > 60 ? `…${t.comeco.slice(-60)}` : t.comeco}”`;
  const n = t.escritos.length, d = $("[data-escritos]", c);
  if (d.dataset.n !== String(n)) { d.dataset.n = n; d.innerHTML = escritos(t.escritos.slice(-4).reverse()); }
  const b = $("[data-pausa]", c); b.disabled = t.estado !== "executando" && t.estado !== "na fila";
}
function treino(c) {
  const n = capAtual(aprende);
  if (!n) { c.innerHTML = `<div class="d-vazio"><p>Acrescente um modelo para acompanhar o aprendizado dele.</p></div>`; return; }
  const cap = n.id, t = S.treinos[cap], a = atual(cap), nome = esc(P.nomeDe(n));
  const topo = (titulo, extra = "") => `<div class="linha entre"><b>${titulo}</b><span class="legenda"><span><i style="background:var(--serie-1)"></i>Estudo</span><span><i style="background:var(--serie-2)"></i>Prova</span><span>erro, menor é melhor</span></span>${extra}</div>`;
  if (treinando(cap) && t) {
    if ($("[data-pausa]", c)?.dataset.pausa === cap) { encher(c, cap); return; }
    c.innerHTML = `<div class="treino"><div>${topo(nome)}<div data-curva></div></div><div class="aprendizado"><div class="linha"><span data-leitura></span><span class="sec" data-pct></span><button class="botao mini-b" data-pausa="${cap}">${ic("pausa")}Pausar</button><button class="botao mini-b leve" data-parar>Descartar</button></div><p class="sec" data-frase></p><p class="sec" data-estado></p><h3 data-comeco>O que ele cria agora</h3><div data-escritos></div></div></div>`;
    encher(c, cap);
    $("[data-pausa]", c).onclick = () => tentar(() => parar(cap, false));
    $("[data-parar]", c).onclick = () => tentar(async () => { if (await confirmar("Descartar este treino?", "O que ele aprendeu nesta rodada será perdido. As versões guardadas continuam.", "Descartar", true)) await parar(cap, true); });
    return;
  }
  if (rapido(cap)) { c.innerHTML = `<div class="d-vazio"><p><b>${nome}</b> aprende em um instante, a cada mudança que você faz. Não há treino para acompanhar.</p>${a ? `<button class="botao" data-explorar>${ic("dentro")}Explorar o que ele aprendeu</button>` : ""}</div>`; const b = $("[data-explorar]", c); if (b) b.onclick = () => A.explorar(cap); return; }
  if (!a) { c.innerHTML = `<div class="d-vazio"><p><b>${nome}</b> ainda não aprendeu nada.</p><button class="botao principal" data-treinar>${ic("tocar")}Treinar</button></div>`; $("[data-treinar]", c).onclick = () => A.treinar(cap); return; }
  c.innerHTML = '<div class="d-vazio"><p class="sec">Abrindo o treino guardado…</p></div>';
  tentar(async () => {
    const f = await modeloDe(cap, a.qual), m = f.modelo, md = f.medidas, e = m.escritos || [];
    if (st.aba !== "treino" || st.cap !== cap || treinando(cap)) return;
    c.innerHTML = `<div class="treino"><div>${topo(`${nome}, versão ${f.n}`)}<div data-curva></div></div><div class="aprendizado">${veredito(f.leitura)}<h3>Do primeiro rabisco ao resultado</h3>${escritos([...new Set([0, 1, Math.floor(e.length / 2), e.length - 1])].filter((i) => e[i]).map((i) => e[i]).reverse())}</div></div>`;
    const d = $("[data-curva]", c); d.innerHTML = curvaTreino({ estudo: m.curva_estudo, prova: m.curva_prova, basico: md.erro_basico, total: md.passos }, Math.max(340, d.clientWidth), 200);
  });
}

/* ---------------------------------------------------------------- versões */
let pedidoV = 0;
async function versoes(c) {
  const n = capAtual(aprende), meu = ++pedidoV;
  if (!n) { c.innerHTML = '<div class="d-vazio"><p>Cada modelo guarda aqui as versões dele.</p></div>'; return; }
  const cap = n.id, vs = await tentar(() => api(`${doModelo(cap)}/versoes`));
  if (!vs || meu !== pedidoV || st.aba !== "versoes" || !P.no(cap)) return;
  if (!vs.length) { c.innerHTML = `<div class="d-vazio"><p>${rapido(cap) ? "Salve uma versão quando gostar do resultado. Depois dá para comparar e voltar." : "Cada treino vira uma versão, para você comparar e voltar."}</p><button class="botao principal" data-treinar>${rapido(cap) ? "Salvar versão" : "Treinar"}</button></div>`; $("[data-treinar]", c).onclick = () => A.treinar(cap); return; }
  const ass = S.sit[cap]?.assinatura;
  c.innerHTML = `<div class="versoes"><div class="linha entre"><b>${esc(P.nomeDe(n))}</b><small class="sec">O fluxo e o agente usam só a versão que você escolher.</small></div><div class="rolavel"><table><thead><tr><th>Versão</th><th>O que mudou</th><th>Resultado</th><th>Comparada à do fluxo</th><th></th></tr></thead><tbody>${vs.map((v) => `<tr class="${v.uso ? "em-uso" : ""}"><td><b>${v.n}</b><br><small class="sec">${quando(v.criado)}</small></td><td>${esc(v.mudou)}</td><td><b>${esc(v.leitura.placar)}</b><br><small class="sec">${esc(v.leitura.titulo)}</small></td><td>${v.uso ? '<span class="selo bom">em uso no fluxo</span>' : v.contra ? `<span class="contra ${v.contra.quem}">${esc(v.contra.texto)}</span>` : ""}</td><td><span class="linha junta fim">${v.uso ? "" : `<button class="botao mini-b" data-usar="${v.n}">Usar</button>`}${v.assinatura === ass ? "" : `<button class="botao mini-b leve" data-voltar="${v.n}">Abrir desenho</button>`}<button class="icone mini-i" data-ver="${v.n}" aria-label="Explorar versão ${v.n}" data-dica="Explorar">${ic("dentro")}</button><button class="icone mini-i" data-levar="${v.n}" aria-label="Levar versão ${v.n}" data-dica="Baixar para usar fora da Arqueia, com um programa em Python">${ic("baixar")}</button><button class="icone mini-i" data-apagar="${v.n}" ${v.uso ? "disabled" : ""} aria-label="Apagar versão ${v.n}" data-dica="${v.uso ? "Em uso no fluxo" : "Apagar"}">${ic("lixo")}</button></span></td></tr>`).join("")}</tbody></table></div></div>`;
  const cada = (a, f) => $$(`[data-${a}]`, c).forEach((b) => { b.onclick = () => tentar(() => f(Number(b.dataset[a]))); });
  cada("usar", (v) => usar(cap, v)); cada("ver", (v) => A.explorar(cap, null, String(v))); cada("levar", (v) => baixar(`${doModelo(cap)}/versoes/${v}/exportar`));
  cada("voltar", async (v) => { P.voltarAoDesenho(cap, await api(`${doModelo(cap)}/versoes/${v}/desenho`)); mudou(); A.selecionou(); recado(`O canvas mostra de novo o desenho da versão ${v}. Ctrl+Z volta.`); });
  cada("apagar", async (v) => { if (!await confirmar(`Apagar a versão ${v}?`, "Ela não poderá ser recuperada.", "Apagar", true)) return; await api(`${doModelo(cap)}/versoes/${v}`, { method: "DELETE" }); await atualizar(); versoes(c); });
}

/* ---------------------------------------------------------------- juntar */
export function pintar() {
  $$("[data-aba]", el).forEach((b) => b.setAttribute("aria-selected", b.dataset.aba === st.aba));
  const c = corpo();
  if (c.dataset.aba !== st.aba) { c.innerHTML = ""; c.dataset.aba = st.aba; }
  if (st.so && !P.no(st.so)) st.so = null;
  ({ resultado: () => quadro(c, st.so), conversa: () => conversa(c), treino: () => treino(c), versoes: () => versoes(c) })[st.aba]();
}
export function mostrar(qual, so = null) { st.aba = qual; st.so = qual === "resultado" ? so : null; pintar(); if (qual === "conversa") $("#fala", el)?.focus({ preventScroll: true }); }
export function esquecer() { Object.assign(st, { cap: null, ag: null, so: null }); if (el) corpo().innerHTML = ""; }
/* Algo mudou no fluxo: as sugestões do agente podem ser outras. */
export function envelhecer() { for (const v of Object.values(cv)) v.velhas = true; }
export function montar(onde) {
  el = onde;
  $(".pn-extra", el).innerHTML = `<div class="abas" role="tablist">${ABAS.map(([i, t]) => `<button role="tab" data-aba="${i}">${t}</button>`).join("")}</div>`;
  el.insertAdjacentHTML("beforeend", '<div class="d-corpo"></div>');
  $$("[data-aba]", el).forEach((b) => { b.onclick = (e) => { e.stopPropagation(); A.aba(b.dataset.aba); }; });
  let t; new ResizeObserver(() => { clearTimeout(t); t = setTimeout(() => { if (st.aba === "treino" && corpo().clientWidth) pintar(); }, 150); }).observe(corpo());
}
