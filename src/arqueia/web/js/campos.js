/* Os ajustes de um bloco, desenhados a partir do catálogo. */
import { $, $$, api, clone, esc, ic, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S } from "./estado.js";
import { colunasPara } from "./dados.js";

/* De onde um fine-tuning pode continuar: a versão em uso de cada SLM que aprendeu com o mesmo tipo de dado. */
export const modelosDeBase = (n) => { const t = P.fonteDe(n.id)?.tipo; return P.capsulas().filter((c) => c.tipo === "cap_texto" && P.fonteDe(c.id)?.tipo === t && S.sit[c.id]?.uso).map((c) => [`${c.id}/${S.sit[c.id].uso}`, `${P.nomeDe(c)}, versão ${S.sit[c.id].uso}`]); };
let ollama = null;
const lerOllama = async () => { ollama = (await tentar(() => api("/ollama"))) || { no_ar: false, modelos: [] }; };

function selecao(c, v, cols, id) {
  if (!cols) return `<select id="${id}" disabled><option>${v ? esc(v) : esc(c.vazio)}</option></select><small class="aviso-texto">As colunas aparecem quando os dados chegarem aqui. Ligue uma tabela ou execute o fluxo.</small>`;
  const falta = v && !cols.some((q) => q.nome === v);
  return `<select id="${id}" data-campo="${c.k}"><option value="">${esc(c.vazio)}</option>${falta ? `<option value="${esc(v)}" selected>${esc(v)} (não está nos dados)</option>` : ""}${cols.map((q) => `<option value="${esc(q.nome)}" ${q.nome === v ? "selected" : ""}>${esc(q.nome)}</option>`).join("")}</select>`;
}
/* Condições de um filtro e regras de uma decisão: uma linha por condição, lida como uma frase. */
const OPS = [[">=", "é pelo menos"], ["<=", "é no máximo"], ["=", "é"], ["!=", "não é"], ["contem", "contém"], ["vazio", "está vazio"]];
const opsDe = (tipo) => (tipo === "numero" || tipo === "data" || !tipo ? OPS : OPS.slice(2));
function linhas(n, c) {
  const v = n.params[c.k], cols = colunasPara(n), regra = c.tipo === "regras", total = v.length;
  const uma = (q, i) => {
    const tipo = cols?.find((w) => w.nome === q.coluna)?.tipo, ops = opsDe(tipo), nomes = [...new Set([...(cols || []).map((w) => w.nome), ...(q.coluna ? [q.coluna] : [])])], quem = `${regra ? "Regra" : "Condição"} ${i + 1}`;
    return `<div class="regra" data-linha="${i}"><div class="regra-se">${regra ? `<b>${i ? "Senão, se" : "Se"}</b>` : ""}<select data-parte="coluna" id="c-${c.k}-${i}-col" aria-label="${quem}: coluna"><option value="">Escolha a coluna</option>${nomes.map((w) => `<option value="${esc(w)}" ${w === q.coluna ? "selected" : ""}>${esc(w)}</option>`).join("")}</select>
      <span class="linha junta">${regra && i ? `<button class="icone mini-i" data-sobe="${i}" aria-label="Subir ${quem.toLowerCase()}" data-dica="Subir: decide antes">${ic("abre")}</button>` : ""}<button class="icone mini-i" data-tira="${i}" aria-label="Remover ${quem.toLowerCase()}" data-dica="Remover">${ic("fechar")}</button></span></div>
      <div class="regra-op"><select data-parte="op" id="c-${c.k}-${i}-op" aria-label="${quem}: comparação">${(ops.some(([o]) => o === q.op) ? ops : OPS).map(([o, t]) => `<option value="${o}" ${o === q.op ? "selected" : ""}>${t}</option>`).join("")}</select>${q.op === "vazio" ? "" : `<input type="text" data-parte="valor" id="c-${c.k}-${i}-val" value="${esc(q.valor)}" placeholder="valor" aria-label="${quem}: valor" spellcheck="false">`}</div>
      ${regra ? `<div class="regra-faz">${ic("seta")}<input type="text" data-parte="resposta" id="c-${c.k}-${i}-res" value="${esc(q.resposta)}" placeholder="o que fazer" aria-label="${quem}: resposta" maxlength="80"></div>` : ""}</div>`;
  };
  return `<div class="campo" data-linhas="${c.k}"><span class="rotulo">${esc(c.nome)}</span>${v.map(uma).join("")}${cols || !total ? "" : '<small class="aviso-texto">As colunas aparecem quando os dados chegarem aqui. Ligue uma tabela ou execute o fluxo.</small>'}<button class="botao mini-b" data-soma>${ic("mais")}${regra ? "Acrescentar regra" : "Acrescentar condição"}</button></div>`;
}
function ligarLinhas(el, n, mudar) {
  $$("[data-linhas]", el).forEach((z) => {
    const k = z.dataset.linhas, com = (f, refaz) => { const v = clone(n.params[k]); f(v); mudar(k, v, refaz); };
    $("[data-soma]", z).onclick = () => {
      const cols = colunasPara(n) || [], usa = cols.find((q) => q.tipo === "numero") || cols[0], regra = P.bloco(n).campos.find((c) => c.k === k).tipo === "regras";
      com((v) => v.push({ coluna: usa?.nome || null, op: usa && usa.tipo !== "numero" && usa.tipo !== "data" ? "=" : ">=", valor: "", ...(regra ? { resposta: "" } : {}) }), true);
      $(`#c-${k}-${n.params[k].length - 1}-col`, el)?.focus();
    };
    $$("[data-tira]", z).forEach((b) => { b.onclick = () => com((v) => v.splice(Number(b.dataset.tira), 1), true); });
    $$("[data-sobe]", z).forEach((b) => { b.onclick = () => { const i = Number(b.dataset.sobe); com((v) => { [v[i - 1], v[i]] = [v[i], v[i - 1]]; }, true); }; });
    $$("[data-parte]", z).forEach((i) => { i.onchange = () => { const q = Number(i.closest("[data-linha]").dataset.linha), parte = i.dataset.parte; com((v) => {
      v[q][parte] = i.value;
      if (parte === "coluna") { const tipo = colunasPara(n)?.find((c) => c.nome === i.value)?.tipo; if (!opsDe(tipo).some(([o]) => o === v[q].op)) v[q].op = "="; }
    }, i.tagName === "SELECT"); }; });
  });
}
function um(n, c) {
  const v = n.params[c.k], id = `c-${c.k}`, ajuda = c.ajuda ? `<small>${esc(c.ajuda)}</small>` : "", rot = `<label for="${id}">${esc(c.nome)}</label>`;
  if (c.tipo === "condicoes" || c.tipo === "regras") return linhas(n, c);
  if (c.tipo === "liga") return `<div class="campo"><label class="chave" for="${id}"><span>${esc(c.nome)}</span><input type="checkbox" role="switch" id="${id}" data-campo="${c.k}" ${v ? "checked" : ""}></label>${ajuda}</div>`;
  if (c.tipo === "escolha") return `<div class="campo"><span class="rotulo">${esc(c.nome)}</span><div class="segmento">${c.opcoes.map(([o, t]) => `<button data-opcao="${c.k}" data-valor="${o}" aria-pressed="${o === v}">${esc(t)}</button>`).join("")}</div>${ajuda}</div>`;
  if (c.tipo === "faixa") return `<div class="campo"><label for="${id}"><span>${esc(c.nome)}</span><output>${v}${esc(c.un)}</output></label><input type="range" id="${id}" data-campo="${c.k}" data-un="${esc(c.un)}" min="${c.min}" max="${c.max}" step="${c.passo}" value="${v}">${ajuda}</div>`;
  if (c.tipo === "numero") return `<div class="campo">${rot}<input type="text" inputmode="decimal" id="${id}" data-campo="${c.k}" data-numero value="${String(v ?? "").replace(".", ",")}">${ajuda}</div>`;
  if (c.tipo === "linha") return `<div class="campo">${rot}<input type="text" id="${id}" data-campo="${c.k}" value="${esc(v)}" spellcheck="false">${ajuda}</div>`;
  if (c.tipo === "texto") { const cols = n.tipo === "escrever" ? colunasPara(n) : n.tipo === "calcular" ? colunasPara(n)?.filter((q) => q.tipo === "numero") : null; return `<div class="campo">${rot}<textarea id="${id}" data-campo="${c.k}" rows="${n.tipo === "cap_agente" ? 8 : 4}">${esc(v)}</textarea>${cols ? `<div class="fichas">${cols.map((q) => `<button data-por="${esc(q.nome)}">${esc(q.nome)}</button>`).join("")}</div>` : ""}${ajuda}</div>`; }
  if (c.tipo === "coluna") return `<div class="campo">${rot}${selecao(c, v, colunasPara(n), id)}${ajuda}</div>`;
  if (c.tipo === "colunas") {
    const alvo = P.no(n.pai)?.params.alvo, cols = colunasPara(n), serie = n.tipo === "lebre" && P.fonteDe(n.pai)?.params, prevista = serie && (serie.valor || cols?.filter((q) => q.tipo === "numero").at(-1)?.nome);
    const us = serie ? cols?.filter((q) => q.tipo === "numero" && q.nome !== prevista && q.nome !== serie.data) : cols?.filter((q) => q.nome !== (alvo || cols.at(-1).nome));
    if (serie && us && !us.length) return `<div class="campo"><span class="rotulo">${esc(c.nome)}</span><p class="sec">Esta série não tem outras colunas de números. A LEBRE prevê só pelo passado dela.</p></div>`;
    return `<div class="campo"><span class="rotulo">${esc(c.nome)}</span>${us ? `<div class="marcas">${us.map((q) => `<label><input type="checkbox" data-coluna="${esc(q.nome)}" ${v.includes(q.nome) ? "" : "checked"}>${esc(q.nome)}</label>`).join("")}</div>` : '<p class="sec">Ligue dados ao modelo para ver as colunas.</p>'}${ajuda}</div>`;
  }
  if (c.tipo === "base") {
    const l = modelosDeBase(n), at = v ? `${v.cap}/${v.n}` : "";
    if (!l.length) return `<div class="campo"><span class="rotulo">${esc(c.nome)}</span><div class="nota-aviso">Ainda não há um SLM treinado com este tipo de dado. Treine um do zero primeiro.</div></div>`;
    if (at && !l.some(([k]) => k === at)) l.unshift([at, `${P.no(v.cap) ? P.nomeDe(P.no(v.cap)) : "Modelo que saiu do projeto"}, versão ${v.n}`]);
    return `<div class="campo">${rot}<select id="${id}" data-campo="base"><option value="">Escolha um SLM</option>${l.map(([k, t]) => `<option value="${k}" ${k === at ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>${ajuda}</div>`;
  }
  if (c.tipo === "ollama") {
    if (!ollama) return `<div class="campo" data-espera-ollama>${rot}<p class="sec">Procurando o Ollama…</p></div>`;
    if (!ollama.no_ar) return `<div class="campo">${rot}<div class="nota-aviso">O Ollama não está aberto neste computador. Instale pelo site ollama.com, abra e procure de novo.</div><button class="botao mini-b" data-reler>${ic("refazer")}Procurar de novo</button></div>`;
    return `<div class="campo">${rot}<select id="${id}" data-campo="${c.k}"><option value="">Escolha</option>${ollama.modelos.map((m) => `<option ${m === v ? "selected" : ""}>${esc(m)}</option>`).join("")}</select>${ollama.modelos.length ? ajuda : '<small class="aviso-texto">O Ollama está aberto, mas sem modelos. Baixe um pelo próprio Ollama.</small>'}</div>`;
  }
  return "";
}
/* Alguns campos só fazem sentido com outro ligado. */
const vem = (n, sai) => P.ligados(n.id).some((q) => P.bloco(q).sai === sai);
const SO_SE = {
  mcp: { comando: (p) => p.transporte === "programa", endereco: (p) => p.transporte === "endereco" },
  condutor: { confianca: (p, n) => P.decide(P.nucleo(n.pai)), limite: (p, n) => P.nucleo(n.pai)?.tipo === "llm" },
  cap_texto: { base: (p) => p.partida === "ajuste" },
  midia: { quer: (p) => !p.arquivo },
  escrever: { corte: (p) => p.filtro },
  escolher: { limite: (p) => p.objetivo !== "min", minimo: (p) => p.objetivo === "min", por_grupo: (p) => p.grupo },
  filtrar: { juntar: (p) => p.condicoes.length > 1, ordem: (p) => p.ordenar },
  resumir: { coluna: (p) => p.conta !== "contar" },
  dimensionar: { coluna: (p, n) => vem(n, "tabela"), folga: (p, n) => vem(n, "modelo") },
};
const cabe = (n, c) => { const f = SO_SE[n.tipo]?.[c.k]; return !f || !!f(n.params, n); };
export function camposHtml(n, abertos) {
  const cs = P.bloco(n).campos.filter((c) => cabe(n, c)), extra = cs.filter((c) => c.extra);
  const mudouExtra = extra.some((c) => JSON.stringify(n.params[c.k]) !== JSON.stringify(P.bloco(n).params[c.k]));
  return `${cs.filter((c) => !c.extra).map((c) => um(n, c)).join("")}${extra.length ? `<details class="mais" ${abertos || mudouExtra ? "open" : ""}><summary>Mais ajustes</summary><div class="pilha">${extra.map((c) => um(n, c)).join("")}</div></details>` : ""}`;
}
/* ``mudar(k, valor, refazer)``: ``refazer`` pede para redesenhar o painel. */
export function ligarCampos(el, n, mudar) {
  ligarLinhas(el, n, mudar);
  const campo = (k) => P.bloco(n).campos.find((c) => c.k === k);
  $$("[data-campo]", el).forEach((i) => {
    const k = i.dataset.campo, tipo = campo(k).tipo;
    if (tipo === "faixa") i.oninput = () => { $("output", i.parentElement).textContent = `${i.value}${i.dataset.un}`; mudar(k, Number(i.value)); };
    else if (tipo === "liga") i.onchange = () => mudar(k, i.checked);
    else if (tipo === "numero") i.onchange = () => { const q = Number(i.value.replace(/\.(?=\d{3}\b)/g, "").replace(",", ".")); if (Number.isFinite(q)) mudar(k, q); else i.value = String(n.params[k]).replace(".", ","); };
    else if (tipo === "base") i.onchange = () => { const [cap, q] = i.value.split("/"); mudar(k, i.value ? { cap, n: Number(q) } : null, true); };
    else if (i.tagName === "SELECT") i.onchange = () => mudar(k, tipo === "coluna" ? i.value || null : i.value, true);
    else i.onchange = () => mudar(k, i.value);
  });
  $$("[data-opcao]", el).forEach((b) => { b.onclick = () => mudar(b.dataset.opcao, b.dataset.valor, true); });
  $$("[data-coluna]", el).forEach((i) => { i.onchange = () => mudar("fora", $$("[data-coluna]", el).filter((q) => !q.checked).map((q) => q.dataset.coluna)); });
  $$("[data-por]", el).forEach((b) => { b.onclick = () => { const t = $("textarea", b.closest(".campo")), p = `{${b.dataset.por}}`; t.setRangeText(p, t.selectionStart, t.selectionEnd, "end"); t.focus(); mudar(t.dataset.campo, t.value); }; });
  const refaz = async () => { await lerOllama(); mudar(null, null, true); };
  if ($("[data-espera-ollama]", el)) refaz();
  const r = $("[data-reler]", el); if (r) r.onclick = refaz;
}
