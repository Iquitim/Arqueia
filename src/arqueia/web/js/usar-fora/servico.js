/* Serviço local: liga e desliga, o que oferece, a chave, quem chamou e as permissões pedidas por quem está de fora. */
import { $, $$, api, avisar, confirmar, dialogo, esc, ic, num, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { garantir } from "../estado.js";
import { copiar } from "./trechos.js";

export const V = { ver: null };
let relogio, visto = 0;
const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const eu = (a) => (b) => a.pid === b.pid && a.no === b.no;

/* ---------------------------------------------------------------- estado */
function guardar(v) { V.ver = v; topo(v.ligado, v.pausado); acompanhar(); return v; }
export const ler = async () => guardar(await api("/servico"));
export async function ligarCom(pid, no) {
  await garantir();
  const v = V.ver || await ler();
  if (!v.escolhas.some(eu({ pid, no }))) await api("/servico/escolhas", { method: "PUT", corpo: { escolhas: [...v.escolhas, { pid, no }] } });
  return guardar(await api("/servico/ligar", { method: "POST" }));
}
function topo(ligado, pausado) {
  const b = $("#servico-topo");
  b.classList.toggle("oculto", !ligado); b.classList.toggle("pausado", !!pausado);
  b.innerHTML = `<i class="uf-luz"></i><span>${pausado ? "Serviço pausado" : "Serviço ligado"}</span>`;
  b.setAttribute("aria-label", pausado ? "Serviço local pausado" : "Serviço local ligado");
}
/* Só pergunta ao motor enquanto o serviço está ligado. */
function acompanhar() {
  clearTimeout(relogio);
  if (!V.ver?.ligado) return;
  relogio = setTimeout(async () => {
    try {
      const r = await api("/servico/pedidos");
      topo(r.ligado, r.pausado); V.ver.ligado = r.ligado; V.ver.pausado = r.pausado;
      permitir(r.pedidos);
      if (r.chamadas !== visto) { visto = r.chamadas; if ($("#dialogo[open] [data-registro]")) { guardar(await api("/servico")); registro(); } }
    } catch { /* o motor pode estar fechando: a próxima ação da pessoa mostra o erro */ }
    acompanhar();
  }, 1200);
}
/* Se a página for recarregada com o serviço ligado, a tela volta a saber. */
export function comecar() { api("/servico/pedidos").then((r) => { if (r.ligado) ler(); }).catch(() => {}); }

/* ---------------------------------------------------------------- permissões */
let atual = null;
function permitir(l) {
  const d = $("#permissao");
  if (atual && !l.some((p) => p.id === atual.id)) { atual = null; if (d.open) d.close(); recado("O pedido de permissão venceu ou foi cancelado."); }
  if (atual || !l.length) return;
  const p = atual = l[0], dado = p.dado && (typeof p.dado === "string" ? p.dado : JSON.stringify(p.dado, null, 1));
  d.innerHTML = `<div class="d-cabeca"><h2 id="permissao-titulo">${esc(p.titulo)}</h2></div><div class="d-miolo"><p><b>${esc(p.quem || "Um programa")}</b> chamou ${p.agente ? `<b>${esc(p.agente)}</b>` : "um agente seu"} pelo serviço local, e ele precisa da sua permissão para continuar.</p><p class="sec">Para onde vai: <code>${esc(p.para)}</code></p>${dado ? `<pre class="uf-dado">${esc(dado)}</pre>` : ""}<small class="sec">Sem resposta em dois minutos, vale não. A permissão é só para este pedido.</small><div class="linha fim"><button class="botao" data-nao>Não permitir</button><button class="botao principal" data-sim>Permitir uma vez</button></div></div>`;
  const diz = (sim) => tentar(async () => { atual = null; if (d.open) d.close(); await api("/servico/decidir", { corpo: { conversa: p.conversa, pedido: p.id, sim } }); });
  $("[data-nao]", d).onclick = () => diz(false); $("[data-sim]", d).onclick = () => diz(true); d.oncancel = () => diz(false);
  d.showModal(); $("[data-nao]", d).focus();
}

/* ---------------------------------------------------------------- a caixa do serviço */
const hora = (iso) => new Date(iso).toLocaleTimeString("pt-BR");
function registro() {
  const el = $("#dialogo [data-registro]"), l = V.ver.registro;
  if (!el) return;
  el.innerHTML = l.length ? `<div class="rolavel"><table><thead><tr><th>Quando</th><th>Quem</th><th>Por</th><th>O quê</th><th></th></tr></thead><tbody>${l.map((i) => `<tr><td>${hora(i.quando)}</td><td>${esc(i.quem)}</td><td>${esc(i.por)}</td><td>${esc(i.o_que)}</td><td>${i.certo ? `<small class="sec">${num(i.ms, 0)} ms</small>` : `<span class="selo aviso" data-dica="${esc(i.porque)}">recusado</span> <small class="sec">${esc(i.porque)}</small>`}</td></tr>`).join("")}</tbody></table></div>` : '<p class="sec">Ninguém chamou ainda.</p>';
}
export async function abrir() {
  if (P.id) await garantir();
  await ler();
  const meus = P.id ? await api(`/servico/projeto/${P.id}`) : [];
  pintar(meus);
}
function pintar(meus) {
  const v = V.ver, outros = v.oferece.filter((o) => o.pid !== P.id), linha = (o) => `<label class="uf-item${o.impede ? " nao" : ""}"><input type="checkbox" data-oferece data-pid="${esc(o.pid)}" data-no="${esc(o.no)}" ${v.escolhas.some(eu(o)) ? "checked" : ""} ${o.impede && !v.escolhas.some(eu(o)) ? "disabled" : ""}><span><b>${esc(o.titulo)}</b> <small class="sec">${esc(o.tipo_nome)}</small><small>${esc(o.impede || o.como)}</small></span></label>`;
  const estado = v.ligado ? `<div class="uf-estado ligado${v.pausado ? " pausado" : ""}"><i class="uf-luz"></i><div><b>${v.pausado ? "Pausado" : "Ligado"}</b><small>${v.pausado ? "Todo pedido é recusado até você retomar." : `Atende em ${esc(v.base)}, só neste computador.`}</small></div><span class="linha junta">${botao("data-pausa", v.pausado ? "tocar" : "pausa", v.pausado ? "Retomar" : "Pausar")}${botao("data-desliga", "fechar", "Desligar")}</span></div>` : `<div class="uf-estado"><i class="uf-luz"></i><div><b>Desligado</b><small>Nenhuma porta está aberta. Ele também desliga ao fechar a Arqueia.</small></div>${botao(`data-liga ${v.oferece.length ? "" : "disabled"}`, "tocar", "Ligar serviço", "principal")}</div>`;
  dialogo("Serviço local", `<p class="sec">Outros programas deste computador usam os seus modelos e agentes enquanto a Arqueia está aberta. Nada fica acessível pela rede ou pela internet.</p>${estado}
    <section class="uf-parte"><h3>O que ele oferece</h3>${meus.length ? `<div class="uf-lista">${meus.map(linha).join("")}</div>` : '<p class="sec">Este projeto ainda não tem modelo nem agente.</p>'}${outros.length ? `<h4>De outros projetos</h4><div class="uf-lista">${outros.map(linha).join("")}</div>` : ""}<small class="sec">Um modelo atende com a versão em uso no fluxo.</small></section>
    <section class="uf-parte"><h3>Chave</h3><p class="sec">Quem tem a chave pode usar o que está marcado acima. Ela não abre os seus projetos.</p><div class="linha"><code class="uf-chave">${"•".repeat(12)}${esc(v.chave.slice(-4))}</code>${botao("data-copia-chave", "copiar", "Copiar chave", "mini-b")}${botao("data-troca-chave", "refazer", "Trocar", "mini-b")}</div></section>
    <section class="uf-parte"><div class="linha entre"><h3>Quem chamou</h3><small class="sec">Até ${num(v.por_minuto, 0)} pedidos por minuto. O conteúdo dos pedidos não é guardado.</small></div><div data-registro></div></section>`, (d) => {
    registro();
    const q = (s, f) => { const b = $(s, d); if (b) b.onclick = () => tentar(f); }, refaz = async (r) => { guardar(await r); pintar(meus); avisar("servico"); };
    q("[data-liga]", () => refaz(api("/servico/ligar", { method: "POST" }))); q("[data-desliga]", () => refaz(api("/servico/desligar", { method: "POST" })));
    q("[data-pausa]", () => refaz(api("/servico/pausa", { corpo: { pausado: !v.pausado } })));
    q("[data-copia-chave]", () => copiar(v.chave, "Chave copiada. Ela dá acesso aos seus modelos neste computador."));
    q("[data-troca-chave]", async () => { if (await confirmar("Trocar a chave?", "Os programas que usam a chave atual param de funcionar até receberem a nova.", "Trocar")) { guardar(await api("/servico/chave", { method: "POST" })); recado("Chave trocada."); } pintar(meus); });
    $$("[data-oferece]", d).forEach((c) => { c.onchange = () => tentar(async () => {
      const este = { pid: c.dataset.pid, no: c.dataset.no }, l = v.escolhas.filter((x) => !eu(este)(x));
      await refaz(api("/servico/escolhas", { method: "PUT", corpo: { escolhas: c.checked ? [...l, este] : l } }));
      $(`[data-oferece][data-no="${CSS.escape(este.no)}"]`)?.focus();
    }); });
  }, "largo");
}
