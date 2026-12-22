/* Canvas de blocos e ligações, usado pela Arquitetura e pelo agente. */
ARQ.canvas = (area, op) => {
  const { $, $$, esc, ic } = ARQ;
  const L = 190, PORTA = 33;
  const v = op.visao || { x: 60, y: 110, z: 1 };
  let puxando = null, ocupado = false;
  area.innerHTML = `<div class="canvas" data-canvas><div class="palco"><svg class="fios" aria-hidden="true"></svg><div class="blocos"></div></div></div>`;
  const tela = $(".canvas", area), palco = $(".palco", area), svg = $("svg.fios", area), caixa = $(".blocos", area);
  const acha = (id) => op.nos().find((n) => n.id === id);

  function mover() {
    palco.style.transform = `translate(${v.x}px, ${v.y}px) scale(${v.z})`;
    tela.classList.toggle("longe", v.z < 0.62);
    tela.style.backgroundPosition = `${v.x}px ${v.y}px`;
    tela.style.backgroundSize = `${22 * v.z}px ${22 * v.z}px`;
    if (op.aoMover) op.aoMover(v);
  }
  function caminho(a, b) {
    const x1 = a.x + L, y1 = a.y + PORTA, x2 = b.x, y2 = b.y + PORTA;
    if (x2 > x1 + 12) {
      const m = (x1 + x2) / 2;
      return { d: `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`, x: m, y: (y1 + y2) / 2 - 10 };
    }
    const abaixo = y2 >= y1, my = Math.abs(y2 - y1) > 100 ? (y1 + y2) / 2 : Math.max(y1, y2) + 78;
    const s = my > y1 ? 1 : -1, t = y2 > my ? 1 : -1, r = 14;
    const d = `M${x1} ${y1}h10q${r} 0 ${r} ${s * r}V${my - s * r}q0 ${s * r} ${-r} ${s * r}H${x2 - 10}q${-r} 0 ${-r} ${t * r}V${y2 - t * r}q0 ${t * r} ${r} ${t * r}H${x2}`;
    return { d, x: (x1 + x2) / 2, y: my - (abaixo ? 7 : 9) };
  }
  function fios() {
    svg.innerHTML = op.ligacoes().map((l, i) => {
      const a = acha(l.de), b = acha(l.para);
      if (!a || !b) return "";
      const c = caminho(a, b), info = op.rotulo(l, i);
      const classe = `${op.selFio() === i ? " sel" : ""}${info.erro ? " erro" : ""}`;
      return `<path class="fio${classe}" d="${c.d}"/><path class="fio-alvo" data-fio="${i}" ${info.dica ? `data-dica="${esc(info.dica)}"` : ""} d="${c.d}"/><text class="rotulo-fio${info.erro ? " erro" : ""}" x="${c.x}" y="${c.y}">${esc(info.texto)}</text>`;
    }).join("") + (puxando ? `<path class="fio sel" d="M${puxando.x1} ${puxando.y1}L${puxando.x2} ${puxando.y2}"/>` : "");
  }
  function desenhar() {
    const foco = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.no : null;
    caixa.innerHTML = op.nos().map((n) => {
      const t = op.tipos[n.tipo], erro = op.erro(n);
      const estado = `${op.sel() === n.id ? " sel" : ""}${erro ? " erro" : ""}${op.ativo && op.ativo() === n.id ? " ativo" : ""}`;
      return `<div class="bloco${estado}" data-no="${n.id}" tabindex="0" role="button" aria-pressed="${op.sel() === n.id}" style="--cor:var(--cat-${t.cat});left:${n.x}px;top:${n.y}px">
        ${t.entra ? `<span class="porta entra" data-entra="${n.id}"></span>` : ""}
        <span class="chapa">${ic(n.icone || t.icone || n.tipo)}</span><span><b>${esc(n.nome || t.nome)}</b><small>${esc(op.resumo(n))}</small></span>
        ${t.final ? "" : `<span class="porta sai" data-sai="${n.id}" data-dica="Arraste até outro bloco para ligar"></span>`}
        ${erro ? `<span class="selo erro marca-erro">! ajustar</span>` : ""}</div>`;
    }).join("");
    fios();
    if (foco) { const e = $(`[data-no="${foco}"]`, caixa); if (e) e.focus({ preventScroll: true }); }
  }
  /* A margem é a parte coberta pelo painel da direita. */
  function ajustar(margem = v.margem || 0) {
    const ns = op.nos(), r = tela.getBoundingClientRect(), util = r.width - margem;
    v.margem = margem;
    if (!ns.length || util <= 0) return;
    const x0 = Math.min(...ns.map((n) => n.x)) - 30, x1 = Math.max(...ns.map((n) => n.x)) + L + 40;
    const y0 = Math.min(...ns.map((n) => n.y)) - 20, y1 = Math.max(...ns.map((n) => n.y)) + 90;
    const topo = 86, base = 74;
    v.z = Math.min(1.1, util / (x1 - x0), (r.height - topo - base) / (y1 - y0));
    v.x = (util - (x1 - x0) * v.z) / 2 - x0 * v.z;
    v.y = topo + (r.height - topo - base - (y1 - y0) * v.z) / 2 - y0 * v.z;
    mover();
  }
  function zoom(f, cx, cy) {
    const r = tela.getBoundingClientRect(), x = cx === undefined ? r.width / 2 : cx - r.left, y = cy === undefined ? r.height / 2 : cy - r.top;
    const z = Math.min(2, Math.max(0.3, v.z * f));
    v.x = x - (x - v.x) * (z / v.z); v.y = y - (y - v.y) * (z / v.z); v.z = z;
    mover();
  }
  tela.addEventListener("wheel", (ev) => { ev.preventDefault(); zoom(ev.deltaY < 0 ? 1.1 : 1 / 1.1, ev.clientX, ev.clientY); }, { passive: false });

  tela.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0 || ocupado) return;
    const sai = ev.target.closest("[data-sai]"), bloco = ev.target.closest("[data-no]"), fio = ev.target.closest("[data-fio]");
    if (fio) { op.aoSelFio(Number(fio.dataset.fio)); return; }
    const x0 = ev.clientX, y0 = ev.clientY;
    let aoAndar, aoSoltar, andou = false;
    if (sai) {
      const n = acha(sai.dataset.sai);
      puxando = { x1: n.x + L, y1: n.y + PORTA, x2: n.x + L, y2: n.y + PORTA };
      const r = tela.getBoundingClientRect();
      $$("[data-entra]", caixa).forEach((p) => p.classList.toggle("ok", p.dataset.entra !== n.id && op.combina(n.id, p.dataset.entra)));
      aoAndar = (e) => { puxando.x2 = (e.clientX - r.left - v.x) / v.z; puxando.y2 = (e.clientY - r.top - v.y) / v.z; fios(); };
      aoSoltar = (e) => {
        puxando = null;
        const sob = document.elementFromPoint(e.clientX, e.clientY), alvo = sob && sob.closest("[data-no]");
        if (alvo && alvo.dataset.no !== n.id) op.aoLigar(n.id, alvo.dataset.no); else desenhar();
      };
    } else if (bloco) {
      const n = acha(bloco.dataset.no), ix = n.x, iy = n.y;
      aoAndar = (e) => {
        if (!andou) { if (Math.hypot(e.clientX - x0, e.clientY - y0) < 4) return; andou = true; op.antesDeMudar(); }
        n.x = Math.round(ix + (e.clientX - x0) / v.z); n.y = Math.round(iy + (e.clientY - y0) / v.z);
        bloco.style.left = `${n.x}px`; bloco.style.top = `${n.y}px`; fios();
      };
      aoSoltar = () => { if (!andou) op.aoSel(n.id); };
    } else {
      const ix = v.x, iy = v.y;
      tela.classList.add("arrastando");
      aoAndar = (e) => { andou = true; v.x = ix + e.clientX - x0; v.y = iy + e.clientY - y0; mover(); };
      aoSoltar = () => { tela.classList.remove("arrastando"); if (!andou) op.aoSel(null); };
    }
    ocupado = true;
    const fim = (e) => {
      ocupado = false;
      removeEventListener("pointermove", aoAndar); removeEventListener("pointerup", fim); removeEventListener("pointercancel", fim);
      aoSoltar(e);
    };
    addEventListener("pointermove", aoAndar); addEventListener("pointerup", fim); addEventListener("pointercancel", fim);
  });
  tela.addEventListener("keydown", (ev) => {
    const b = ev.target.closest("[data-no]");
    if (!b) return;
    const n = acha(b.dataset.no), p = ev.shiftKey ? 40 : 10;
    const d = { ArrowLeft: [-p, 0], ArrowRight: [p, 0], ArrowUp: [0, -p], ArrowDown: [0, p] }[ev.key];
    if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); op.aoSel(n.id); }
    else if (d) { ev.preventDefault(); if (!ev.repeat) op.antesDeMudar(); n.x += d[0]; n.y += d[1]; desenhar(); }
  });
  /* Reenquadra quando a área muda de largura: janela, painéis ou modo foco. */
  const largura = () => Math.round(tela.getBoundingClientRect().width);
  new ResizeObserver(() => { const l = largura(); if (l && v.l && Math.abs(l - v.l) > 4) ajustar(); if (l) v.l = l; }).observe(tela);
  desenhar(); mover();
  /* Traz o bloco para a parte visível, descontando o painel da direita. */
  function revelar(id, margem) {
    const n = acha(id), r = tela.getBoundingClientRect();
    if (!n || !r.width) return;
    const sobra = (n.x + L) * v.z + v.x - (r.width - margem - 20);
    if (sobra > 0) { v.x -= sobra; mover(); }
  }
  return { desenhar, ajustar, zoom, revelar, visao: v };
};
