/* A equipe em Detalhes: a forma, quem faz parte, o que está errado e o conserto de cada coisa, e quanto um pedido pode custar. */
import { $, $$, avisar, esc, ic, plural } from "../base.js";
import { P } from "../projeto.js";
import { S, mudou } from "../estado.js";
import { camposHtml } from "../campos.js";
import { CONDICOES, RELACOES, VOLTAS, ordem, relacao } from "./forma.js";
import { passou } from "./vivo.js";

const botao = (dado, icone, texto, classe = "") => `<button class="botao ${classe}" ${dado}>${ic(icone)}${texto}</button>`;
const NUCLEO = { llm: "LLM", slm: "SLM", regras: "só regras", fora: "de fora" };
const feito = () => { mudou(); avisar("selecao"); };

/* ---------------------------------------------------------------- avisos */
const CONSERTO = { params: (c) => (c.params.funcao ? `Usar “${c.params.funcao}”` : "Acertar a ficha"), fio: (c) => `Limitar a ${c.fio.voltas} voltas`, arrumar: () => "Refazer as ligações" };
export function avisosHtml(n) {
  const l = S.sit[n.id]?.equipe?.avisos || [];
  return l.map((a, i) => { const k = a.conserto && Object.keys(CONSERTO).find((q) => q in a.conserto); return `<div class="${a.grave ? "problema" : "nota-aviso eq-aviso"}"><span>${esc(a.texto)}</span><div class="linha">${k ? `<button class="botao mini-b" data-conserta="${i}">${ic("certo")}${esc(CONSERTO[k](a.conserto))}</button>` : ""}${a.no !== n.id && P.no(a.no) ? `<button class="botao mini-b leve" data-ir="${a.no}">Mostrar</button>` : ""}</div></div>`; }).join("");
}
function consertar(n, a) {
  const c = a.conserto, id = (x) => (x === "inicio" ? P.filhos(n.id).find((q) => q.tipo === "chegada")?.id : x === "fim" ? P.filhos(n.id).find((q) => q.tipo === "entrega")?.id : x);
  if (c.arrumar && n.tipo !== "cap_equipe") return;
  P.guardar();
  if (c.params) { const q = P.no(a.no); q.params = { ...q.params, ...c.params }; } else if (c.fio) { const f = P.fios.find((q) => q.de === id(c.fio.de) && q.para === id(c.fio.para)); if (f) f.voltas = c.fio.voltas; } else P.religar(n.id);
  feito();
}

/* ---------------------------------------------------------------- a equipe */
function custoHtml(n) {
  const k = S.sit[n.id]?.equipe?.custo;
  if (!k || !k.agentes) return "";
  return `<p class="sec eq-custo">${ic("conta")}<span>${k.maximo ? `Um pedido costuma custar ${plural(k.comum, "chamada", "chamadas")} ao LLM. Com os limites atuais, no máximo ${k.maximo}.` : "Nenhuma chamada a um LLM: os núcleos são SLMs ou regras, e cada passo leva milésimos de segundo."}</span></p>`;
}
const PRIMEIRO = { supervisor: ["Quem é o chefe", "Ele recebe o pedido, chama os outros e responde por todos."], passagem: ["Quem atende primeiro", "Ele pode entregar a conversa a um colega."] };
export function equipeHtml(n, extras) {
  const f = n.params.forma, ms = ordem(n.id), sit = Object.fromEntries((S.sit[n.id]?.equipe?.membros || []).map((m) => [m.id, m])), [rot, ajuda] = PRIMEIRO[f] || [];
  const um = (m, i) => { const a = P.agenteDe(m), q = sit[m.id]; return `<li><span class="chapa" style="--cor:var(--cat-${P.bloco(a || m).cat})">${ic(P.bloco(m).icone)}</span><button class="botao leve" data-ir="${a ? a.id : m.id}"><b>${esc(P.nomeDe(m))}</b><small>${esc((a || m).params.funcao || "sem função escrita")}</small></button>${q ? `<span class="selo">${NUCLEO[q.nucleo]}</span>` : ""}${f === "sequencia" ? `<button class="icone mini-i" data-sobe="${m.id}" ${i ? "" : "disabled"} aria-label="${esc(P.nomeDe(m))} antes">${ic("abre")}</button><button class="icone mini-i" data-desce="${m.id}" ${i < ms.length - 1 ? "" : "disabled"} aria-label="${esc(P.nomeDe(m))} depois">${ic("desce")}</button>` : ""}<button class="icone mini-i" data-sai-equipe="${m.id}" aria-label="Tirar ${esc(P.nomeDe(m))} da equipe" data-dica="Tirar da equipe. O agente continua no canvas.">${ic("fechar")}</button></li>`; };
  const fora = P.capsulas().filter((c) => c.tipo === "cap_agente" && !P.fios.some((q) => q.de === c.id && q.para === n.id));
  return `<div class="linha">${botao("data-aba=conversa", "fala", "Conversar", "principal")}${botao("data-abrir", "ajustar", n.aberta ? "Recolher" : "Abrir")}${botao("data-codigo", "codigo", "Código")}</div>${avisosHtml(n)}${camposHtml(n, extras)}
    <section class="p-secao"><h3>Agentes</h3>${ms.length ? `<ol class="eq-lista">${ms.map(um).join("")}</ol>` : '<p class="sec">Ligue agentes a este bloco, arrastando da saída de cada um até aqui.</p>'}${fora.length || !ms.length ? `<div class="linha">${fora.map((c) => botao(`data-entra-equipe="${c.id}"`, "mais", esc(P.nomeDe(c)), "mini-b")).join("")}${botao("data-novo-agente", "agente", "Agente novo", "mini-b leve")}</div>` : `<div class="linha">${botao("data-novo-agente", "agente", "Agente novo", "mini-b leve")}</div>`}
    ${rot && ms.length > 1 ? `<div class="campo"><label for="eq-primeiro">${rot}</label><select id="eq-primeiro">${ms.map((m, i) => `<option value="${m.id}" ${i ? "" : "selected"}>${esc(P.nomeDe(m))}</option>`).join("")}</select><small>${ajuda}</small></div>` : ""}${custoHtml(n)}</section>`;
}
export function ligarEquipe(c, n, A) {
  $$("[data-conserta]", c).forEach((b) => { b.onclick = () => consertar(n, S.sit[n.id].equipe.avisos[b.dataset.conserta]); });
  if (n.tipo !== "cap_equipe") return;
  const cada = (dado, f) => $$(`[data-${dado}]`, c).forEach((b) => { b.onclick = () => f(b.getAttribute(`data-${dado}`)); });
  cada("sobe", (id) => { P.moverNaFila(n.id, id, -1); feito(); }); cada("desce", (id) => { P.moverNaFila(n.id, id, 1); feito(); });
  cada("sai-equipe", (id) => { P.remover(id); feito(); }); cada("entra-equipe", (id) => A.ligar(id, n.id));
  const s = $("#eq-primeiro", c); if (s) s.onchange = () => { P.porNaFrente(n.id, s.value); feito(); };
  $("[data-novo-agente]", c).onclick = () => { const ys = P.capsulas().filter((q) => q.tipo === "cap_agente").map((q) => q.y + P.tamanho(q).a), a = A.acrescentar("cap_agente", { x: n.x - 320, y: Math.max(n.y - 40, ...ys.map((y) => y + 30)) }); P.ligar(a.id, n.id); mudou(); P.sel = n.id; avisar("selecao"); };
}

/* ---------------------------------------------------------------- a ficha de um agente */
export function fichaHtml(n) {
  const usa = P.fios.some((f) => (f.de === n.id && P.conversa(P.no(f.para))) || (f.para === n.id && P.no(f.de).tipo === "cap_agente"));
  return `<details class="p-secao mais" ${usa ? "open" : ""} data-ficha><summary>Ficha para os colegas</summary><div class="pilha"><p class="sec">Em uma equipe, é por ela que os outros agentes sabem quando chamá-lo.</p>${camposHtml(n, false, "ficha")}</div></details>`;
}
export function lugarHtml(n) { const a = P.agenteDe(n); return a ? `<div class="linha">${botao(`data-ir="${a.id}"`, "agente", `Ver ${esc(P.nomeDe(a))}`)}</div>` : ""; }

/* ---------------------------------------------------------------- um fio entre agentes */
export function fioHtml(f) {
  const r = relacao(f), a = P.no(f.de), b = P.no(f.para), A1 = esc(P.nomeDe(a)), B1 = esc(P.nomeDe(b)), dentro = !!a.pai, grafo = dentro && P.no(a.pai).params.forma === "grafo";
  if (!r) return "";
  const pontas = a.tipo === "chegada" || b.tipo === "entrega", muda = !pontas && (!dentro || grafo), diz = { consulta: `${B1} pode chamar ${A1}, como quem usa uma ferramenta, e responde por ele.`, passa: `${A1} pode entregar a conversa a ${B1}, que passa a falar com você.`, depois: a.tipo === "chegada" ? `${B1} recebe o seu pedido.` : b.tipo === "entrega" ? `O que ${A1} disser volta para você.` : `${B1} trabalha depois de ${A1} e recebe o que ele devolveu.` }[r], v = passou(f);
  const cond = grafo && r === "depois" && a.tipo !== "chegada";
  return `<p>${diz}</p>${muda ? `<div class="campo"><span class="rotulo">Relação</span><div class="segmento">${Object.entries(RELACOES).map(([k, t]) => `<button data-rel="${k}" aria-pressed="${k === r}">${t}</button>`).join("")}</div></div>` : dentro && !grafo ? '<p class="sec">Quem diz a relação é a forma da equipe. Na forma Grafo, cada fio pode ter a sua, com condição e volta.</p>' : ""}
    ${cond ? `<div class="campo"><label for="fio-op">Seguir por aqui</label><select id="fio-op">${CONDICOES.map(([k, t]) => `<option value="${k}" ${k === (f.se?.op || "") ? "selected" : ""}>${t}</option>`).join("")}</select>${f.se && f.se.op !== "senao" ? `<input type="text" id="fio-valor" value="${esc(f.se.valor)}" maxlength="200" placeholder="${["maior", "menor"].includes(f.se.op) ? "50" : "atrasado"}" aria-label="Valor da condição">` : ""}${["maior", "menor"].includes(f.se?.op) ? "<small>Vale o primeiro número da resposta.</small>" : f.se?.op === "senao" ? "<small>Só quando nenhuma outra condição que sai deste agente valer.</small>" : ""}</div>` : ""}
    ${cond ? `<div class="campo"><label for="fio-voltas">Máximo de voltas</label><input type="text" inputmode="numeric" id="fio-voltas" value="${f.voltas || ""}" placeholder="não volta"><small>Só para um fio que volta a um agente que já trabalhou. Ao chegar ao limite, a equipe segue por outro caminho ou para.</small></div>` : ""}
    ${v ? `<section class="p-secao"><h3>O último que passou aqui</h3><small class="sec">${esc(v.pedido)}</small><pre>${esc(v.texto || "Ainda trabalhando…")}</pre></section>` : ""}`;
}
export function ligarFio(c, f) {
  const muda = (x) => { P.guardar(); Object.assign(f, x); for (const k of ["rel", "se", "voltas"]) if (!f[k]) delete f[k]; feito(); };
  $$("[data-rel]", c).forEach((b) => { b.onclick = () => muda({ rel: b.dataset.rel, ...(b.dataset.rel === "depois" ? {} : { se: null, voltas: null }) }); });
  const op = $("#fio-op", c), v = $("#fio-valor", c), n = $("#fio-voltas", c);
  if (op) op.onchange = () => muda({ se: op.value ? { op: op.value, valor: op.value === "senao" ? "" : f.se?.valor || "" } : null });
  if (v) v.onchange = () => muda({ se: { ...f.se, valor: v.value.trim() } });
  if (n) n.onchange = () => muda({ voltas: n.value.trim() ? Math.max(1, Math.min(50, Math.round(Number(n.value)) || VOLTAS)) : null });
}
