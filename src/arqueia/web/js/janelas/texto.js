/* Textos por inteiro. Os muito grandes vêm em partes, e a busca passa por todas. */
import { $, api, esc, ic, num, plural, tentar } from "../base.js";

export async function montar(j) {
  const el = j.corpo, t = { parte: 0, ps: new Map(), base: new Map(), achados: null, onde: -1 };
  el.classList.add("tx");
  el.innerHTML = `<div class="gr-barra"><input type="search" placeholder="Procurar no texto inteiro" aria-label="Procurar no texto inteiro"><button class="icone" data-ant aria-label="Anterior" data-dica="Anterior (Shift+Enter)">${ic("abre")}</button><button class="icone" data-seg aria-label="Próximo" data-dica="Próximo (Enter)">${ic("desce")}</button><small class="sec tx-achados" role="status"></small><span class="vao"></span><span class="tx-partes linha junta"></span></div><div class="tx-area"><div class="tx-fundo" aria-hidden="true"></div><textarea spellcheck="false" aria-label="Texto"></textarea></div>`;
  const ta = $("textarea", el), fundo = $(".tx-fundo", el), busca = $("input", el), info = $(".tx-achados", el);
  let total = 1, letras = 0, linha = 1, marcas = [];

  const termo = () => busca.value.toLowerCase();
  const ler = async (p) => {
    const r = await api(`${j.raiz()}/texto?${new URLSearchParams({ parte: p, busca: termo() })}`);
    total = r.partes; letras = r.letras; linha = r.linha; t.achados = r.achados || null; t.base.set(r.parte, r.texto);
    return r;
  };
  async function ir(p) { const r = await ler(p); t.parte = r.parte; ta.value = t.ps.get(r.parte) ?? r.texto; ta.scrollTop = 0; barra(); marcar(); }
  function barra() {
    const c = $(".tx-partes", el);
    c.innerHTML = total < 2 ? "" : `<button class="icone" data-p="-1" aria-label="Parte anterior" ${t.parte ? "" : "disabled"}>${ic("anterior")}</button><small>Parte ${t.parte + 1} de ${num(total, 0)}, da linha ${num(linha, 0)}</small><button class="icone" data-p="1" aria-label="Próxima parte" ${t.parte < total - 1 ? "" : "disabled"}>${ic("seta")}</button>`;
    c.querySelectorAll("[data-p]").forEach((b) => { b.onclick = () => tentar(() => ir(t.parte + Number(b.dataset.p))); });
  }
  /* O fundo repete o texto, com as mesmas quebras, só para pintar o que foi achado. */
  function marcar() {
    const b = termo(), v = ta.value; marcas = [];
    if (!b) { fundo.textContent = ""; info.textContent = ""; t.onde = -1; return; }
    const baixo = v.toLowerCase(), pos = []; for (let i = baixo.indexOf(b); i >= 0 && pos.length < 5000; i = baixo.indexOf(b, i + b.length)) pos.push(i);
    let k = 0; fundo.innerHTML = `${pos.map((i) => { const s = `${esc(v.slice(k, i))}<mark>${esc(v.slice(i, i + b.length))}</mark>`; k = i + b.length; return s; }).join("")}${esc(v.slice(k))}\n`;
    marcas = [...fundo.querySelectorAll("mark")]; fundo.scrollTop = ta.scrollTop; contar();
  }
  function contar() { const n = (t.achados || []).reduce((a, q, i) => a + (i === t.parte ? marcas.length : q), 0), antes = (t.achados || []).slice(0, t.parte).reduce((a, q) => a + q, 0); info.textContent = !n ? "Nada encontrado" : t.onde >= 0 ? `${num(antes + t.onde + 1, 0)} de ${num(n, 0)}` : plural(n, "vez", "vezes"); }
  async function pular(d) {
    if (!termo()) return;
    if (!t.achados) { await ler(t.parte); marcar(); }
    let k = t.onde < 0 ? (d > 0 ? 0 : marcas.length - 1) : t.onde + d;
    if (k < 0 || k >= marcas.length) {
      let p = t.parte; for (let i = 0; i < total; i++) { p = (p + d + total) % total; if (p === t.parte || t.achados[p]) break; }
      if (p !== t.parte) await ir(p);
      k = d > 0 ? 0 : marcas.length - 1;
    }
    marcas[t.onde]?.classList.remove("eu"); t.onde = marcas.length ? k : -1;
    const m = marcas[k]; if (m) { m.classList.add("eu"); ta.scrollTop = m.offsetTop - ta.clientHeight / 2; fundo.scrollTop = ta.scrollTop; }
    contar();
  }
  ta.onscroll = () => { fundo.scrollTop = ta.scrollTop; };
  let e1, e2;
  ta.oninput = () => { if (ta.value === t.base.get(t.parte)) t.ps.delete(t.parte); else t.ps.set(t.parte, ta.value); j.mudou(); if (termo()) { clearTimeout(e1); e1 = setTimeout(() => { t.onde = -1; marcar(); }, 200); } };
  busca.oninput = () => { clearTimeout(e2); t.achados = null; t.onde = -1; e2 = setTimeout(() => tentar(async () => { if (termo()) await ler(t.parte); marcar(); if (termo()) await pular(1); }), 260); };
  busca.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); clearTimeout(e2); tentar(() => pular(e.shiftKey ? -1 : 1)); } else if (e.key === "Escape" && busca.value) { e.preventDefault(); busca.value = ""; marcar(); } };
  el.addEventListener("keydown", (e) => { if (e.ctrlKey && e.key.toLowerCase() === "f") { e.preventDefault(); busca.focus(); busca.select(); } });
  $("[data-ant]", el).onclick = () => tentar(() => pular(-1)); $("[data-seg]", el).onclick = () => tentar(() => pular(1));
  await ir(j.antes?.parte || 0);
  let guardada = null;
  const lem = () => ({ parte: t.parte, rola: ta.scrollTop });
  return {
    sujo: () => t.ps.size > 0,
    resumo: () => `${num(letras + [...t.ps].reduce((a, [p, v]) => a + v.length - (t.base.get(p)?.length ?? v.length), 0), 0)} letras`,
    corpo: () => ({ partes: Object.fromEntries(t.ps) }),
    lembranca: () => guardada || lem(),
    limpar: () => { guardada = lem(); t.ps.clear(); },
    pronto: () => { if (j.antes) ta.scrollTop = j.antes.rola; ta.focus({ preventScroll: true }); if (!j.antes) ta.setSelectionRange(0, 0); },
  };
}
