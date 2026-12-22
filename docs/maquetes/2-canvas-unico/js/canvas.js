/* Canvas único: blocos, cápsulas que se abrem, ligações, arraste e zoom. */
(() => {
  const { $, $$, esc, ic, P } = ARQ, v = { x: 40, y: 40, z: 1 };
  let tela, palco, camada, ocupado = false, mexeu = false, puxando = null, alvo = {}, pulsos = new Set();
  const C = ARQ.canvas = {};
  const bloco = P.bloco, cx = (n) => { const p = P.posicao(n), t = P.tamanho(n), y = P.familia(n) && n.aberta ? 27 : t.a / 2; return { e: [p.x, p.y + y], s: [p.x + t.l, p.y + y] }; };

  /* Fios */
  function curva([x1, y1], [x2, y2]) {
    if (x2 > x1 + 8) { const m = Math.max(12, Math.min(90, (x2 - x1) / 2)); return `M${x1} ${y1}C${x1 + m} ${y1} ${x2 - m} ${y2} ${x2} ${y2}`; }
    const m = Math.abs(y2 - y1) > 50 ? (y1 + y2) / 2 : Math.max(y1, y2) + 56, s = m > y1 ? 1 : -1, t = y2 > m ? 1 : -1, r = Math.min(11, Math.abs(m - y1) / 2, Math.abs(y2 - m) / 2);
    return `M${x1} ${y1}h4q${r} 0 ${r} ${s * r}V${m - s * r}q0 ${s * r} ${-r} ${s * r}H${x2 - 4}q${-r} 0 ${-r} ${t * r}V${y2 - t * r}q0 ${t * r} ${r} ${t * r}H${x2}`;
  }
  const cor = (n) => `var(--cat-${bloco(n).cat})`;
  function fios() {
    /* Fios de fora passam por trás das cápsulas; os de dentro, por cima. */
    const linhas = { fora: "", dentro: "" };
    P.fios.forEach((f, i) => {
      const a = P.no(f.de), b = P.no(f.para);
      if (!a || !b || (a.pai && !P.no(a.pai).aberta)) return;
      const d = curva(cx(a).s, cx(b).e), dentro = !!a.pai, viva = pulsos.has(f.de) || (dentro ? ARQ.treinos.andamento(a.pai) : ARQ.treinos.andamento(f.para));
      linhas[dentro ? "dentro" : "fora"] += `<path class="fio-alvo" data-fio="${i}" d="${d}"/><path class="fio${P.selFio === i ? " sel" : ""}${viva ? " viva" : ""}${alvo.fio === i ? " recebe" : ""}" style="--cor:${cor(a)}" d="${d}"/>`;
    });
    /* A entrada e a saída da cápsula aparecem ligadas às peças das pontas. */
    const reto = ([x1, y1], x2) => `<path class="fio borda" d="M${x1} ${y1}H${x2}"/>`;
    const bordas = P.capsulas().filter((c) => c.aberta).map((c) => {
      const f = ARQ.familias[P.familia(c)], fs = P.filhos(c.id), a = fs.find((n) => n.tipo === f.primeira), z = fs.find((n) => n.tipo === f.ultima);
      return (a ? reto(cx(a).e, cx(c).e[0]) : "") + (z ? reto(cx(z).s, cx(c).s[0]) : "");
    }).join("");
    $(".fios.fora", palco).innerHTML = linhas.fora;
    $(".fios.dentro", palco).innerHTML = bordas + linhas.dentro + (puxando ? `<path class="fio puxando" d="${curva(puxando.de, puxando.ate)}"/>` : "");
  }

  /* Blocos */
  const portas = (n) => { const b = bloco(n); return (b.entra.length ? `<i class="porta entra" data-entra="${n.id}"></i>` : "") + (b.sai !== "fim" && b.sai !== "conversa" ? `<i class="porta sai" data-sai="${n.id}" data-dica="Arraste até outro bloco para ligar"></i>` : ""); };
  function metrica(c) {
    const q = ARQ.treinos.andamento(c.id), v = ARQ.treinos.emUso(c.id), f = P.familia(c);
    if (q) return `<div class="progresso"><i style="width:${(q.feitos / q.total) * 100}%"></i></div>`;
    return `<small>${v ? ARQ.vereditos.placar(f, v) : "ainda não aprendeu"}</small>`;
  }
  const selo = (c) => { const [k, t] = ARQ.treinos.rotulo(c.id); return `<span class="selo ${k}">${t}</span>`; };
  /* O resultado aparece no próprio bloco. */
  function saida(n) {
    const r = ARQ.fluxo.saida(n.id);
    if (!r) return ARQ.fluxo.decide(n) ? `<div class="saida espera">Execute para ver</div>` : "";
    return `<div class="saida${r.falta ? " falta" : ""}${ARQ.fluxo.velho() ? " velha" : ""}" ${r.falta ? `data-dica="${esc(r.falta)}"` : ARQ.fluxo.velho() ? 'data-dica="Algo mudou. Execute de novo."' : ""}>${ic(r.falta ? "fechar" : "seta")}<span>${esc(r.falta || r.linha)}</span></div>`;
  }
  function capsula(n, pos, t) {
    const b = bloco(n), base = `data-no="${n.id}" tabindex="0" role="group" aria-label="${esc(P.nome(n))}, ${b.nome}" style="--cor:${cor(n)};left:${pos.x}px;top:${pos.y}px;width:${t.l}px;height:${t.a}px"`;
    const cls = `${P.sel === n.id ? " sel" : ""}${ARQ.treinos.estado(n.id) === "problema" ? " erro" : ""}${pulsos.has(n.id) ? " pulsa" : ""}${alvo.cap === n.id ? " recebe" : ""}`;
    if (!n.aberta) return `<div class="bloco cap${cls}" ${base}>${portas(n)}<span class="chapa">${ic(b.icone)}</span><div class="texto"><b>${esc(P.nome(n))}</b><div class="cap-metrica" data-metrica="${n.id}">${metrica(n)}</div>${saida(n)}<div class="linha-cap"><span data-selo="${n.id}">${selo(n)}</span><button class="abrir" data-abrir="${n.id}" data-dica="Abrir e mudar por dentro">${ic("ajustar")}Abrir</button></div></div></div>`;
    return `<div class="capsula${cls}" ${base}><header><span class="chapa">${ic(b.icone)}</span><b>${esc(P.nome(n))}</b><span data-selo="${n.id}">${selo(n)}</span><div class="cap-metrica" data-metrica="${n.id}">${metrica(n)}</div><span class="vao"></span>
      ${P.familia(n) === "slm" ? `<button class="mini" data-dentro="${n.id}">${ic("dentro")}Ver por dentro</button>` : ""}${ARQ.treinos.andamento(n.id) ? "" : `<button class="mini" data-treinar="${n.id}">${ic("tocar")}Treinar</button>`}<button class="mini so" data-arrumar="${n.id}" aria-label="Organizar as peças" data-dica="Organizar as peças">${ic("arrumar")}</button><button class="mini so" data-abrir="${n.id}" aria-label="Recolher" data-dica="Recolher">${ic("abre")}</button></header></div>${`<i class="porta-cap" style="left:${pos.x - 8}px;top:${pos.y + 19}px" data-entra="${n.id}"></i><i class="porta-cap sai" style="left:${pos.x + t.l - 8}px;top:${pos.y + 19}px" data-sai="${n.id}" data-dica="Arraste até o agente para ele usar este modelo"></i>`}`;
  }
  function comum(n, pos, t, usados, ruins) {
    const b = bloco(n), cls = `${n.pai ? " peca" : ""}${n.tipo === "agente" ? " agente" : ""}${P.sel === n.id ? " sel" : ""}${ruins.has(n.id) ? " erro" : ""}${pulsos.has(n.id) ? " pulsa" : ""}${usados && !usados.has(n.id) ? " solta" : ""}`;
    const sub = b.resumo ? b.resumo(n) : n.tipo === "agente" ? `${P.ligados(n.id).length} blocos ligados` : "";
    return `<div class="bloco${cls}" data-no="${n.id}" tabindex="0" role="group" aria-label="${esc(P.nome(n))}" style="--cor:${cor(n)};left:${pos.x}px;top:${pos.y}px;width:${t.l}px;height:${t.a}px" ${usados && !usados.has(n.id) ? 'data-dica="Fora do caminho: não faz parte do modelo"' : ""}>${portas(n)}<span class="chapa">${ic(b.icone)}</span><div class="texto"><b>${esc(P.nome(n))}</b>${sub ? `<small>${esc(sub)}</small>` : ""}${n.pai ? "" : saida(n)}</div></div>`;
  }
  C.desenhar = () => {
    const foco = document.activeElement?.dataset?.no;
    const caps = P.capsulas(), topo = P.nos.filter((n) => !n.pai), partes = [];
    const info = Object.fromEntries(caps.map((c) => [c.id, { usados: P.caminho(c.id), ruins: new Set(P.problemas(c.id).map((q) => q.no)) }])), nada = new Set();
    for (const n of topo) partes.push(P.familia(n) ? capsula(n, P.posicao(n), P.tamanho(n)) : comum(n, P.posicao(n), P.tamanho(n), null, nada));
    for (const n of P.nos) if (n.pai && P.no(n.pai).aberta) partes.push(comum(n, P.posicao(n), P.tamanho(n), info[n.pai].usados, info[n.pai].ruins));
    camada.innerHTML = partes.join("");
    tela.classList.toggle("vazia", !topo.length);
    fios();
    if (foco) $(`[data-no="${foco}"]`, camada)?.focus({ preventScroll: true });
  };
  C.atualizarEstado = (cap) => { const n = P.no(cap); if (!n) return; $$(`[data-selo="${cap}"]`, camada).forEach((e) => { e.innerHTML = selo(n); }); $$(`[data-metrica="${cap}"]`, camada).forEach((e) => { e.innerHTML = metrica(n); }); };
  C.pulsar = (id, liga = true) => { if (liga) pulsos.add(id); else pulsos.delete(id); C.desenhar(); };
  C.semPulso = () => { pulsos = new Set(); C.desenhar(); };

  /* Visão */
  function mover(suave) {
    palco.classList.toggle("suave", !!suave && !ARQ.semMovimento());
    palco.style.transform = `translate(${v.x}px,${v.y}px) scale(${v.z})`;
    tela.style.backgroundPosition = `${v.x}px ${v.y}px`; tela.style.backgroundSize = `${24 * v.z}px ${24 * v.z}px`;
    tela.classList.toggle("longe", v.z < 0.55);
    const z = $("#zoom-valor"); if (z) z.textContent = `${Math.round(v.z * 100)}%`;
  }
  C.enquadrar = (ids, suave = true) => {
    if (ids) ids = ids.filter(P.no);
    if (ids && !ids.length) ids = null;
    mexeu = false;
    const ns = ids ? ids.map(P.no) : P.nos.filter((n) => !n.pai), r = tela.getBoundingClientRect();
    if (!ns.length || !r.width) { Object.assign(v, { x: 60, y: 60, z: 1 }); mover(); return; }
    const cs = ns.map((n) => ({ ...P.posicao(n), ...P.tamanho(n) })), x0 = Math.min(...cs.map((c) => c.x)), y0 = Math.min(...cs.map((c) => c.y)), l = Math.max(...cs.map((c) => c.x + c.l)) - x0, a = Math.max(...cs.map((c) => c.y + c.a)) - y0;
    v.z = Math.max(0.3, Math.min(ids ? 1.25 : 1.05, (r.width - 56) / l, (r.height - 100) / a));
    v.x = (r.width - l * v.z) / 2 - x0 * v.z; v.y = 22 + (r.height - 84 - a * v.z) / 2 - y0 * v.z;
    mover(suave);
  };
  /* Move o mínimo para o bloco caber na tela, e nada se ele já couber. */
  C.mostrar = (id) => {
    const n = P.no(id), r = tela.getBoundingClientRect(), M = 26, FUNDO = 66;
    if (!n || !r.width) return;
    const p = P.posicao(n), t = P.tamanho(n), cabe = Math.min((r.width - 2 * M) / t.l, (r.height - M - FUNDO) / t.a), z = Math.max(0.3, Math.min(cabe, Math.max(v.z, n.aberta ? 0.9 : 0.6)));
    if (z !== v.z) { const cx0 = p.x + t.l / 2, cy0 = p.y + t.a / 2; v.x += cx0 * (v.z - z); v.y += cy0 * (v.z - z); v.z = z; }
    const x = v.x + p.x * z, y = v.y + p.y * z;
    v.x += Math.max(0, M - x) || Math.min(0, r.width - M - (x + t.l * z)); v.y += Math.max(0, M - y) || Math.min(0, r.height - FUNDO - (y + t.a * z));
    mover(true);
  };
  C.visao = () => ({ ...v });
  C.voltarA = (q) => { Object.assign(v, q); mover(true); };
  C.zoom = (f, px, py) => {
    const r = tela.getBoundingClientRect(), x = px === undefined ? r.width / 2 : px - r.left, y = py === undefined ? r.height / 2 : py - r.top, z = Math.max(0.25, Math.min(2.2, v.z * f));
    v.x = x - (x - v.x) * (z / v.z); v.y = y - (y - v.y) * (z / v.z); v.z = z; mexeu = true; mover();
  };
  const mundo = (e) => { const r = tela.getBoundingClientRect(); return { x: (e.clientX - r.left - v.x) / v.z, y: (e.clientY - r.top - v.y) / v.z }; };
  C.centro = () => { const r = tela.getBoundingClientRect(); return { x: (r.width / 2 - v.x) / v.z - 100, y: (r.height / 2 - v.y) / v.z - 40 }; };
  C.lugarLivre = () => { const t = P.nos.filter((n) => !n.pai); return t.length ? { x: Math.min(...t.map((n) => n.x)) + 300, y: Math.max(...t.map((n) => n.y + P.tamanho(n).a)) + 34 } : { x: 300, y: 60 }; };

  /* O que está sob o ponteiro ao soltar um bloco da lista */
  function sob(e, tipo) {
    const b = ARQ.blocos[tipo], m = mundo(e), r = {};
    if (!b.em) return r;
    const c = P.capsulas().find((q) => { const t = P.tamanho(q); return q.aberta && b.em.includes(P.familia(q)) && m.x > q.x && m.x < q.x + t.l && m.y > q.y && m.y < q.y + t.a; });
    if (!c) return r;
    r.cap = c.id;
    const el = document.elementsFromPoint(e.clientX, e.clientY).find((q) => q.dataset?.fio !== undefined);
    if (el) { const f = P.fios[el.dataset.fio]; if (f && P.no(f.de).pai === c.id && b.entra.includes(bloco(P.no(f.de)).sai) && bloco(P.no(f.para)).entra.includes(b.sai)) r.fio = Number(el.dataset.fio); }
    r.dx = Math.max(12, m.x - c.x - P.PECA.l / 2); r.dy = Math.max(58, m.y - c.y - P.PECA.a / 2);
    return r;
  }
  C.arrastarDaLista = (e, tipo) => {
    const x0 = e.clientX, y0 = e.clientY;
    let fantasma = null;
    const anda = (ev) => {
      if (!fantasma) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return; fantasma = document.createElement("div"); fantasma.className = "fantasma"; fantasma.style.setProperty("--cor", `var(--cat-${ARQ.blocos[tipo].cat})`); fantasma.innerHTML = `${ic(ARQ.blocos[tipo].icone)}${esc(ARQ.blocos[tipo].nome)}`; document.body.append(fantasma); }
      fantasma.style.left = `${ev.clientX + 8}px`; fantasma.style.top = `${ev.clientY + 8}px`;
      const n = sob(ev, tipo);
      if (n.cap !== alvo.cap || n.fio !== alvo.fio) { alvo = n; C.desenhar(); }
    };
    const solta = (ev) => {
      removeEventListener("pointermove", anda); removeEventListener("pointerup", solta); removeEventListener("pointercancel", solta);
      const s = sob(ev, tipo), dentro = document.elementFromPoint(ev.clientX, ev.clientY)?.closest("#tela");
      alvo = {};
      if (!fantasma) { ARQ.acrescentar(tipo); return; }
      fantasma.remove();
      if (!dentro || ev.type === "pointercancel") { C.desenhar(); return; }
      const m = mundo(ev);
      ARQ.acrescentar(tipo, s.cap ? { pai: s.cap, fio: s.fio === undefined ? null : P.fios[s.fio], livre: s.fio === undefined, dx: s.dx, dy: s.dy } : { x: m.x - 95, y: m.y - 30 });
    };
    addEventListener("pointermove", anda); addEventListener("pointerup", solta); addEventListener("pointercancel", solta);
  };

  function apertar(e) {
    if (e.button !== 0 || ocupado || e.target.closest("button")) return;
    const sai = e.target.closest("[data-sai]"), noEl = e.target.closest("[data-no]"), fioEl = e.target.closest("[data-fio]"), x0 = e.clientX, y0 = e.clientY;
    if (fioEl) { P.selFio = Number(fioEl.dataset.fio); P.sel = null; ARQ.mudouSelecao(); return; }
    let anda, solta, andou = false;
    if (sai) {
      const n = P.no(sai.dataset.sai);
      puxando = { de: cx(n).s, ate: cx(n).s };
      $$("[data-entra]", camada).forEach((p) => p.classList.toggle("ok", P.combina(n.id, p.dataset.entra)));
      tela.classList.add("ligando");
      anda = (ev) => { const m = mundo(ev); puxando.ate = [m.x, m.y]; fios(); };
      solta = (ev) => {
        puxando = null; tela.classList.remove("ligando");
        const a = document.elementsFromPoint(ev.clientX, ev.clientY).map((q) => q.closest?.("[data-entra],[data-no]")).find((q) => q && (q.dataset.entra || q.dataset.no) !== n.id);
        const para = a && (a.dataset.entra || a.dataset.no);
        if (para) ARQ.ligar(n.id, para); else C.desenhar();
      };
    } else if (noEl) {
      const n = P.no(noEl.dataset.no), ix = n.x, iy = n.y;
      anda = (ev) => {
        if (!andou) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 4) return; andou = true; P.guardar(); }
        n.x = ix + (ev.clientX - x0) / v.z; n.y = iy + (ev.clientY - y0) / v.z;
        if (n.pai) { n.x = Math.max(12, n.x); n.y = Math.max(58, n.y); }
        C.desenhar();
      };
      solta = () => { if (!andou) { P.sel = n.id; P.selFio = null; ARQ.mudouSelecao(); } else { n.x = Math.round(n.x); n.y = Math.round(n.y); C.desenhar(); ARQ.topo(); } };
    } else {
      const ix = v.x, iy = v.y;
      tela.classList.add("arrastando");
      anda = (ev) => { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) > 3) andou = true; v.x = ix + ev.clientX - x0; v.y = iy + ev.clientY - y0; mexeu = true; mover(); };
      solta = () => { tela.classList.remove("arrastando"); if (!andou) { P.sel = null; P.selFio = null; ARQ.mudouSelecao(); } };
    }
    ocupado = true;
    const fim = (ev) => { ocupado = false; removeEventListener("pointermove", anda); removeEventListener("pointerup", fim); removeEventListener("pointercancel", fim); solta(ev); };
    addEventListener("pointermove", anda); addEventListener("pointerup", fim); addEventListener("pointercancel", fim);
  }
  C.montar = (el) => {
    el.innerHTML = `<div id="tela" class="tela"><div class="palco"><svg class="fios fora" aria-hidden="true"></svg><svg class="fios dentro" aria-hidden="true"></svg><div class="camada"></div></div><div class="convite"><h2>Canvas vazio</h2><p>Arraste um bloco da esquerda ou comece pelo fluxo de exemplo.</p><button class="botao principal" data-exemplo>Abrir o exemplo</button></div></div>`;
    tela = $("#tela", el); palco = $(".palco", tela); camada = $(".camada", palco);
    tela.addEventListener("pointerdown", apertar);
    tela.addEventListener("wheel", (e) => { e.preventDefault(); C.zoom(e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX, e.clientY); }, { passive: false });
    tela.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      const d = b.dataset;
      if (d.abrir) ARQ.alternar(d.abrir); else if (d.treinar) ARQ.treinar(d.treinar); else if (d.dentro) ARQ.dentro.abrir(d.dentro); else if (d.arrumar) { P.guardar(); P.arrumar(d.arrumar); C.desenhar(); } else if (d.exemplo !== undefined) ARQ.recomecar();
    });
    tela.addEventListener("dblclick", (e) => { if (e.target.closest("button,.porta,.porta-cap")) return; const n = e.target.closest("[data-no]"); if (n && P.familia(P.no(n.dataset.no))) ARQ.alternar(n.dataset.no); });
    tela.addEventListener("keydown", (e) => {
      const el2 = e.target.closest("[data-no]");
      if (!el2 || e.target !== el2) return;
      const n = P.no(el2.dataset.no), q = e.shiftKey ? 40 : 10, d = { ArrowLeft: [-q, 0], ArrowRight: [q, 0], ArrowUp: [0, -q], ArrowDown: [0, q] }[e.key];
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (P.sel === n.id && P.familia(n)) ARQ.alternar(n.id); else { P.sel = n.id; P.selFio = null; ARQ.mudouSelecao(); } } else if (d) { e.preventDefault(); if (!e.repeat) P.guardar(); n.x += d[0]; n.y += d[1]; C.desenhar(); }
    });
    let largura = 0, altura = 0, janela = innerWidth;
    new ResizeObserver(([r]) => { const { width: l, height: a } = r.contentRect; if (largura && (Math.abs(l - largura) > 4 || Math.abs(a - altura) > 4)) { if (!largura || (!mexeu && innerWidth !== janela)) C.enquadrar(null, false); janela = innerWidth; } largura = l; altura = a; }).observe(tela);
  };
})();
