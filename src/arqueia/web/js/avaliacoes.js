/* Gostei e Não gostei nas respostas do agente, e a aba onde elas são revistas. Nada entra no treino sem a pessoa levar. */
import { $, $$, api, baixar, esc, ic, num, plural, quando, recado, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, garantir, mudou, treinando, usar } from "./estado.js";
import { ensinar } from "./nucleo.js";
import { A, C } from "./canvas.js";

const raiz = (cap) => `/projetos/${P.id}/agente/${cap}`;
const MOTIVOS = [["bloco", "Usou o bloco errado"], ["valor", "Entendeu mal um nome ou número"], ["resposta", "Respondeu mal"]];
/* O que está sendo escrito mora aqui, porque a conversa é redesenhada a cada passo do agente. */
const form = { de: null, dados: null };
const vistas = {}; /* a última lista de cada agente */
const vista = (cap) => (vistas[`${P.id}/${cap}`] ||= { v: null, chave: "", filtro: "todas", marcadas: new Set(), mostra: 100 });
const nucleoDe = (cap) => { const q = P.nucleo(cap); return !q ? null : q.tipo === "llm" ? "llm" : "slm"; };

/* ---------------------------------------------------------------- o formulário, igual na conversa e na aba */
function formulario(cap, chave, opcoes) {
  if (form.de !== chave) return "";
  const d = form.dados, n = nucleoDe(cap);
  const campo = { bloco: `<select data-av="certo_bloco" aria-label="Bloco certo"><option value="">Qual era o certo?</option>${(opcoes || []).map((o) => `<option ${o === d.certo_bloco ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>`, valor: `<input type="text" data-av="certo_valor" maxlength="500" value="${esc(d.certo_valor)}" placeholder="O que ele devia ter entendido" aria-label="Valor certo">`, resposta: `<textarea data-av="certa_resposta" rows="3" maxlength="4000" placeholder="Como ele devia ter respondido" aria-label="Resposta certa">${esc(d.certa_resposta)}</textarea>` }[d.motivo] || "";
  const ensina = { slm: { bloco: "É isto que ensina o SLM: qual bloco usar para este pedido.", valor: "Fica guardado, mas não ensina o SLM. Ele escolhe o bloco, e os nomes e números são tirados do pedido por regras.", resposta: "Fica guardado, mas não ensina o SLM. Ele escolhe o bloco, e quem escreve a resposta é o próprio bloco." }, llm: { bloco: "Um LLM aberto não é treinado aqui. Isto fica guardado para você.", valor: "Um LLM aberto não é treinado aqui. Isto fica guardado para você.", resposta: "Pode entrar como exemplo no prompt do LLM. Você liga isso na aba Avaliações." } }[n]?.[d.motivo] || (d.motivo ? "Sem núcleo, não há o que treinar. Isto fica guardado para quando houver." : "");
  return `<form class="av-form" data-av-form="${esc(chave)}"><span class="sec">O que faltou? É opcional.</span><div class="fichas grandes" role="group" aria-label="O que faltou">${MOTIVOS.map(([k, t]) => `<button type="button" data-motivo="${k}" aria-pressed="${k === d.motivo}">${t}</button>`).join("")}</div>${campo}${ensina ? `<small class="sec">${ensina}</small>` : ""}<div class="linha"><button class="botao mini-b principal">Guardar</button><button type="button" class="botao mini-b leve" data-av-sai>Fechar</button></div></form>`;
}
function abrirForm(chave, a) { form.de = chave; form.dados = { motivo: a?.motivo || "", certo_bloco: a?.certo_bloco || "", certo_valor: a?.certo_valor || "", certa_resposta: a?.certa_resposta || "" }; }
function ligarForm(onde, guarda, refaz) {
  $$("[data-av-form]", onde).forEach((f) => {
    $$("[data-motivo]", f).forEach((b) => { b.onclick = () => { const k = b.dataset.motivo; form.dados.motivo = form.dados.motivo === k ? "" : k; refaz(); $(`[data-motivo="${k}"]`, onde)?.focus({ preventScroll: true }); }; });
    $$("[data-av]", f).forEach((i) => { i.oninput = () => { form.dados[i.dataset.av] = i.value; }; });
    $("[data-av-sai]", f).onclick = () => { form.de = null; refaz(); };
    f.onsubmit = (e) => {
      e.preventDefault();
      /* Só vai o campo do motivo escolhido. Os outros saem, para não contradizer. */
      const d = form.dados, k = { bloco: "certo_bloco", valor: "certo_valor", resposta: "certa_resposta" }[d.motivo];
      tentar(async () => { await guarda({ gostou: false, motivo: d.motivo, certo_bloco: "", certo_valor: "", certa_resposta: "", ...(k ? { [k]: d[k].trim() } : {}) }); form.de = null; refaz(); });
    };
  });
}
/* Um redesenho no meio da escrita não tira o cursor do lugar. */
export function comFoco(onde, f) {
  const a = document.activeElement, k = onde.contains(a) && a.dataset?.av, sel = k && "selectionStart" in a ? [a.selectionStart, a.selectionEnd] : null;
  f();
  const novo = k && $(`[data-av="${k}"]`, onde);
  if (novo) { novo.focus({ preventScroll: true }); if (sel) novo.setSelectionRange(...sel); }
}

/* ---------------------------------------------------------------- na conversa */
const chaveDe = (cap, i) => `${P.id}/${cap}/${i.da_linha ? "passo/" : ""}${i.i}`;
/* Em uma equipe, quem aprende é o agente que respondeu. */
const donoDe = (cap, i) => (i.equipe || i.da_linha || i.quem === "guardou" ? i.agente ?? (i.quem === "guardou" ? cap : "") : cap);
export function avaliarHtml(cap, i) {
  const dono = donoDe(cap, i);
  if (!i.pedido || !dono || !P.no(dono) || (i.equipe && (i.equipe.passo ?? null) === null)) return "";
  const g = i.avaliou?.gostou, b = (sim, icone, t) => `<button class="icone mini-i" data-avalia="${i.i}" data-sim="${sim}" aria-pressed="${g === sim}" aria-label="${t}" data-dica="${g === sim ? "Desfazer" : t}">${ic(icone)}</button>`;
  const certo = i.avaliou && (i.avaliou.certo_bloco || i.avaliou.certo_valor || i.avaliou.certa_resposta), chave = chaveDe(cap, i);
  return `<div class="av-botoes">${b(true, "gostei", "Gostei")}${b(false, "naogostei", "Não gostei")}${g === undefined ? "" : `<small class="sec">${certo ? `O certo: ${esc(certo.length > 60 ? `${certo.slice(0, 59)}…` : certo)}` : "Guardado em Avaliações."}</small>`}${g === false && form.de !== chave ? `<button class="elo" data-av-abre="${i.i}">${certo || i.avaliou.motivo ? "Mudar" : "Dizer o que faltou"}</button>` : ""}</div>${formulario(dono, chave, i.opcoes || vista(dono).v?.opcoes)}`;
}
export function ligarAvaliar(onde, cap, itens, refaz) {
  const de = (n) => itens.find((q) => q.i === Number(n)), manda = async (i, x) => { const r = await api(`${raiz(cap)}/${i.da_linha ? `passo/${i.i}/avaliar` : `avaliar/${i.i}`}`, { corpo: x }); if (r.avaliou) i.avaliou = r.avaliou; else delete i.avaliou; vista(donoDe(cap, i)).chave = ""; if (i.da_linha) await A.reler(cap); };
  /* As opções vêm com a resposta do SLM. Com LLM ou regras, é preciso perguntar. */
  const abre = async (i) => { const d = donoDe(cap, i); if (!i.opcoes && !vista(d).v) { await garantir(); vista(d).v = await api(`${raiz(d)}/avaliacoes`); } abrirForm(chaveDe(cap, i), i.avaliou); };
  $$("[data-avalia]", onde).forEach((b) => { b.onclick = () => tentar(async () => {
    const i = de(b.dataset.avalia), sim = b.dataset.sim === "true", desfaz = i.avaliou?.gostou === sim;
    await garantir(); await manda(i, { gostou: desfaz ? null : sim });
    if (form.de === chaveDe(cap, i)) form.de = null;
    if (!sim && !desfaz) await abre(i);
    refaz(); $(`[data-avalia="${i.i}"][data-sim="${sim}"]`, onde)?.focus({ preventScroll: true });
    $("[data-av-form]", onde)?.scrollIntoView({ block: "nearest" });
  }); });
  $$("[data-av-abre]", onde).forEach((b) => { b.onclick = () => tentar(async () => { await abre(de(b.dataset.avAbre)); refaz(); $("[data-motivo]", onde)?.focus({ preventScroll: true }); $("[data-av-form]", onde)?.scrollIntoView({ block: "nearest" }); }); });
  ligarForm(onde, (x) => manda(de(form.de.split("/").at(-1)), x), refaz);
  $$("[data-ensina-esta]", onde).forEach((b) => { b.onclick = () => { b.disabled = true; tentar(async () => { const r = await levar(b.dataset.dono, [b.dataset.ensinaEsta]); if (r?.slm) await ensinar(r.slm); }).finally(refaz); }; });
  $$("[data-ver-avaliacoes]", onde).forEach((b) => { b.onclick = () => A.aba("avaliacoes", b.dataset.verAvaliacoes); });
}
/* O que ficou de um “Não era isso?”: guardado, e a um clique de ensinar. */
export function guardouHtml(equipe, i, itens) {
  const cap = donoDe(equipe, i);
  const a = [...itens].reverse().find((q) => q.i < i.i && q.avaliou?.certo_bloco)?.avaliou, slm = P.nucleo(cap), foi = a && levadas.has(a.id);
  return `<div class="av-guardou">${ic("certo")}<span>Guardei nas avaliações: ${esc(i.texto)}${i.reservado ? " Este ficou reservado para a prova, e ele não vai estudar." : ""}</span>${a && !i.reservado && !foi && nucleoDe(cap) === "slm" && !treinando(slm.id) ? `<button class="botao mini-b" data-ensina-esta="${a.id}" data-dono="${cap}" data-dica="Leva esta correção para os exemplos e treina de novo">${ic("tocar")}Ensinar agora</button>` : ""}<button class="elo" data-ver-avaliacoes="${cap}">Ver avaliações</button></div>`;
}

/* ---------------------------------------------------------------- levar para o treino */
const levadas = new Set();
async function levar(cap, ids) {
  await garantir();
  const pid = P.id, r = await api(`${raiz(cap)}/avaliacoes/levar`, { corpo: { ids } });
  if (pid !== P.id) return null;
  (ids || (vista(cap).v?.itens || []).map((a) => a.id)).forEach((i) => levadas.add(i));
  const n = P.no(r.mudou.no);
  if (n) { P.guardar(); n.params = { ...n.params, ...r.mudou.params }; mudou(); C.desenhar(); }
  vista(cap).chave = "";
  return r;
}

/* ---------------------------------------------------------------- a aba */
const FILTROS = { todas: ["Todas", () => true], gostei: ["Gostei", (a) => a.gostou], nao: ["Não gostei", (a) => !a.gostou], novas: ["Ainda não levadas", (a) => a.certo && !a.usado] };
const curto = (t, n = 90) => (t.length > n ? `${t.slice(0, n - 1)}…` : t);
function estadoDe(a, nucleo) {
  if (nucleo !== "slm") return nucleo === "llm" && (a.certa_resposta || (a.gostou && a.nucleo === "llm")) ? '<span class="selo">serve de exemplo</span>' : '<span class="sec">guardada</span>';
  if (!a.certo) return '<span class="sec" data-dica="Só o bloco certo ensina o SLM. Diga qual era em Editar.">não ensina</span>';
  if (a.prova) return `<span class="selo" data-dica="Um em cada cinco pedidos fica fora do estudo, para medir se ele melhorou de verdade">${a.usado ? "na prova" : "vai para a prova"}</span>`;
  return a.usado ? '<span class="selo bom">nos exemplos</span>' : '<span class="selo aviso">ainda não levada</span>';
}
function provaHtml(p) {
  if (!p) return "";
  if (p.total < p.minimo) return `<p class="sec"><b>Prova com pedidos reais:</b> ${p.total ? plural(p.total, "pedido reservado", "pedidos reservados") : "nenhum pedido reservado"}. Com menos de ${p.minimo}, ainda é cedo para dizer se ele melhorou.</p>`;
  const vs = p.versoes.sort((a, b) => a.n - b.n), uso = vs.find((v) => v.uso), antes = vs.find((v) => uso && v.n < uso.n), nova = vs.find((v) => uso && v.n > uso.n), diz = (t, v) => (v ? `<span>${t} (versão ${v.n}): <b>${num(v.certos, 0)} de ${num(p.total, 0)}</b></span>` : "");
  return `<div class="av-prova"><b>Pedidos reais que ele não estudou</b>${diz("Antes", antes)}${diz("Agora", uso)}${diz("Pronta, sem uso", nova)}</div>`;
}
/* Há uma versão mais nova sem uso: o que ela ganha e o que perde, pedido a pedido. */
function trocaHtml(k) {
  if (!k) return "";
  const lista = (t, l) => (l.length ? `<details><summary>${t}</summary><ul>${l.map(([p, u]) => `<li>${esc(curto(p))} <small class="sec">${esc(u)}</small></li>`).join("")}</ul></details>` : "");
  const diz = !k.total ? "Não há pedidos em comum entre as provas das duas versões, então não dá para dizer qual é melhor." : `Nos mesmos ${num(k.total, 0)} pedidos, que nenhuma das duas estudou, a versão ${k.de}, em uso, acerta <b>${num(k.antes, 0)}</b>, e a ${k.para} acerta <b>${num(k.depois, 0)}</b>.${k.acaso && k.antes !== k.depois ? " A diferença é pequena e pode ser acaso." : ""}`;
  return `<section class="av-troca"><b>A versão ${k.para} está pronta, mas sem uso</b><p>${diz}</p>${lista(`Passou a acertar ${num(k.melhorou.length, 0)}`, k.melhorou)}${lista(`Passou a errar ${num(k.piorou.length, 0)}`, k.piorou)}<div class="linha"><button class="botao mini-b" data-troca-usa="${k.para}">Usar a versão ${k.para}</button></div></section>`;
}
function promptHtml(cap, p) {
  const liga = !!P.no(cap).params.exemplos, custo = Math.round(p.letras / 3.5);
  return `<label class="av-prompt"><input type="checkbox" role="switch" data-exemplos-llm ${liga ? "checked" : ""}><span><b>Usar as respostas certas como exemplos no prompt</b><small class="sec">${p.exemplos ? `${plural(p.exemplos, "exemplo", "exemplos")}, cerca de ${num(custo, 0)} tokens a mais em cada pedido.` : "Ainda não há resposta aprovada nem escrita por você."} O LLM não é treinado: ele só lê os exemplos antes de responder.</small></span></label>`;
}
function linhaHtml(cap, a, v, m) {
  const chave = `aba/${a.id}`, certo = [a.certo_bloco, a.certo_valor, a.certa_resposta].filter(Boolean).join(" · ");
  return `<tr class="${a.gostou ? "" : "nao"}"><td><input type="checkbox" data-marca="${a.id}" ${m.marcadas.has(a.id) ? "checked" : ""} aria-label="Escolher: ${esc(curto(a.pedido, 40))}"></td><td><b>${esc(curto(a.pedido))}</b><br><small class="sec">${quando(a.quando)}</small></td><td>${a.decidiu ? esc(a.decidiu) : ""}<br><small class="sec">${esc(curto(a.resposta || ""))}</small></td><td><span class="av-nota" aria-label="${a.gostou ? "Gostei" : "Não gostei"}" data-dica="${a.gostou ? "Gostei" : "Não gostei"}">${ic(a.gostou ? "gostei" : "naogostei")}</span></td><td>${certo ? esc(curto(certo, 120)) : a.gostou ? '<span class="sec">o que ele fez</span>' : '<span class="sec">não dito</span>'}</td><td>${estadoDe(a, v.nucleo)}</td><td><span class="linha junta fim"><button class="icone mini-i" data-edita="${a.id}" aria-label="Editar" data-dica="Editar">${ic("pincel")}</button><button class="icone mini-i" data-exclui="${a.id}" aria-label="Excluir" data-dica="Excluir">${ic("lixo")}</button></span></td></tr>${form.de === chave ? `<tr class="av-edita"><td></td><td colspan="6"><div class="linha">${a.gostou ? "" : `<button class="botao mini-b" data-vira="${a.id}">${ic("gostei")}Mudar para Gostei</button>`}</div>${formulario(cap, chave, v.opcoes)}</td></tr>` : ""}`;
}
function pintarAba(c, cap) {
  const m = vista(cap), v = m.v, l = v.itens.filter(FILTROS[m.filtro][1]), podem = v.itens.filter((a) => a.certo && !a.usado), marcadas = podem.filter((a) => m.marcadas.has(a.id)), slm = v.nucleo === "slm" && P.nucleo(cap), falta = slm && S.sit[slm.id] && !S.sit[slm.id].salva && !S.sit[slm.id].problemas.length && !treinando(slm.id), desce = c.scrollTop;
  const ligarTroca = () => { const b = $("[data-troca-usa]", c); if (b) b.onclick = () => tentar(async () => { await usar(slm.id, Number(b.dataset.trocaUsa)); await painel(c, cap); }); };
  if (!v.itens.length) { c.innerHTML = `${trocaHtml(v.troca)}<div class="d-vazio"><p>Marque <b>Gostei</b> ou <b>Não gostei</b> nas respostas de ${esc(P.nomeDe(P.no(cap)))}, e elas aparecem aqui para você rever.</p><button class="botao principal" data-vai-conversa>${ic("fala")}Conversar</button></div>`; $("[data-vai-conversa]", c).onclick = () => A.aba("conversa", cap); ligarTroca(); return; }
  const texto = { slm: "O bloco certo de cada pedido vira exemplo para o SLM estudar. Nada vai para o treino sem você levar.", llm: "Um LLM aberto não é treinado aqui, mas pode ler as respostas certas como exemplos." }[v.nucleo] || "Sem núcleo, não há o que treinar. As avaliações ficam guardadas para quando houver.";
  c.innerHTML = `<div class="avaliacoes"><div class="linha entre"><div class="segmento" role="group" aria-label="Filtro">${Object.entries(FILTROS).filter(([k]) => k !== "novas" || slm).map(([k, [nome, f]]) => `<button data-filtro="${k}" aria-pressed="${k === m.filtro}">${nome} <small>${v.itens.filter(f).length}</small></button>`).join("")}</div><span class="linha junta">${slm ? `<button class="botao mini-b ${podem.length ? "principal" : ""}" data-leva ${podem.length ? "" : "disabled"}>${ic("subir")}${marcadas.length ? `Levar ${plural(marcadas.length, "escolhida", "escolhidas")} para o treino` : podem.length ? `Levar todas para o treino (${podem.length})` : "Todas já foram levadas"}</button>${falta ? `<button class="botao mini-b" data-treina-av>${ic("tocar")}Treinar e usar</button>` : ""}` : ""}<button class="botao mini-b" data-csv>${ic("baixar")}CSV</button>${m.marcadas.size ? `<button class="botao mini-b" data-exclui-marcadas>${ic("lixo")}Excluir ${m.marcadas.size}</button>` : ""}</span></div>
    <p class="sec">${texto}</p>${trocaHtml(v.troca)}${provaHtml(v.prova)}${v.nucleo === "llm" ? promptHtml(cap, v.prompt) : ""}
    <div class="rolavel"><table class="compacta"><thead><tr><th></th><th>Pedido</th><th>O que ele fez</th><th></th><th>O certo</th><th>${v.nucleo === "slm" ? "Treino" : "Uso"}</th><th></th></tr></thead><tbody>${l.slice(0, m.mostra).map((a) => linhaHtml(cap, a, v, m)).join("") || '<tr><td colspan="7" class="sec">Nenhuma com este filtro.</td></tr>'}</tbody></table></div>${l.length > m.mostra ? `<button class="botao mini-b" data-mais-av>Mostrar mais ${Math.min(100, l.length - m.mostra)}</button>` : ""}</div>`;
  c.scrollTop = desce;
  const refaz = () => comFoco(c, () => pintarAba(c, cap)), q = (s, f) => { const b = $(s, c); if (b) b.onclick = () => f(b); }, um = (i) => v.itens.find((a) => a.id === i), denovo = () => { m.chave = ""; return painel(c, cap); };
  $$("[data-filtro]", c).forEach((b) => { b.onclick = () => { m.filtro = b.dataset.filtro; refaz(); $(`[data-filtro="${m.filtro}"]`, c)?.focus({ preventScroll: true }); }; });
  $$("[data-marca]", c).forEach((i) => { i.onchange = () => { if (i.checked) m.marcadas.add(i.dataset.marca); else m.marcadas.delete(i.dataset.marca); refaz(); $(`[data-marca="${i.dataset.marca}"]`, c)?.focus({ preventScroll: true }); }; });
  $$("[data-edita]", c).forEach((b) => { b.onclick = () => { if (form.de === `aba/${b.dataset.edita}`) form.de = null; else abrirForm(`aba/${b.dataset.edita}`, um(b.dataset.edita)); refaz(); $("[data-motivo]", c)?.focus({ preventScroll: true }); $(".av-edita", c)?.scrollIntoView({ block: "nearest" }); }; });
  const mudar = async (i, x) => { await api(`${raiz(cap)}/avaliacoes/${i}`, { method: "PATCH", corpo: x }); form.de = null; A.reler(cap); await denovo(); };
  $$("[data-vira]", c).forEach((b) => { b.onclick = () => tentar(() => mudar(b.dataset.vira, { gostou: true })); });
  ligarForm(c, (x) => mudar(form.de.slice(4), x), refaz);
  const excluir = (ids) => tentar(async () => {
    const r = await api(`${raiz(cap)}/avaliacoes/excluir`, { corpo: { ids } }), pid = P.id;
    ids.forEach((i) => m.marcadas.delete(i)); A.reler(cap); await denovo();
    recado(`${plural(r.itens.length, "avaliação excluída", "avaliações excluídas")}.`, { nome: "Desfazer", faz: () => tentar(async () => { await api(`/projetos/${pid}/agente/${cap}/avaliacoes/devolver`, { corpo: { itens: r.itens } }); if (pid === P.id) { m.chave = ""; A.reler(cap); if (c.contains($(".avaliacoes", c)) || $(".d-vazio", c)) await painel(c, cap); } }) });
  });
  $$("[data-exclui]", c).forEach((b) => { b.onclick = () => excluir([b.dataset.exclui]); });
  q("[data-exclui-marcadas]", () => excluir([...m.marcadas]));
  q("[data-csv]", () => baixar(`${raiz(cap)}/avaliacoes/csv`));
  q("[data-mais-av]", () => { m.mostra += 100; refaz(); });
  q("[data-leva]", (b) => { b.disabled = true; tentar(async () => {
    const r = await levar(cap, marcadas.length ? marcadas.map((a) => a.id) : null); if (!r) return;
    m.marcadas.clear(); await denovo();
    recado(`${plural(r.estudo, "avaliação foi", "avaliações foram")} para os exemplos${r.prova ? `, e ${num(r.prova, 0)} para a prova` : ""}. Falta treinar.`, r.slm && r.estudo ? { nome: "Treinar e usar", faz: () => tentar(() => ensinar(r.slm)) } : undefined);
  }).finally(() => { b.disabled = false; }); });
  ligarTroca();
  q("[data-treina-av]", () => tentar(() => ensinar(slm.id)));
  const e = $("[data-exemplos-llm]", c); if (e) e.onchange = () => { P.guardar(); P.no(cap).params.exemplos = e.checked; mudou(); };
}
/* Só pergunta de novo ao motor quando algo que muda a resposta mudou. */
export async function painel(c, cap) {
  const m = vista(cap), slm = P.nucleo(cap), f = slm && slm.tipo !== "llm" && P.fonteDe(slm.id), s = slm && S.sit[slm.id], k = JSON.stringify([slm?.id, f?.params?.arquivo, s?.uso, s?.versoes, s?.salva, !!slm && treinando(slm.id)]);
  if (m.v && m.chave === k) { if (!$(".avaliacoes, .d-vazio", c)) pintarAba(c, cap); return; }
  const de = P.id;
  if (!m.v) c.innerHTML = '<div class="d-vazio"><p class="sec">Abrindo as avaliações…</p></div>';
  m.chave = k;
  const v = await tentar(async () => { await garantir(); return api(`${raiz(cap)}/avaliacoes`); });
  if (!v) { m.chave = ""; return; }
  m.v = v; m.marcadas = new Set([...m.marcadas].filter((i) => v.itens.some((a) => a.id === i)));
  if (de === P.id && c.dataset.chave === `${P.id}/${cap}/avaliacoes`) comFoco(c, () => pintarAba(c, cap));
}
/* Uma resposta nova ou avaliada pede uma lista nova. */
export const envelhecer = (cap) => { vista(cap).chave = ""; };
