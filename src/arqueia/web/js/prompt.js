/* O prompt de sistema de um SLM de textos. Ele só obedece ao que estudou, então a tela mostra o que é isso e deixa testar. */
import { $, $$, api, esc, ic, lembrar, num, tentar } from "./base.js";
import { P } from "./projeto.js";
import { S, atual, doModelo, mudou, treinando } from "./estado.js";
import { fichaDe } from "./doca-bloco.js";
import { fraseDe } from "./explorar/texto.js";
import { C } from "./canvas.js";

const st = {}; /* por modelo e versão: o que ele estudou, o começo do teste e o último resultado */
const chave = (n, a) => `${P.id}/${n.id}/${a.qual}/${S.sit[n.id]?.assinatura}`;
export const promptDe = (cap) => (P.no(cap)?.params.prompt || "").trim();
const curto = (t) => (t.length > 46 ? `${t.slice(0, 45)}…` : t);
/* Uma linha para as outras telas, onde o prompt também vale. */
export const comPrompt = (cap) => { const p = promptDe(cap); return p ? `Com o prompt de sistema “${esc(curto(p))}”.` : ""; };

const lista = (q, p) => (q.lista?.length ? `<div class="linha junta sobra"><span class="sec">Ele estudou:</span></div><div class="fichas grandes">${q.lista.map(([i, n]) => `<button data-instrui="${esc(i)}" aria-pressed="${i.toLowerCase() === p.toLowerCase().replace(/\.$/, "")}" data-dica="${num(n, 0)} exemplos">${esc(i)}</button>`).join("")}${p ? '<button data-instrui="" class="leve">Sem prompt</button>' : ""}</div>` : "");
const analise = (r) => (r ? `${r.avisos.map((a) => `<p class="aviso-texto">${esc(a)}</p>`).join("")}<p class="sec">${r.tokens ? `O prompt ocupa ${num(r.tokens, 0)} dos ${num(r.contexto, 0)} tokens da janela de contexto. Sobram ${num(r.sobram, 0)}.` : `A janela de contexto tem ${num(r.contexto, 0)} tokens, e o prompt ocupa parte dela.`}</p>` : "");
const saida = (r) => (!r ? "" : `<div class="com-sem"><div><small>Com o prompt</small><p>${esc(r.com.trim() || "(terminou aqui)")}</p></div><div><small>Sem o prompt</small><p>${esc(r.sem.trim() || "(terminou aqui)")}</p></div></div><p class="${r.mudou ? "sec" : "aviso-texto"}">${r.mudou ? "O prompt mudou o texto. O sorteio foi o mesmo nos dois, então a diferença vem dele." : "O prompt não mudou nada neste começo."}</p>`);

export function secaoPrompt(n) {
  const p = n.params.prompt || "", a = atual(n.id), q = a && st[chave(n, a)];
  const corpo = !a ? '<p class="sec">Ele só segue instruções que estudou. Para ensinar, use dados com a coluna <b>instrução</b>: em Com quais dados, escolha <b>Com instrução</b>. Depois do treino, elas aparecem aqui.</p>'
    : !q ? '<p class="sec">Vendo o que ele estudou…</p>'
      : `${lista(q, p)}${q.lista?.length ? "" : '<p class="sec">Este SLM não estudou instruções. O prompt entra como começo do texto, e ele não sabe obedecer. Para ensinar, use dados com a coluna <b>instrução</b>.</p>'}<div data-analise>${analise(q.r)}</div><div class="linha junta testa"><input type="text" data-teste-comeco value="${esc(q.comeco)}" aria-label="Começo do texto para testar" maxlength="1000" autocomplete="off"><button class="botao" data-testar-prompt ${p.trim() ? "" : "disabled"}>${ic("comparar")}Testar com e sem</button></div><div data-saida aria-live="polite">${saida(q.teste)}</div>`;
  return `<details class="p-secao prompt-slm" ${lembrar("promptSlm") ?? (!!p || !!q?.lista?.length) ? "open" : ""}><summary>Prompt de sistema</summary><div class="pilha"><textarea id="p-prompt" rows="2" maxlength="4000" placeholder="Por exemplo: formal" aria-label="Prompt de sistema">${esc(p)}</textarea><small class="sec">Vai antes de cada texto que ele escreve, aqui, no fluxo e no arquivo exportado. Mudar o prompt não pede outro treino.</small>${corpo}</div></details>`;
}
export function ligarPrompt(c, n) {
  const d = $(".prompt-slm", c);
  if (!d) return;
  const a = atual(n.id), k = a && chave(n, a), t = $("#p-prompt", d), pede = (x) => api(`${doModelo(n.id)}/ver`, { corpo: { qual: a.qual, o: "instruir", ...x } });
  d.ontoggle = () => lembrar("promptSlm", d.open);
  const analisar = async () => { const q = st[k]; if (!q) return; const p = t.value; q.r = await pede({ prompt: p }).catch(() => null); const e = $(".prompt-slm [data-analise]", c); if (e && P.sel === n.id && $("#p-prompt", c)?.value === p) e.innerHTML = analise(q.r); };
  const por = (v) => { P.guardar(`${n.id}.prompt`); n.params.prompt = v; mudou(); C.desenhar(); };
  let espera;
  t.oninput = () => { por(t.value); clearTimeout(espera); espera = setTimeout(analisar, 280); const b = $("[data-testar-prompt]", d); if (b) b.disabled = !t.value.trim(); $$("[data-instrui]", d).forEach((x) => x.setAttribute("aria-pressed", x.dataset.instrui.toLowerCase() === t.value.trim().toLowerCase() && !!t.value.trim())); };
  $$("[data-instrui]", d).forEach((b) => { b.onclick = () => { t.value = b.dataset.instrui; t.oninput(); }; });
  const i = $("[data-teste-comeco]", d); if (i) i.oninput = () => { st[k].comeco = i.value; };
  const b = $("[data-testar-prompt]", d);
  if (b) b.onclick = () => tentar(async () => { b.disabled = true; try { st[k].teste = await pede({ prompt: t.value, texto: i.value, semente: Math.floor(Math.random() * 1e6) }); } finally { b.disabled = false; } const s = P.sel === n.id && $(".prompt-slm [data-saida]", c); if (s) s.innerHTML = saida(st[k].teste); });
  if (a && !st[k] && !treinando(n.id)) tentar(async () => {
    const f = await fichaDe(n.id, a.qual), [r, comeco] = await Promise.all([pede({ prompt: t.value }), fraseDe(n.id, f)]);
    st[k] = { lista: f.modelo.instrucoes?.lista || [], r, comeco, teste: null };
    const velho = $(".prompt-slm", c);
    if (P.sel !== n.id || !velho?.isConnected || velho !== d) return;
    const foco = document.activeElement === t, onde = t.selectionStart;
    d.outerHTML = secaoPrompt(n); ligarPrompt(c, n);
    if (foco) { const novo = $("#p-prompt", c); novo.focus({ preventScroll: true }); novo.setSelectionRange(onde, onde); }
  });
}
