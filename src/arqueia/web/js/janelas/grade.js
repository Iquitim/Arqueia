/* Tabelas e séries por inteiro. Só as linhas e colunas à vista são desenhadas, então um milhão de linhas rola igual a dez. */
import { $, api, esc, ic, num, plural, recado, tentar } from "../base.js";
import { menu } from "../paineis.js";
import { historia } from "./historia.js";

const A = 30, CAB = 46, NUM = 62, PAG = 200, TETO = 8e6, TIPO = { numero: "número", tipo: "texto", data: "data" };
const mostra = (v) => (v === null || v === undefined ? "" : typeof v === "number" ? String(v).replace(".", ",") : String(v));
const lim = (v, a, b) => Math.max(a, Math.min(b, v));

export async function montar(j) {
  const g = { cols: [], tot: 0, todas: 0, pags: new Map(), pede: new Map(), ordem: null, busca: "", cel: new Map(), apaga: new Set(), novas: 0, topo: 0, escala: 1, sel: { r: 0, c: 0 }, anc: { r: 0, c: 0 }, vez: 0, conta: 0 };
  const h = historia(() => { pintar(); j.mudou(); }), el = j.corpo;
  el.classList.add("gr");
  el.innerHTML = `<div class="gr-barra"><input type="search" placeholder="Procurar em todas as linhas" aria-label="Procurar em todas as linhas"><span class="gr-ordem"></span><span class="vao"></span><button class="botao mini-b" data-linha>${ic("mais")}Linha</button><button class="botao mini-b" data-coluna>${ic("mais")}Coluna</button><button class="botao mini-b" data-apaga>${ic("lixo")}<span>Excluir linha</span></button></div><div class="gr-caixa" tabindex="0" role="grid" aria-label="Dados"><div class="gr-alto"><div class="gr-fixo"><div class="gr-cab"></div><div class="gr-janela"><div class="gr-linhas"></div></div></div></div></div><div class="gr-base"><p class="gr-pe" role="status"></p><small class="gr-dica">Dois cliques em uma célula, ou comece a digitar, para editar</small></div>`;
  const cx = $(".gr-caixa", el), alto = $(".gr-alto", el), fixo = $(".gr-fixo", el), cab = $(".gr-cab", el), corpo = $(".gr-linhas", el), pe = $(".gr-pe", el), busca = $(".gr-barra input", el);
  let ed = null;

  /* ------------------------------------------------------------ ler por páginas */
  const pedir = (p) => {
    if (g.pags.has(p)) return Promise.resolve();
    if (g.pede.has(p)) return g.pede.get(p);
    const vez = g.vez, q = new URLSearchParams({ ini: p * PAG, n: PAG, ordem: g.ordem?.nome || "", desce: !!g.ordem?.desce, busca: g.busca });
    const t = api(`${j.raiz()}/linhas?${q}`).then((r) => {
      if (vez !== g.vez) return;
      g.pags.set(p, r); if (g.pags.size > 60) g.pags.delete(g.pags.keys().next().value);
      if (r.total !== g.tot || r.todas !== g.todas) { g.tot = r.total; g.todas = r.todas; }
      g.nomes = r.nomes; g.tipos = r.tipos;
    }).finally(() => { if (vez === g.vez) g.pede.delete(p); });
    g.pede.set(p, t);
    return t;
  };
  const refazer = async () => { g.vez++; g.pags.clear(); g.pede.clear(); await pedir(0); irA(0); };
  const total = () => g.tot + (g.busca ? 0 : g.novas);
  /* A linha da tela → a linha guardada. As novas vêm depois de todas. */
  const linhaEm = (r) => { if (r >= g.tot) return { i: g.todas + r - g.tot, v: null }; const p = g.pags.get(Math.floor(r / PAG)); return p ? { i: p.quais[r % PAG], v: p.linhas[r % PAG] } : null; };
  const valor = (l, c) => { const k = `${l.i}|${c.k}`; return g.cel.has(k) ? g.cel.get(k) : l.v && c.de !== null ? l.v[c.pos] : null; };

  /* ------------------------------------------------------------ desenhar */
  const largura = () => NUM + g.cols.reduce((a, c) => a + c.l, 0);
  /* Só mexe na página quando algo mudou: refazer as células no meio de um clique faria o navegador perder o clique. */
  const posto = new Map(), trocar = (onde, html) => { if (posto.get(onde) !== html) { posto.set(onde, html); onde.innerHTML = html; } };
  let pedida = false;
  function pintar() { if (!pedida) { pedida = true; requestAnimationFrame(() => { pedida = false; desenhar(); }); } }
  function desenhar() {
    const H = cx.clientHeight, L = cx.clientWidth, n = total(), W = largura();
    if (!H || !el.isConnected) return;
    const ve = H - CAB, inteiro = n * A + 8, real = Math.min(inteiro, TETO);
    g.escala = real > ve ? (inteiro - ve) / (real - ve) : 1;
    alto.style.height = `${Math.max(H, real + CAB)}px`; alto.style.width = `${Math.max(L, W)}px`; fixo.style.height = `${H}px`;
    g.topo = lim(g.topo, 0, Math.max(0, inteiro - ve));
    const i0 = Math.floor(g.topo / A), i1 = Math.min(n, Math.ceil((g.topo + ve) / A)), x0 = cx.scrollLeft;
    let c0 = 0, antes = 0; while (c0 < g.cols.length - 1 && antes + g.cols[c0].l < x0) antes += g.cols[c0++].l;
    let c1 = c0, soma = antes; while (c1 < g.cols.length && soma < x0 + L) soma += g.cols[c1++].l;
    const vao = `<i style="width:${antes}px"></i>`, [r0, r1] = [g.sel.r, g.anc.r].sort((a, b) => a - b), [k0, k1] = [g.sel.c, g.anc.c].sort((a, b) => a - b);
    trocar(cab, `<b class="gr-n"></b>${vao}${g.cols.slice(c0, c1).map((c, i) => `<button class="gr-t" tabindex="-1" data-col="${c0 + i}" style="width:${c.l}px" data-dica="${esc(c.nome)}"><span><b>${esc(c.nome)}</b><small>${TIPO[c.tipo]}${g.ordem?.nome === c.de && c.de !== null ? (g.ordem.desce ? " ↓" : " ↑") : ""}</small></span>${ic("desce")}<i class="gr-puxa" data-puxa="${c0 + i}"></i></button>`).join("")}`);
    const falta = new Set(); let html = "";
    for (let r = i0; r < i1; r++) {
      const l = linhaEm(r);
      if (!l) { falta.add(Math.floor(r / PAG)); html += `<div class="gr-l espera"><b class="gr-n">…</b></div>`; continue; }
      const morta = g.apaga.has(l.i), nova = l.i >= g.todas;
      html += `<div class="gr-l${morta ? " morta" : ""}${nova ? " nova" : ""}" role="row"><b class="gr-n${r >= r0 && r <= r1 ? " eu" : ""}" data-num="${r}">${nova ? "nova" : num(l.i + 1, 0)}</b>${vao}${g.cols.slice(c0, c1).map((c, i) => { const k = c0 + i, v = valor(l, c), dentro = r >= r0 && r <= r1 && k >= k0 && k <= k1; return `<span role="gridcell" data-r="${r}" data-c="${k}" class="${c.tipo === "numero" ? "num" : ""}${dentro ? " dentro" : ""}${r === g.sel.r && k === g.sel.c ? " eu" : ""}${g.cel.has(`${l.i}|${c.k}`) ? " mudou" : ""}" style="width:${c.l}px">${esc(mostra(v))}</span>`; }).join("")}</div>`;
    }
    corpo.style.transform = `translateY(${-(g.topo - i0 * A)}px)`;
    trocar(corpo, html || `<p class="sec gr-nada">${g.busca ? "Nada encontrado." : "Sem linhas."}</p>`);
    for (const p of falta) pedir(p).then(pintar).catch((e) => { pe.textContent = e.message; });
    rodape();
  }
  function rodape() {
    const l = linhaEm(g.sel.r), c = g.cols[g.sel.c], q = Math.abs(g.sel.r - g.anc.r) + 1, k = Math.abs(g.sel.c - g.anc.c) + 1;
    pe.textContent = !c || !l || !total() ? "" : q * k > 1 ? `${plural(q, "linha", "linhas")} e ${plural(k, "coluna", "colunas")} escolhidas` : `${l.i >= g.todas ? "Linha nova" : `Linha ${num(l.i + 1, 0)}`}, ${c.nome}: ${mostra(valor(l, c)) || "vazio"}`;
    const mortas = l && g.apaga.has(l.i); $("[data-apaga] span", el).textContent = mortas ? "Trazer de volta" : q > 1 ? `Excluir ${num(q, 0)} linhas` : "Excluir linha";
    $(".gr-ordem", el).innerHTML = g.ordem ? `<button class="selo">Por ${esc(g.ordem.nome)} ${g.ordem.desce ? "↓" : "↑"} ${ic("fechar")}</button>` : "";
    const o = $(".gr-ordem button", el); if (o) o.onclick = () => ordenar(null);
  }
  function irA(topo) { g.topo = topo; desenhar(); cx.scrollTop = g.topo / g.escala; g.posto = cx.scrollTop; }
  cx.onscroll = () => { if (Math.abs(cx.scrollTop - (g.posto ?? -9)) > 1) { g.topo = cx.scrollTop * g.escala; g.posto = cx.scrollTop; } if (ed && !ed.fecha) largar(); pintar(); };
  /* Em tabelas enormes, um pixel da barra vale muitas linhas. A roda continua andando poucas por vez. */
  cx.addEventListener("wheel", (e) => { if (g.escala > 1 && !e.shiftKey && !e.ctrlKey && e.deltaY) { e.preventDefault(); irA(g.topo + e.deltaY); } }, { passive: false });
  const olho = new ResizeObserver(pintar); olho.observe(cx);

  /* ------------------------------------------------------------ escolher */
  function escolher(r, c, estende = false) {
    const n = total(); if (!n) return;
    g.sel = { r: lim(r, 0, n - 1), c: lim(c, 0, g.cols.length - 1) }; if (!estende) g.anc = { ...g.sel };
    const ve = cx.clientHeight - CAB, y = g.sel.r * A, x = g.cols.slice(0, g.sel.c).reduce((a, q) => a + q.l, 0), l = g.cols[g.sel.c].l, L = cx.clientWidth - NUM;
    if (x < cx.scrollLeft) cx.scrollLeft = x; else if (x + l > cx.scrollLeft + L) cx.scrollLeft = Math.min(x, x + l - L);
    if (y < g.topo) irA(y); else if (y + A > g.topo + ve) irA(y + A - ve); else pintar();
  }
  cx.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    const puxa = e.target.closest("[data-puxa]"), cel = e.target.closest("[data-r]"), nu = e.target.closest("[data-num]");
    if (puxa) { const c = g.cols[puxa.dataset.puxa], x = e.clientX, l = c.l; seguir((ev) => { c.l = lim(l + ev.clientX - x, 50, 900); pintar(); }); e.preventDefault(); return; }
    if (e.target.closest(".gr-edita")) return;
    if (!cel && !nu) return;
    const r = Number(cel ? cel.dataset.r : nu.dataset.num);
    if (nu) { g.sel = { r, c: 0 }; g.anc = { r: e.shiftKey ? g.anc.r : r, c: g.cols.length - 1 }; pintar(); } else escolher(r, Number(cel.dataset.c), e.shiftKey);
    seguir((ev) => { if (ed) return; const q = document.elementFromPoint(ev.clientX, ev.clientY)?.closest?.("[data-r],[data-num]"); if (q && cx.contains(q)) { const r2 = Number(q.dataset.r ?? q.dataset.num); g.sel = nu ? { r: r2, c: 0 } : { r: r2, c: Number(q.dataset.c ?? 0) }; pintar(); } });
  });
  function seguir(f) { const fim = () => { removeEventListener("pointermove", f); removeEventListener("pointerup", fim); removeEventListener("pointercancel", fim); }; addEventListener("pointermove", f); addEventListener("pointerup", fim); addEventListener("pointercancel", fim); }
  /* O segundo aperto já abre a edição. O "dblclick" do navegador falha quando a mão treme e a célula é redesenhada. */
  cx.addEventListener("mousedown", (e) => {
    if (e.button !== 0 || !e.target.closest("[data-r],[data-num]")) return;
    e.preventDefault(); cx.focus({ preventScroll: true });
    if (e.detail === 2 && !e.shiftKey && e.target.closest("[data-r]")) largar().then(() => editar());
  });
  cab.addEventListener("click", (e) => { const b = e.target.closest("[data-col]"); if (b && !e.target.closest("[data-puxa]")) menuColuna(Number(b.dataset.col), b); });

  /* ------------------------------------------------------------ editar células */
  const conferir = (vs) => api(`${j.raiz()}/conferir`, { corpo: { valores: vs, textos: j.tipo === "textos" } });
  /* ``ps``: [linha guardada, coluna, valor novo]. */
  function por(ps) {
    const antes = ps.map(([i, c]) => { const k = `${i}|${c.k}`; return [k, g.cel.has(k), g.cel.get(k)]; });
    h.fazer(() => ps.forEach(([i, c, v]) => g.cel.set(`${i}|${c.k}`, v)), () => antes.forEach(([k, tinha, v]) => { if (tinha) g.cel.set(k, v); else g.cel.delete(k); }));
  }
  function campo(x, y, w, a, v) {
    const i = document.createElement("input"), e = document.createElement("p");
    i.type = "text"; i.className = "gr-edita"; i.value = v; e.className = "gr-erro oculto"; e.setAttribute("role", "alert");
    Object.assign(i.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${a}px` }); Object.assign(e.style, { left: `${x}px`, top: `${y + a + 4}px` });
    fixo.append(i, e); i.focus({ preventScroll: true });
    return { i, e };
  }
  const erro = (t) => { ed.e.textContent = t; ed.e.classList.remove("oculto"); ed.i.setAttribute("aria-invalid", "true"); };
  function tirar() { const q = ed; ed = null; if (q) { q.fecha = true; q.i.remove(); q.e.remove(); } }
  function editar(comeco = null) {
    if (ed) return;
    const { r, c } = g.sel, l = linhaEm(r), col = g.cols[c];
    if (!l || !col) return;
    if (g.apaga.has(l.i)) { recado("Esta linha será excluída. Traga de volta antes de editar."); return; }
    const x = NUM + g.cols.slice(0, c).reduce((a, q) => a + q.l, 0), v = mostra(valor(l, col)), q = campo(x, CAB + r * A - g.topo, Math.max(col.l, 130), A, comeco ?? v);
    if (comeco === null) q.i.select();
    ed = { ...q, antes: v, l, col };
    q.i.onkeydown = async (e) => {
      if (e.key === "Escape") { e.preventDefault(); tirar(); cx.focus(); } else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); const d = e.shiftKey ? -1 : 1; if (await aceitar()) { cx.focus(); if (e.key === "Enter") escolher(r + d, c); else escolher(r, c + d); } }
      if (!e.ctrlKey || e.key.toLowerCase() !== "s") e.stopPropagation();
    };
    q.i.oninput = () => { q.e.classList.add("oculto"); q.i.removeAttribute("aria-invalid"); };
    q.i.onblur = () => { if (ed?.i === q.i && !ed.vai) largar(); };
  }
  async function aceitar() {
    const q = ed; if (!q) return true;
    if (q.nome) return aceitarNome(q);
    if (q.vai) return q.vai;
    if (q.i.value === q.antes) { tirar(); return true; }
    q.vai = tentar(() => conferir([[q.i.value, q.col.tipo]]));
    const r = await q.vai; q.vai = null;
    if (ed !== q) return true;
    if (!r) return false;
    if (r[0][1]) { erro(r[0][1]); q.i.focus(); return false; }
    tirar(); if (r[0][0] !== valor(q.l, q.col)) por([[q.l.i, q.col, r[0][0]]]);
    return true;
  }
  /* Saiu clicando em outro lugar: o que serve fica, e o que não serve volta ao que era, com o motivo. */
  async function largar() { const q = ed; if (!q) return; const ok = await aceitar(); if (!ok && ed === q) { const t = q.e.textContent; tirar(); recado(`${t} A célula ficou como estava.`); } }

  /* ------------------------------------------------------------ copiar, colar e limpar */
  const caixa = () => ({ r0: Math.min(g.sel.r, g.anc.r), r1: Math.max(g.sel.r, g.anc.r), c0: Math.min(g.sel.c, g.anc.c), c1: Math.max(g.sel.c, g.anc.c) });
  const chegar = async (r0, r1) => { for (let p = Math.floor(r0 / PAG); p <= Math.floor(Math.min(r1, g.tot - 1) / PAG); p++) await pedir(p); };
  const MUITO = 40 * PAG;
  function trecho(q) { const out = []; for (let r = q.r0; r <= q.r1; r++) { const l = linhaEm(r); if (!l) return null; out.push(g.cols.slice(q.c0, q.c1 + 1).map((c) => mostra(valor(l, c)).replace(/[\t\n]/g, " ")).join("\t")); } return out.join("\n"); }
  cx.addEventListener("copy", (e) => {
    if (ed) return;
    const q = caixa(); e.preventDefault();
    if (q.r1 - q.r0 >= MUITO) { recado(`Dá para copiar até ${num(MUITO, 0)} linhas por vez.`); return; }
    const t = trecho(q); if (t !== null) e.clipboardData.setData("text/plain", t); else tentar(async () => { await chegar(q.r0, q.r1); await navigator.clipboard.writeText(trecho(q)); });
  });
  cx.addEventListener("paste", (e) => {
    if (ed) return;
    e.preventDefault();
    const m = e.clipboardData.getData("text/plain").replace(/\r\n?/g, "\n").replace(/\n$/, "").split("\n").map((l) => l.split("\t"));
    tentar(() => colar(m));
  });
  async function colar(m) {
    const q = caixa(), um = m.length === 1 && m[0].length === 1, L = um ? q.r1 - q.r0 + 1 : m.length, C = um ? q.c1 - q.c0 + 1 : Math.max(...m.map((l) => l.length));
    if (L > MUITO || L * C > 2e5) { recado(`É muita coisa para colar de uma vez. O limite é de ${num(MUITO, 0)} linhas.`); return; }
    if (q.c0 + C > g.cols.length) { recado(`Faltam colunas: o que você copiou tem ${plural(C, "coluna", "colunas")}, e daqui até o fim cabem ${g.cols.length - q.c0}.`); return; }
    const sobra = q.r0 + L - total();
    if (sobra > 0 && g.busca) { recado("Com a busca ligada, só dá para colar sobre as linhas que aparecem."); return; }
    await chegar(q.r0, Math.min(q.r0 + L, g.tot) - 1);
    const alvo = [];
    for (let i = 0; i < L; i++) for (let k = 0; k < C; k++) { const t = um ? m[0][0] : m[i][k]; if (t === undefined) continue; const r = q.r0 + i, l = r < total() ? linhaEm(r) : { i: g.todas + r - g.tot }; alvo.push([l.i, g.cols[q.c0 + k], t, i]); }
    const r = await conferir(alvo.map(([, c, t]) => [t, c.tipo])), ruim = r.findIndex((x) => x[1]);
    if (ruim >= 0) { recado(`Nada foi colado. Linha ${alvo[ruim][3] + 1} do que você copiou, coluna ${alvo[ruim][1].nome}: ${r[ruim][1]}`); return; }
    const ps = alvo.map(([i, c], k) => [i, c, r[k][0]]), antes = ps.map(([i, c]) => { const k = `${i}|${c.k}`; return [k, g.cel.has(k), g.cel.get(k)]; }), mais = Math.max(0, sobra);
    h.fazer(() => { g.novas += mais; ps.forEach(([i, c, v]) => g.cel.set(`${i}|${c.k}`, v)); }, () => { antes.forEach(([k, t, v]) => { if (t) g.cel.set(k, v); else g.cel.delete(k); }); g.novas -= mais; });
    g.anc = { r: q.r0, c: q.c0 }; g.sel = { r: q.r0 + L - 1, c: q.c0 + C - 1 }; pintar();
  }
  async function limpar() {
    const q = caixa();
    if ((q.r1 - q.r0 + 1) * (q.c1 - q.c0 + 1) > 2e5 || q.r1 - q.r0 >= MUITO) { recado("É muita coisa para limpar de uma vez. Escolha menos linhas."); return; }
    await chegar(q.r0, q.r1);
    const ps = []; for (let r = q.r0; r <= q.r1; r++) { const l = linhaEm(r); if (l && !g.apaga.has(l.i)) for (let c = q.c0; c <= q.c1; c++) if (mostra(valor(l, g.cols[c])) !== "") ps.push([l.i, g.cols[c], null]); }
    if (ps.length) por(ps);
  }

  /* ------------------------------------------------------------ linhas e colunas */
  async function apagar() {
    const q = caixa(); if (!total()) return;
    if (q.r1 - q.r0 >= MUITO) { recado(`Dá para excluir até ${num(MUITO, 0)} linhas por vez.`); return; }
    await chegar(q.r0, q.r1);
    const eu = linhaEm(g.sel.r), volta = g.apaga.has(eu.i), is = [];
    for (let r = q.r0; r <= q.r1; r++) { const l = linhaEm(r); if (l && g.apaga.has(l.i) === volta) is.push(l.i); }
    const poe = () => is.forEach((i) => g.apaga.add(i)), tira = () => is.forEach((i) => g.apaga.delete(i));
    if (volta) h.fazer(tira, poe); else h.fazer(poe, tira);
  }
  async function novaLinha() {
    await largar();
    if (g.busca) { busca.value = ""; g.busca = ""; await refazer(); }
    h.fazer(() => { g.novas++; }, () => { g.novas--; });
    escolher(total() - 1, 0); cx.focus();
  }
  const mudarCols = (f) => { const a = g.cols, b = a.map((c) => ({ ...c })); const r = f(b) || b; h.fazer(() => { g.cols = r; }, () => { g.cols = a; }); };
  function novaColuna(depois = g.cols.length - 1, tipo = "tipo") {
    let n = 1; while (g.cols.some((c) => c.nome === `coluna nova${n > 1 ? ` ${n}` : ""}`)) n++;
    mudarCols((l) => { l.splice(depois + 1, 0, { k: `n${++g.conta}`, de: null, pos: -1, nome: `coluna nova${n > 1 ? ` ${n}` : ""}`, tipo, l: 140 }); });
    escolher(g.sel.r, depois + 1); desenhar(); renomear(depois + 1);
  }
  function renomear(c) {
    tirar();
    const col = g.cols[c], x = NUM + g.cols.slice(0, c).reduce((a, q) => a + q.l, 0), q = campo(x, 0, Math.max(col.l, 150), CAB, col.nome);
    q.i.select(); q.i.setAttribute("aria-label", "Nome da coluna"); ed = { ...q, nome: true, c, antes: col.nome };
    q.i.onkeydown = async (e) => { if (e.key === "Escape") { e.preventDefault(); tirar(); cx.focus(); } else if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); if (await aceitar()) cx.focus(); } e.stopPropagation(); };
    q.i.oninput = () => q.e.classList.add("oculto"); q.i.onblur = () => { if (ed?.i === q.i) largar(); };
  }
  function aceitarNome(q) {
    const v = q.i.value.replace(/\s+/g, " ").trim().slice(0, 80);
    if (v === q.antes) { tirar(); return true; }
    if (!v) { erro("A coluna precisa de um nome."); return false; }
    if (g.cols.some((c, i) => i !== q.c && c.nome === v)) { erro("Já há uma coluna com este nome."); return false; }
    tirar(); mudarCols((l) => { l[q.c].nome = v; }); return true;
  }
  async function trocarTipo(c, tipo) {
    if (g.cols[c].tipo === tipo) return;
    const col = g.cols[c], meus = [...g.cel].filter(([k]) => k.endsWith(`|${col.k}`)), r = meus.length ? await conferir(meus.map(([, v]) => [mostra(v), tipo])) : [], ruim = r.find((x) => x[1]);
    if (ruim) { recado(ruim[1]); return; }
    /* O motor confere a coluna inteira antes de a tela mudar. */
    const corpo = m.corpo(); corpo.colunas[c].tipo = tipo; corpo.celulas = corpo.celulas.filter(([, k]) => k !== c);
    corpo.celulas.push(...meus.map(([k], i) => [Number(k.split("|")[0]), c, r[i][0]]));
    if (!(await tentar(() => api(`${j.raiz()}/salvar?tipo=${j.tipo}&so_conferir=true`, { corpo })))) return;
    const a = g.cols, b = a.map((q, i) => (i === c ? { ...q, tipo } : { ...q }));
    h.fazer(() => { g.cols = b; meus.forEach(([k], i) => g.cel.set(k, r[i][0])); }, () => { g.cols = a; meus.forEach(([k, v]) => g.cel.set(k, v)); });
  }
  async function ordenar(o) { await largar(); g.ordem = o; await tentar(refazer); g.sel = { r: 0, c: g.sel.c }; g.anc = { ...g.sel }; pintar(); }
  function menuColuna(c, b) {
    const col = g.cols[c], velha = col.de !== null;
    menu(b, [
      { nome: "Do menor para o maior", ic: "abre", fora: !velha, marca: g.ordem?.nome === col.de && velha && !g.ordem.desce, faz: () => ordenar({ nome: col.de, desce: false }) }, { nome: "Do maior para o menor", ic: "desce", fora: !velha, marca: g.ordem?.nome === col.de && velha && g.ordem.desce, faz: () => ordenar({ nome: col.de, desce: true }) }, null,
      { nome: "Mudar o nome", ic: "ajuste", faz: () => renomear(c) }, ...Object.entries(TIPO).map(([t, n]) => ({ nome: `Tratar como ${n}`, ic: { numero: "conta", tipo: "texto", data: "ciclo" }[t], marca: col.tipo === t, faz: () => tentar(() => trocarTipo(c, t)) })), null,
      { nome: "Nova coluna depois desta", ic: "mais", faz: () => novaColuna(c) }, { nome: "Excluir coluna", ic: "lixo", perigo: true, fora: g.cols.length < 2, faz: () => { mudarCols((l) => { l.splice(c, 1); }); escolher(g.sel.r, Math.min(c, g.cols.length - 1)); } },
    ]);
  }

  /* ------------------------------------------------------------ teclado e barra */
  cx.addEventListener("keydown", (e) => {
    if (ed || e.target !== cx) return;
    const { r, c } = g.sel, pg = Math.max(1, Math.floor((cx.clientHeight - CAB) / A) - 1), k = e.key;
    const vai = { ArrowUp: [r - 1, c], ArrowDown: [r + 1, c], ArrowLeft: [r, c - 1], ArrowRight: [r, c + 1], PageUp: [r - pg, c], PageDown: [r + pg, c], Home: [e.ctrlKey ? 0 : r, 0], End: [e.ctrlKey ? total() - 1 : r, g.cols.length - 1] }[k];
    if (vai) { e.preventDefault(); escolher(...vai, e.shiftKey); } else if (k === "Tab") { const q = c + (e.shiftKey ? -1 : 1); if (q >= 0 && q < g.cols.length) { e.preventDefault(); escolher(r, q); } } else if (k === "Enter" || k === "F2") { e.preventDefault(); editar(); } else if (k === "Delete" || k === "Backspace") { e.preventDefault(); tentar(limpar); } else if (e.ctrlKey && k.toLowerCase() === "a") { e.preventDefault(); g.anc = { r: 0, c: 0 }; g.sel = { r: total() - 1, c: g.cols.length - 1 }; pintar(); } else if (e.ctrlKey && k.toLowerCase() === "f") { e.preventDefault(); busca.focus(); busca.select(); } else if (k.length === 1 && !e.ctrlKey && !e.altKey) { e.preventDefault(); editar(k); }
  });
  let t; busca.oninput = () => { clearTimeout(t); t = setTimeout(() => tentar(async () => { g.busca = busca.value.trim(); await refazer(); g.sel = { r: 0, c: 0 }; g.anc = { r: 0, c: 0 }; j.mudou(); }), 220); };
  busca.onkeydown = (e) => { if (e.key === "Escape" && busca.value) { e.preventDefault(); busca.value = ""; busca.oninput(); } else if (e.key === "Enter" || e.key === "ArrowDown") { e.preventDefault(); cx.focus(); } };
  const q = (s, f) => { $(s, el).onclick = () => tentar(f); };
  q("[data-linha]", novaLinha); q("[data-coluna]", () => novaColuna()); q("[data-apaga]", async () => { await apagar(); cx.focus(); });

  /* ------------------------------------------------------------ começo */
  if (j.antes?.busca) { g.busca = j.antes.busca; busca.value = g.busca; }
  await pedir(0);
  if (j.antes?.ordem && g.nomes.includes(j.antes.ordem.nome)) { g.ordem = j.antes.ordem; g.vez++; g.pags.clear(); g.pede.clear(); await pedir(0); }
  const am = g.pags.get(0).linhas.slice(0, 80);
  g.cols = g.nomes.map((nome, pos) => ({ k: `c${pos}`, de: nome, pos, nome, tipo: g.tipos[nome], l: j.antes?.larguras?.[nome] || lim(Math.max(nome.length * 7.6 + 44, ...am.map((l) => mostra(l[pos]).length * 7.4 + 24)), 84, 320) }));
  const colunasMudaram = () => g.cols.length !== g.nomes.length || g.cols.some((c, i) => c.pos !== i || c.nome !== c.de || c.tipo !== g.tipos[c.de]);
  const m = {
    ...h,
    sujo: () => g.cel.size > 0 || g.apaga.size > 0 || g.novas > 0 || colunasMudaram(),
    resumo: () => { const n = g.todas + g.novas - g.apaga.size; return `${g.busca ? `${num(g.tot, 0)} de ` : ""}${plural(n, "linha", "linhas")}, ${plural(g.cols.length, "coluna", "colunas")}`; },
    assentar: aceitar,
    corpo: () => { const pos = Object.fromEntries(g.cols.map((c, i) => [c.k, i])); return { colunas: g.cols.map(({ de, nome, tipo }) => ({ de, nome, tipo })), celulas: [...g.cel].map(([k, v]) => { const [i, c] = k.split("|"); return [Number(i), pos[c], v]; }).filter((x) => x[1] !== undefined), apagar: [...g.apaga], novas: g.novas }; },
    trocas: () => Object.fromEntries(g.cols.filter((c) => c.de !== null && c.de !== c.nome).map((c) => [c.de, c.nome])),
    lembranca: () => ({ topo: g.topo, busca: g.busca, ordem: g.ordem, sel: g.sel, larguras: Object.fromEntries(g.cols.map((c) => [c.nome, c.l])) }),
    pronto: () => { desenhar(); if (j.antes) { irA(j.antes.topo); g.sel = { r: lim(j.antes.sel.r, 0, Math.max(0, total() - 1)), c: lim(j.antes.sel.c, 0, g.cols.length - 1) }; g.anc = { ...g.sel }; pintar(); } if (!el.closest(".janela").contains(document.activeElement) || document.activeElement === el.closest(".janela")) cx.focus({ preventScroll: true }); },
    limpar: () => { g.cel.clear(); g.apaga.clear(); g.novas = 0; h.limpar(); g.cols = []; g.nomes = []; },
    fechar: () => { olho.disconnect(); g.vez++; },
  };
  const lem = m.lembranca; let guardada = null; const limpa = m.limpar; m.limpar = () => { guardada = lem(); limpa(); }; m.lembranca = () => guardada || lem();
  return m;
}
