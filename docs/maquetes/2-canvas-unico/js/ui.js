/* Ajudantes de interface compartilhados pelas vistas. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const ic = (n) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${ARQ.icones[n] || ""}"/></svg>`;
  const num = (v, casas = 0) => Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  const curto = (v) => (v >= 1e6 ? `${num(v / 1e6, 2)} milhões` : v >= 1e3 ? `${num(v / 1e3)} mil` : num(v));
  const tempo = (s) => (s < 90 ? `${num(s)} s` : s < 5400 ? `${num(s / 60)} min` : s < 172800 ? `${num(s / 3600, 1)} h` : `${num(s / 86400, 1)} dias`);

  let relogio;
  function recado(texto, acao) {
    const r = $("#recado");
    r.textContent = texto;
    if (acao) { const b = document.createElement("button"); b.textContent = acao.nome; b.onclick = () => { r.classList.add("oculto"); acao.faz(); }; r.append(b); }
    r.classList.remove("oculto");
    clearTimeout(relogio);
    relogio = setTimeout(() => r.classList.add("oculto"), acao ? 9000 : 4200);
  }
  function dialogo(titulo, corpo, aoAbrir) {
    const d = $("#dialogo");
    d.innerHTML = `<div class="pilha"><div class="linha entre"><h2 id="dialogo-titulo">${esc(titulo)}</h2><button class="botao leve" data-fechar>Fechar</button></div><div class="pilha">${corpo}</div></div>`;
    if (!d.open) d.showModal();
    $$("[data-fechar]", d).forEach((b) => { b.onclick = () => d.close(); });
    if (aoAbrir) aoAbrir(d);
    return d;
  }
  function dica(ev, texto) {
    const d = $("#dica");
    if (!texto) { d.classList.add("oculto"); return; }
    d.textContent = texto;
    d.classList.remove("oculto");
    const { width: w, height: h } = d.getBoundingClientRect();
    d.style.left = `${Math.min(ev.clientX + 14, innerWidth - w - 8)}px`;
    d.style.top = `${Math.max(8, ev.clientY - h - 12)}px`;
  }
  document.addEventListener("pointermove", (ev) => {
    const alvo = ev.target.closest && ev.target.closest("[data-dica]");
    if (alvo) dica(ev, alvo.dataset.dica);
    else if (!(ev.target.closest && ev.target.closest("[data-mira]"))) dica(ev, "");
  });
  function abas(lista, atual, nome) {
    return `<div class="abas" role="tablist">${lista.map(([id, t]) => `<button role="tab" data-${nome}="${id}" aria-selected="${id === atual}">${esc(t)}</button>`).join("")}</div>`;
  }
  Object.assign(ARQ, { $, $$, esc, ic, num, curto, tempo, recado, dialogo, dica, abas });
})();
