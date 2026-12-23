/* Rodar aqui: a mesma pergunta em cada framework aberto, no ambiente separado dele. O canvas acende como na conversa da equipe. */
import { $, $$, api, confirmar, esc, ic, lembrar, num, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { C } from "../canvas.js";
import { garantir } from "../estado.js";
import { acompanhar, andar as andarBarras, baixaDe, barra, gb, viva } from "../abertos/baixas.js";
import { deFora } from "../equipe/vivo.js";
import { medidasHtml } from "./comparar.js";

const PAGO = "*pago";
let E = null, llms = [], pago = { url: "https://api.openai.com/v1", modelo: "", chave: "" }; /* a chave só existe aqui, até a página fechar */
let R = {}, vez = 0, andando = null, aberto = false, texto = "";
const botao = (dado, icone, t, classe = "") => `<button type="button" class="botao ${classe}" ${dado}>${ic(icone)}${t}</button>`;
const anda = (r) => r && ["abrindo", "trabalhando", "esperando"].includes(r.estado);

export function comecar(e) {
  const outro = !E || E.cap !== e.cap; E = e; aberto = lembrar("codigo-rodar") ?? true;
  if (outro) { R = {}; texto = ""; }
  pintar();
  tentar(async () => { llms = await api("/frameworks/llms"); if (E) pintar(); });
}
export function terminar() { if (andando) parar(); E = null; R = {}; deFora([]); vez++; }
/* Os blocos que trabalham agora, para as linhas deles acenderem também. */
export const agindo = () => Object.values(R).filter(anda).flatMap((r) => (r.passos || []).filter((p) => p.estado === "fazendo").map((p) => p.no)).filter(Boolean);

/* ---------------------------------------------------------------- desenhar */
function ambienteHtml(t) {
  const a = t.ambiente, b = baixaDe(`framework:${t.id}`) || a.baixa;
  if (a.tem) return `<div class="linha entre"><span class="selo bom">✓ ${esc(t.nome)} pronto neste computador</span>${botao(`data-remove="${t.id}"`, "lixo", `Remover (${gb(a.ocupa)})`, "mini-b leve")}</div>`;
  if (viva(b)) return `<b>Preparando o ${esc(t.nome)}</b>${barra(b)}${["baixando", "na fila"].includes(b.estado) ? `<div>${botao(`data-desiste="${esc(b.id)}"`, "fechar", "Cancelar", "mini-b leve")}</div>` : ""}`;
  return `${b?.estado === "falhou" ? `<div class="problema">${esc(b.motivo)}</div>` : ""}<p>Para conversar aqui, o ${esc(t.nome)} precisa de um ambiente separado. Ocupa cerca de <b>${gb(a.ocupa)}</b>, com um Python ${a.python} próprio, e vem de ${esc(a.de)}. Você pode remover depois.</p><div>${botao(`data-prepara="${t.id}"`, "baixar", "Preparar ambiente", "principal")}</div>`;
}
function passosHtml(r) {
  return `<ol class="cd-passos">${r.passos.map((p) => `<li class="${p.tipo}"><button ${p.no && P.no(p.no) ? `data-ir="${p.no}"` : "disabled"}><span class="lt-estado ${p.estado}">${ic(p.estado === "fazendo" ? "ciclo" : p.estado === "falhou" ? "aviso" : p.tipo === "fala" ? "fala" : "ferramenta")}</span><b>${esc(p.nome)}</b><span class="sec">${esc((p.chamou?.length ? `chamou ${p.chamou.join(" e ")}` : p.voltou || (p.estado === "fazendo" ? "trabalhando" : "")).replace(/\s+/g, " ").slice(0, 160))}</span><small>${p.ms === undefined ? "" : `${num(p.ms / 1000, 1)} s`}</small></button></li>`).join("")}</ol>`;
}
function respostaHtml(fw) {
  const r = R[fw], nome = E.tradutor(fw).nome;
  if (!r?.estado) return "";
  const frase = { esperando: "Esperando a vez, para os tempos serem justos…", abrindo: `Abrindo o ${esc(nome)}. A primeira vez demora mais…`, trabalhando: "Trabalhando…" }[r.estado];
  return `<div class="cd-resposta">${frase ? `<p class="sec">${frase}</p>` : ""}${r.passos?.length ? passosHtml(r) : ""}${r.estado === "pronto" ? `<div class="cd-disse">${esc(r.resposta)}</div>${medidasHtml(r)}` : r.estado === "falhou" ? `<div class="problema"><span>${esc(r.erro)}</span>${r.detalhe ? `<details><summary>Detalhe técnico</summary><pre>${esc(r.detalhe)}</pre></details>` : ""}</div>` : ""}</div>`;
}
const qual = () => { const l = lembrar("codigo-llm"); return l === PAGO || llms.some((m) => m.ref === l) ? l : llms[0]?.ref || PAGO; };
function llmHtml() {
  const e = qual(), falta = E.lados.some((fw) => E.dados[fw]?.sem_llm);
  if (!falta && e !== PAGO) return `<div class="cd-llm"><small class="sec">Quem decide é o LLM que está no desenho.</small>${botao("data-pago", "fora", "Usar um serviço pago", "mini-b leve")}</div>`;
  return `<div class="cd-llm"><label for="cd-llm">Quem decide pelos agentes</label><select id="cd-llm">${llms.map((m) => `<option value="${esc(m.ref)}" ${m.ref === e ? "selected" : ""}>${esc(m.nome)} (${esc(m.de)})</option>`).join("")}${falta ? "" : '<option value="">O LLM do desenho</option>'}<option value="${PAGO}" ${e === PAGO ? "selected" : ""}>Um serviço, com a sua chave…</option></select>${!llms.length ? `<button type="button" class="botao mini-b" data-catalogo>${ic("globo")}Baixar um LLM aberto</button>` : ""}</div>${e === PAGO ? `<div class="cd-pago"><input type="text" data-p="url" value="${esc(pago.url)}" placeholder="https://…/v1" aria-label="Endereço do serviço" spellcheck="false"><input type="text" data-p="modelo" value="${esc(pago.modelo)}" placeholder="nome do modelo" aria-label="Nome do modelo" spellcheck="false"><input type="password" data-p="chave" value="${esc(pago.chave)}" placeholder="a sua chave" aria-label="Chave" autocomplete="off"><small class="sec">Seus pedidos e dados vão para este serviço, e ele cobra de você. A chave fica só na memória, até fechar o programa. O projeto que você leva não a contém.</small></div>` : ""}`;
}
export function pintar() {
  if (!E?.el?.isConnected) return;
  const ts = E.lados.map(E.tradutor), prontos = ts.filter((t) => t.ambiente.tem), el = E.el, ativo = document.activeElement, foco = el.contains(ativo) && (ativo.id || ativo.dataset.p), marca = foco && ativo.selectionStart, rola = $$(".cd-colunas > div", el).map((d) => d.scrollTop);
  el.classList.toggle("fechado", !aberto);
  el.innerHTML = `<button class="cd-abre" data-alterna aria-expanded="${aberto}">${ic("tocar")}<b>Rodar aqui</b><span class="sec">${E.lados.length > 1 ? "A mesma pergunta nos dois, um depois do outro" : "Converse com a equipe dentro do framework"}</span>${ic(aberto ? "desce" : "abre")}</button>${aberto ? `<div class="cd-corpo">${prontos.length ? `${llmHtml()}<form class="linha junta"><input type="text" id="cd-pedido" value="${esc(texto)}" placeholder="Escreva um pedido para a equipe" aria-label="Pedido" autocomplete="off">${andando ? botao("data-para", "parar", "Parar") : `<button class="botao principal">${ic("tocar")}Perguntar</button>`}</form>` : ""}<div class="cd-colunas">${ts.map((t) => `<div>${ambienteHtml(t)}${respostaHtml(t.id)}</div>`).join("")}</div></div>` : ""}`;
  $$(".cd-colunas > div", el).forEach((d, i) => { d.scrollTop = anda(R[E.lados[i]]) ? d.scrollHeight : rola[i] || 0; });
  ligar(el);
  if (foco) { const i = $(`#${CSS.escape(foco)}, [data-p="${CSS.escape(foco)}"]`, el); i?.focus({ preventScroll: true }); if (marca !== null && i?.setSelectionRange && i.type !== "checkbox") try { i.setSelectionRange(marca, marca); } catch { /* um seletor não tem cursor */ } }
}
export function andar() { if (E?.el?.isConnected) andarBarras(E.el); }
function ligar(el) {
  const q = (s, f) => $$(s, el).forEach((b) => { b.onclick = () => f(b); });
  q("[data-alterna]", () => { aberto = !aberto; lembrar("codigo-rodar", aberto); pintar(); });
  q("[data-prepara]", (b) => tentar(async () => { b.disabled = true; await api(`/frameworks/${b.dataset.prepara}/ambiente`, { method: "POST" }); await acompanhar(); }));
  q("[data-desiste]", (b) => tentar(async () => { await api("/abertos/baixas/pausar", { corpo: { ref: b.dataset.desiste } }); await api("/abertos/baixas/esquecer", { corpo: { ref: b.dataset.desiste } }); await acompanhar(); await E.relista(); pintar(); }));
  q("[data-remove]", (b) => tentar(async () => { const t = E.tradutor(b.dataset.remove); if (!(await confirmar(`Remover o ${t.nome}?`, "O ambiente separado sai deste computador. O seu desenho e os projetos que você já levou continuam iguais.", "Remover"))) return; await api(`/frameworks/${t.id}/ambiente`, { method: "DELETE" }); await E.relista(); delete R[t.id]; pintar(); recado(`${t.nome} removido.`); }));
  q("[data-ir]", (b) => import("../canvas.js").then(({ A }) => A.ir(b.dataset.ir)));
  q("[data-catalogo]", () => import("../canvas.js").then(({ A }) => A.catalogo("modelos")));
  q("[data-pago]", () => { lembrar("codigo-llm", PAGO); pintar(); }); q("[data-para]", parar);
  const s = $("#cd-llm", el); if (s) s.onchange = () => { lembrar("codigo-llm", s.value); pintar(); };
  $$("[data-p]", el).forEach((i) => { i.oninput = () => { pago[i.dataset.p] = i.value; }; });
  const i = $("#cd-pedido", el); if (i) { i.oninput = () => { texto = i.value; }; i.form.onsubmit = (e) => { e.preventDefault(); if (!andando) tentar(perguntar); }; }
}

/* ---------------------------------------------------------------- perguntar */
async function perguntar() {
  if (!texto.trim()) { $("#cd-pedido", E.el).focus(); return; }
  const e = qual(), usar = e === PAGO ? "" : e || "", servico = e === PAGO ? { ...pago } : null, eu = ++vez, fila = E.lados.filter((fw) => E.tradutor(fw).ambiente.tem);
  await garantir();
  R = Object.fromEntries(fila.map((fw) => [fw, { estado: "esperando", passos: [] }]));
  andando = eu;
  try {
    for (const fw of fila) {
      const rota = `${E.caminho(fw)}/rodar`;
      andando = fw; R[fw] = { estado: "abrindo", passos: [] }; pintar();
      try { R[fw] = await api(rota, { corpo: { texto, usar, servico } }); } catch (x) { R[fw] = { estado: "falhou", erro: x.message, detalhe: x.detalhe, passos: [] }; }
      while (eu === vez && E && anda(R[fw])) { mostrar(fw); await new Promise((r) => setTimeout(r, 350)); if (eu === vez && E) R[fw] = await api(rota); }
      if (eu !== vez || !E) return;
      mostrar(fw);
    }
  } finally { if (eu === vez) { andando = null; deFora([]); C.desenhar(); if (E) { pintar(); E.pintarLinhas(); } } }
}
let visto = "";
function mostrar(fw) {
  const r = R[fw], agora = JSON.stringify([fw, r.estado, r.passos.map((p) => [p.i, p.estado])]);
  if (agora === visto) return;
  visto = agora; deFora(r.passos); C.desenhar(); pintar(); E.pintarLinhas();
}
function parar() {
  const fw = andando; vez++; andando = null; visto = "";
  if (fw && E) tentar(() => api(`${E.caminho(fw)}/parar`, { method: "POST" }));
  for (const k of Object.keys(R)) if (anda(R[k])) R[k] = { ...R[k], estado: "falhou", erro: "Você parou esta conversa.", passos: (R[k].passos || []).map((p) => (p.estado === "fazendo" ? { ...p, estado: "falhou" } : p)) };
  deFora([]); C.desenhar(); if (E) pintar();
}
