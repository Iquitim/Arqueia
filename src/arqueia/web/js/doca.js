/* Painel de resultados. Sem nada escolhido, fala do projeto inteiro. Com um bloco escolhido, só do que faz sentido para ele. */
import { $, $$, api, baixar, confirmar, duracao, esc, ic, num, quando, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, atual, atualizar, doModelo, garantir, mudou, parar, rapido, treinando, usar } from "./estado.js";
import { curvaTreino, veredito } from "./graficos.js";
import { exemploMidia } from "./dados.js";
import { dados, desempenho, escolhaDeModelo, fichaDe, gerar, ligarEscolha, vazio } from "./doca-bloco.js";
import { decisaoHtml, ensinar, escolhasHtml, reensinarHtml } from "./nucleo.js";
import { quadro } from "./resultado.js";
import { A, C } from "./canvas.js";

const NOMES = { resultado: "Resultado", conversa: "Conversa", treino: "Treino", versoes: "Versões", dados: "Dados", gerar: "Gerar", desempenho: "Desempenho" };
/* ``geral``: o bloco escolhido quando uma ação, como Executar, pediu a visão do projeto. ``lembra``: a última aba de cada tipo de bloco. */
const st = { cap: null, ag: null, geral: null, lembra: {} };
let el;
const corpo = () => $(".d-corpo", el);
const ehSlm = (c) => P.familia(c) === "texto", aprende = (c) => P.familia(c) !== "agente";

/* ---------------------------------------------------------------- de quem o painel fala */
/* Uma peça vale pelo modelo ou agente em que está. */
/* Um LLM vale pelo agente de que é o núcleo. Solto, não tem o que mostrar. */
function foco() { const n = P.sel && P.sel !== st.geral ? P.no(P.sel) : null; if (n?.tipo === "llm") return P.fios.filter((f) => f.de === n.id).map((f) => P.no(f.para)).find((q) => P.familia(q) === "agente") || null; return n?.pai ? P.no(n.pai) : n || null; }
function tipoDe(n) { if (!n) return "geral"; const f = P.familia(n); return f === "texto" ? "slm" : f === "agente" ? "agente" : f ? "modelo" : P.comSaida(n) ? "bloco" : "dados"; }
function abas(n = foco()) {
  const cs = P.capsulas();
  return { geral: () => ["resultado", cs.some((c) => !aprende(c)) && "conversa", cs.some(ehSlm) && "treino", cs.some(aprende) && "versoes"].filter(Boolean), dados: () => ["dados"], slm: () => ["gerar", "treino", "versoes"], modelo: () => ["desempenho", "versoes"], agente: () => ["conversa"], bloco: () => ["resultado"] }[tipoDe(n)]();
}
export function aba() { const n = foco(), t = tipoDe(n), l = abas(n), q = st.lembra[t]; return l.includes(q) ? q : t === "slm" && (treinando(n.id) || !atual(n.id)) ? "treino" : l[0]; }
const chave = () => `${P.id}/${foco()?.id || ""}/${aba()}`;
function capAtual(serve) {
  const n = foco(); if (n && serve(n)) return n;
  if (!P.no(st.cap) || !serve(P.no(st.cap))) st.cap = P.capsulas().find((q) => serve(q) && treinando(q.id))?.id || P.capsulas().find(serve)?.id || null;
  return st.cap && P.no(st.cap);
}
const nomeModelo = (n, serve) => escolhaDeModelo(n, foco() ? [] : P.capsulas().filter(serve)), trocaModelo = (c) => ligarEscolha(c, (id) => { st.cap = id; corpo().innerHTML = ""; pintar(); });

/* ---------------------------------------------------------------- conversa */
const cv = {};
const agente = () => { const n = foco(), c = n?.tipo === "cap_agente" ? n : null; if (c) st.ag = c.id; if (!P.no(st.ag)) st.ag = P.capsulas().find((q) => q.tipo === "cap_agente")?.id || null; return st.ag && P.no(st.ag); };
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
function item(i, livre) {
  if (i.quem === "eu") return `<div class="fala eu">${esc(i.texto)}</div>`;
  if (i.quem === "decisao") return decisaoHtml(i);
  if (i.quem === "ele") return `<div class="fala ele">${texto(i.texto)}${i.fonte ? `<small>Fonte: ${esc(i.fonte)}</small>` : ""}${escolhasHtml(i, livre)}</div>`;
  const n = i.no && P.no(i.no), det = [i.com && Object.keys(i.com).length ? `Mandou: ${esc(JSON.stringify(i.com, null, 1))}` : "", i.voltou ? `Voltou: ${esc(i.voltou)}` : ""].filter(Boolean).join("\n");
  return `<details class="passo-agente${i.erro ? " ruim" : ""}"><summary>${ic(i.negado ? "fechar" : i.erro ? "aviso" : n ? P.bloco(n).icone : "ferramenta")}<b>${esc(n ? P.nomeDe(n) : i.ferramenta || "Passo")}</b><span>${esc(i.texto || i.ferramenta || "")}</span>${i.fora ? '<em class="selo">de fora</em>' : ""}</summary>${det ? `<pre>${det}</pre>` : ""}</details>${reensinarHtml(i)}`;
}
const permissao = (p) => `<div class="permissao" role="alertdialog" aria-label="Pedido de permissão"><b>${esc(p.titulo)}</b><small>Para onde vai: <code>${esc(p.para)}</code></small>${p.dado ? `<pre>${esc(typeof p.dado === "string" ? p.dado : JSON.stringify(p.dado, null, 1))}</pre>` : ""}<div class="linha"><button class="botao principal" data-dec="uma">Permitir uma vez</button>${p.o_que === "abrir" ? '<button class="botao" data-dec="sempre">Sempre neste computador</button>' : ""}<button class="botao" data-dec="nao">Não permitir</button></div></div>`;
function pintarFalas() {
  const a = agente(), f = $("#falas", el);
  if (!a || !f) return;
  const c = conversaDe(a.id), perto = f.scrollHeight - f.scrollTop - f.clientHeight < 60, abertos = $$("details", f).map((d) => d.open), rolado = f.scrollTop;
  f.innerHTML = (c.itens.map((i) => item(i, c.estado === "livre")).join("") || `<p class="sec">Pergunte algo a <b>${esc(P.nomeDe(a))}</b>. Ele só alcança o que está ligado a ele.</p>`) + (c.pedido ? permissao(c.pedido) : c.estado === "pensando" ? '<p class="pensando" aria-label="Pensando"><i></i><i></i><i></i></p>' : "");
  $$("details", f).forEach((d, i) => { if (i in abertos) d.open = abertos[i]; });
  /* Uma resposta mais alta que o painel começa do pedido, e não do fim. */
  const eu = $$(".fala.eu", f).at(-1), topo = eu ? eu.getBoundingClientRect().top - f.getBoundingClientRect().top + f.scrollTop - 10 : 0;
  f.scrollTop = c.estado !== "livre" || (perto && !c.acabou) ? f.scrollHeight : c.acabou ? topo : rolado;
  c.acabou = false;
  $$("[data-escolhe]", f).forEach((b) => { b.onclick = () => corrigir(a.id, Number(b.dataset.escolhe), b.dataset.opcaoDe); });
  $$("[data-reensina]", f).forEach((b) => { b.onclick = () => { b.disabled = true; tentar(() => ensinar(b.dataset.reensina)).then(pintarFalas); }; });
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
const falar = (id, texto) => (texto.trim() ? pedir(id, "falar", { texto }) : null);
async function corrigir(id, i, usar) { const it = conversaDe(id).itens.find((q) => q.i === i); if (await pedir(id, "escolher", { i, usar }) && it) { it.escolhido = usar; pintarFalas(); } }
async function pedir(id, rota, corpo) {
  const c = conversaDe(id), pid = P.id;
  if (c.estado !== "livre") return false;
  let foi = false;
  await tentar(async () => {
    await garantir();
    if (!c.lida) await lerConversa(id);
    await api(`${doAgente(id)}/${rota}`, { corpo });
    foi = true; c.falando = true; c.estado = "pensando";
    while (c.estado !== "livre" && pid === P.id) { await lerConversa(id); pintarFalas(); if (c.estado !== "livre") await new Promise((r) => setTimeout(r, 250)); }
    c.falando = false;
    if (pid === P.id) { await sugerir(id); c.acabou = true; pintarFalas(); }
  });
  c.falando = false;
  return foi;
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
function frase(t) {
  const [, erro] = t.curva_prova.at(-1) || [], b = t.basico?.[0], melhor = Math.min(...t.curva_prova.map((p) => p[1]));
  if (!t.curva_prova.length || t.passo < t.total * 0.08) return ["", "Começando", "Ele ainda chuta. O erro costuma cair depressa no início."];
  if (b && erro > b) return ["aviso", "Ainda abaixo do básico", "Olhar só o token anterior erra menos, por enquanto."];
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
  if (t.comeco) $("[data-comeco]", c).textContent = `${P.decide(P.no(cap)) ? "Decidindo" : "Continuando"} “${t.comeco.length > 60 ? `…${t.comeco.slice(-60)}` : t.comeco}”`;
  const n = t.escritos.at(-1)?.[0] ?? "", d = $("[data-escritos]", c);
  if (d.dataset.n !== String(n)) { d.dataset.n = n; d.innerHTML = escritos([...t.escritos].reverse()); }
  const b = $("[data-pausa]", c); b.disabled = t.estado !== "executando" && t.estado !== "na fila";
}
function treino(c) {
  const n = capAtual(ehSlm);
  if (!n) { c.innerHTML = vazio("Acrescente um SLM para acompanhar o treino dele."); return; }
  const cap = n.id, t = S.treinos[cap], a = atual(cap), nome = nomeModelo(n, ehSlm);
  const topo = (titulo, extra = "") => `<div class="linha entre"><span class="linha junta">${titulo}</span><span class="legenda"><span><i style="background:var(--serie-1)"></i>Estudo</span><span><i style="background:var(--serie-2)"></i>Prova</span><span>erro, menor é melhor</span></span>${extra}</div>`;
  if (treinando(cap) && t) {
    if ($("[data-pausa]", c)?.dataset.pausa === cap) { encher(c, cap); return; }
    c.innerHTML = `<div class="treino"><div>${topo(nome)}<div data-curva></div></div><div class="aprendizado"><div class="linha"><span data-leitura></span><span class="sec" data-pct></span><button class="botao mini-b" data-pausa="${cap}">${ic("pausa")}Pausar</button><button class="botao mini-b leve" data-parar>Descartar</button></div><p class="sec" data-frase></p><p class="sec" data-estado></p><h3 data-comeco>${P.decide(n) ? "O que ele decide agora" : "O que ele cria agora"}</h3><div data-escritos></div></div></div>`;
    encher(c, cap); trocaModelo(c);
    $("[data-pausa]", c).onclick = () => tentar(() => parar(cap, false));
    $("[data-parar]", c).onclick = () => tentar(async () => { if (await confirmar("Descartar este treino?", "O que ele aprendeu nesta rodada será perdido. As versões guardadas continuam.", "Descartar", true)) await parar(cap, true); });
    return;
  }
  if (!a) { c.innerHTML = `<div class="d-vazio"><p>${nome} ainda não aprendeu nada.</p><button class="botao principal" data-treinar>${ic("tocar")}Treinar</button></div>`; $("[data-treinar]", c).onclick = () => A.treinar(cap); trocaModelo(c); return; }
  const k = chave();
  c.innerHTML = '<div class="d-vazio"><p class="sec">Abrindo o treino guardado…</p></div>';
  tentar(async () => {
    const f = await fichaDe(cap, a.qual), m = f.modelo, md = f.medidas, e = m.escritos || [];
    if (chave() !== k || capAtual(ehSlm)?.id !== cap || treinando(cap)) return;
    c.innerHTML = `<div class="treino"><div>${topo(`${nome} <span class="sec">versão ${f.n}</span>`)}<div data-curva></div></div><div class="aprendizado">${veredito(f.leitura)}<h3>${f.modelo.decisoes ? "Do primeiro chute à decisão" : "Do primeiro rabisco ao resultado"}</h3>${escritos([...new Set([0, 1, Math.floor(e.length / 2), e.length - 1])].filter((i) => e[i]).map((i) => e[i]).reverse())}</div></div>`;
    const d = $("[data-curva]", c); trocaModelo(c); d.innerHTML = curvaTreino({ estudo: m.curva_estudo, prova: m.curva_prova, basico: md.erro_basico, total: md.passos }, Math.max(340, d.clientWidth), 200);
  });
}

/* ---------------------------------------------------------------- versões */
let pedidoV = 0;
async function versoes(c) {
  const n = capAtual(aprende), meu = ++pedidoV, k = chave();
  if (!n) { c.innerHTML = '<div class="d-vazio"><p>Cada modelo guarda aqui as versões dele.</p></div>'; return; }
  const cap = n.id, vs = await tentar(() => api(`${doModelo(cap)}/versoes`));
  if (!vs || meu !== pedidoV || chave() !== k || !P.no(cap)) return;
  if (!vs.length) { c.innerHTML = `<div class="d-vazio">${nomeModelo(n, aprende)}<p>${rapido(cap) ? "Salve uma versão quando gostar do resultado. Depois dá para comparar e voltar." : "Cada treino vira uma versão, para você comparar e voltar."}</p><button class="botao principal" data-treinar>${rapido(cap) ? "Salvar versão" : "Treinar"}</button></div>`; $("[data-treinar]", c).onclick = () => A.treinar(cap); trocaModelo(c); return; }
  const ass = S.sit[cap]?.assinatura;
  c.innerHTML = `<div class="versoes"><div class="linha entre">${nomeModelo(n, aprende)}<small class="sec">O fluxo e o agente usam só a versão que você escolher.</small></div><div class="rolavel"><table><thead><tr><th>Versão</th><th>O que mudou</th><th>Resultado</th><th>Comparada à do fluxo</th><th></th></tr></thead><tbody>${vs.map((v) => `<tr class="${v.uso ? "em-uso" : ""}"><td><b>${v.n}</b><br><small class="sec">${quando(v.criado)}</small></td><td>${esc(v.mudou)}</td><td><b>${esc(v.leitura.placar)}</b><br><small class="sec">${esc(v.leitura.titulo)}</small></td><td>${v.uso ? '<span class="selo bom">em uso no fluxo</span>' : v.contra ? `<span class="contra ${v.contra.quem}">${esc(v.contra.texto)}</span>` : ""}</td><td><span class="linha junta fim">${v.uso ? "" : `<button class="botao mini-b" data-usar="${v.n}">Usar</button>`}${v.assinatura === ass ? "" : `<button class="botao mini-b leve" data-voltar="${v.n}">Abrir desenho</button>`}<button class="icone mini-i" data-ver="${v.n}" aria-label="Explorar versão ${v.n}" data-dica="Explorar">${ic("dentro")}</button><button class="icone mini-i" data-levar="${v.n}" aria-label="Levar versão ${v.n}" data-dica="Baixar para usar fora da Arqueia, com um programa em Python">${ic("baixar")}</button><button class="icone mini-i" data-apagar="${v.n}" ${v.uso ? "disabled" : ""} aria-label="Apagar versão ${v.n}" data-dica="${v.uso ? "Em uso no fluxo" : "Apagar"}">${ic("lixo")}</button></span></td></tr>`).join("")}</tbody></table></div></div>`;
  trocaModelo(c);
  const cada = (a, f) => $$(`[data-${a}]`, c).forEach((b) => { b.onclick = () => tentar(() => f(Number(b.dataset[a]))); });
  cada("usar", (v) => usar(cap, v)); cada("ver", (v) => A.explorar(cap, null, String(v))); cada("levar", (v) => baixar(`${doModelo(cap)}/versoes/${v}/exportar`));
  cada("voltar", async (v) => { P.voltarAoDesenho(cap, await api(`${doModelo(cap)}/versoes/${v}/desenho`)); mudou(); A.selecionou(); recado(`O canvas mostra de novo o desenho da versão ${v}. Ctrl+Z volta.`); });
  cada("apagar", async (v) => { if (!await confirmar(`Apagar a versão ${v}?`, "Ela não poderá ser recuperada.", "Apagar", true)) return; await api(`${doModelo(cap)}/versoes/${v}`, { method: "DELETE" }); await atualizar(); versoes(c); });
}

/* ---------------------------------------------------------------- juntar */
/* O nome do bloco escolhido, com a saída para o projeto inteiro, e as abas que servem a ele. */
function cabeca() {
  const n = foco(), tirado = !n && st.geral ? P.no(st.geral) : null, dono = tirado?.pai ? P.no(tirado.pai) : tirado, x = $(".pn-extra", el), a = aba();
  const html = `${n ? `<span class="doca-foco"><span class="chapa" style="--cor:var(--cat-${P.bloco(n).cat})">${ic(P.bloco(n).icone)}</span><b data-dica="${esc(P.nomeDe(n))}">${esc(P.nomeDe(n))}</b><button class="icone mini-i" data-geral aria-label="Ver o projeto inteiro" data-dica="Ver o projeto inteiro">${ic("fechar")}</button></span>` : `<span class="doca-foco"><b>Projeto inteiro</b>${dono ? `<button class="botao mini-b leve" data-voltar-foco>Só ${esc(P.nomeDe(dono))}</button>` : ""}</span>`}<div class="abas" role="tablist">${abas(n).map((i) => `<button role="tab" data-aba="${i}" aria-selected="${i === a}">${i !== "gerar" ? NOMES[i] : { midia: "Criar", decisoes: "Decidir" }[P.fonteDe(n.id)?.tipo] || NOMES[i]}</button>`).join("")}</div>`;
  if (x.dataset.html === html) return;
  const f = x.contains(document.activeElement) && document.activeElement.dataset.aba;
  x.dataset.html = html; x.innerHTML = html;
  $$("[data-aba]", x).forEach((b) => { b.onclick = (e) => { e.stopPropagation(); A.aba(b.dataset.aba); }; });
  const g = $("[data-geral]", x), v = $("[data-voltar-foco]", x);
  if (g) g.onclick = (e) => { e.stopPropagation(); P.sel = null; P.selFio = null; A.selecionou(); };
  if (v) v.onclick = (e) => { e.stopPropagation(); st.geral = null; pintar(); };
  if (f) $(`[data-aba="${f}"]`, x)?.focus({ preventScroll: true });
}
export function pintar() {
  if (st.geral && st.geral !== P.sel) st.geral = null;
  cabeca();
  const c = corpo(), n = foco(), a = aba(), k = chave(), vale = () => chave() === k;
  if (c.dataset.chave !== k) { c.innerHTML = ""; c.scrollTop = 0; c.dataset.chave = k; delete c.dataset.modelo; }
  ({ resultado: () => quadro(c, n?.id), conversa: () => conversa(c), treino: () => treino(c), versoes: () => versoes(c), dados: () => dados(c, n), gerar: () => gerar(c, n, vale), desempenho: () => desempenho(c, n, vale) })[a]();
}
/* A escolha mudou. O resultado geral não é refeito à toa. ``clique``: a pessoa clicou no bloco, e quer ver o que é dele. */
export function focar(clique = false) { if (clique) st.geral = null; if (st.geral && st.geral !== P.sel) st.geral = null; if (corpo().dataset.chave !== chave() || aba() !== "resultado") pintar(); else cabeca(); }
/* Uma ação pediu esta aba. Se ela não serve ao bloco escolhido, o painel passa a falar do projeto. ``id``: de quem é. */
export function mostrar(qual, id = null) {
  if (id && qual === "resultado" && P.sel !== id) { P.sel = id; P.selFio = null; A.selecionou(); }
  if (id && qual === "treino") st.cap = id;
  if (!abas().includes(qual) || (id && qual === "treino" && foco() && foco().id !== id)) st.geral = P.sel;
  st.lembra[tipoDe(foco())] = qual; pintar();
  if (qual === "conversa") $("#fala", el)?.focus({ preventScroll: true });
}
export function esquecer() { Object.assign(st, { cap: null, ag: null, geral: null, lembra: {} }); if (el) { corpo().innerHTML = ""; delete corpo().dataset.chave; } }
/* Algo mudou no fluxo: as sugestões do agente podem ser outras. */
export function envelhecer() { for (const v of Object.values(cv)) v.velhas = true; }
export function montar(onde) {
  el = onde;
  el.insertAdjacentHTML("beforeend", '<div class="d-corpo"></div>');
  let t; new ResizeObserver(() => { clearTimeout(t); t = setTimeout(() => { if (P.id && aba() === "treino" && corpo().clientWidth) pintar(); }, 150); }).observe(corpo());
}
