/* Raio X: peças comuns. Cada família tem a própria visualização em raio-x-*.js. */
(() => {
  const { $, $$, esc } = ARQ;
  ARQ.familiasRaioX = {};
  ARQ.semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  let relogio = null;
  ARQ.pararRaioX = () => { clearInterval(relogio); relogio = null; };
  ARQ.tocarRaioX = (f, ms) => { ARQ.pararRaioX(); relogio = setInterval(f, ms); };
  ARQ.tocandoRaioX = () => relogio !== null;

  ARQ.limites = (mostra, nao) => `<div class="explica limites"><span><b>O que isto mostra:</b> ${mostra}</span><span><b>O que isto não prova:</b> ${nao}</span></div>`;

  /* Trilho de etapas numeradas, com anterior, seguinte e reprodução. */
  ARQ.trilho = (etapas, atual) => `<div class="trilho"><ol>${etapas.map((t, i) => `<li><button data-etapa="${i}" ${i === atual ? 'aria-current="step"' : ""} class="${i < atual ? "feita" : ""}"><span>${i + 1}</span>${esc(t)}</button></li>`).join("")}</ol>
    <button class="botao" data-tocar>${ARQ.ic(ARQ.tocandoRaioX() ? "pausa" : "tocar")}${ARQ.tocandoRaioX() ? "Pausar" : "Assistir"}</button></div>`;
  ARQ.ligarTrilho = (el, total, atual, ir) => {
    $$("[data-etapa]", el).forEach((b) => {
      b.onclick = () => { ARQ.pararRaioX(); ir(Number(b.dataset.etapa)); $(`[data-etapa="${b.dataset.etapa}"]`, el).focus(); };
    });
    $("[data-tocar]", el).onclick = () => {
      if (ARQ.tocandoRaioX()) { ARQ.pararRaioX(); ir(atual()); return; }
      const avancar = () => { if (atual() >= total - 1) { ARQ.pararRaioX(); ir(atual()); } else ir(atual() + 1); };
      ARQ.tocarRaioX(avancar, 3600);
      ir(atual() >= total - 1 ? 0 : atual());
    };
  };
  ARQ.raioX = (el) => { ARQ.pararRaioX(); ARQ.familiasRaioX[ARQ.estado.projeto](el); };
})();
