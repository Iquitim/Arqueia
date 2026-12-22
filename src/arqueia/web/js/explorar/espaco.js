/* O espaço vetorial: cada token é um ponto, e quem o modelo usa de modo parecido fica perto. Dá para ver antes e depois do treino. Desenhado aqui mesmo, sem biblioteca. */
import { $, $$, esc, ic, num, pct, semAcento, semMovimento } from "../base.js";
import { mostraPedaco } from "../graficos.js";

const nomeLiso = (t) => (t === " " ? "␣" : t === "\n" ? "fim da linha" : t === "\ufffd" ? "desconhecido" : t);
const RITMO = 0.16, LENTO = 0.045;  // quanto cada ponto anda por quadro
const duas = (v) => v.toFixed(2).replace(".", ",").replace("-", "−");
const limitar = (v, a, b) => Math.max(a, Math.min(b, v));
const GUIA = {
  dicionario: "Cada ponto é um token. O lugar dele vem do embedding, o vetor de números que o modelo aprendeu. Tokens que ele usa de modo parecido ficam próximos.",
  antes: "Os mesmos tokens antes do treino. Os vetores acabaram de ser sorteados, então quem está perto de quem é acaso.",
  frase: "Os tokens da sua frase, depois de cada peça do modelo. Suba a altura e veja cada um mudar de lugar conforme reúne contexto.",
};

export async function montar(s, pedido) {
  const e = (s.esp ||= { modo: "dicionario", plano: false, giro: [0.55, 0.32], zoom: 1, desvio: [0, 0], altura: 0, busca: "", foco: null, tempo: "depois", ritmo: RITMO });
  e.pedido = pedido; e.vez = (e.vez || 0) + 1; e.gira = !e.mexeu && !semMovimento();
  s.el.innerHTML = `<div class="ex-espaco"><section class="esp-centro"><div class="esp-barra"><div class="segmento" role="group" aria-label="O que mostrar"><button data-modo="dicionario">Vocabulário</button><button data-modo="frase">${s.midia ? "Um exemplo" : "A frase"}</button></div><div class="segmento" role="group" aria-label="Quando" data-tempos><button data-tempo="antes">Antes do treino</button><button data-tempo="depois">Depois</button></div><span class="esp-busca"><input type="search" placeholder="Procurar um token" aria-label="Procurar um token" autocomplete="off"><div class="esp-achados oculto" role="listbox"></div></span><span class="vao"></span><div class="segmento" role="group" aria-label="Vista"><button data-plano="0">3D</button><button data-plano="1">Plano</button></div><button class="icone" data-giro aria-label="Girar sozinho" data-dica="Girar sozinho">${ic("girar")}</button><button class="icone" data-mais aria-label="Aproximar" data-dica="Aproximar">${ic("mais")}</button><button class="icone" data-menos aria-label="Afastar" data-dica="Afastar">${ic("menos")}</button><button class="icone" data-centro aria-label="Voltar à vista inicial" data-dica="Voltar à vista inicial">${ic("ajustar")}</button></div>
    <div class="esp-frase"></div><div class="esp-tela"><canvas tabindex="0" role="img"></canvas><p class="esp-ajuda sec">Arraste para girar, use a roda para aproximar e clique em um ponto.</p></div><div class="esp-altura"></div></section><aside class="esp-lado" aria-live="polite"></aside></div>`;
  e.cv = $("canvas", s.el); e.dica = $(".esp-ajuda", s.el);
  ligar(s, e);
  new ResizeObserver(() => sujar(s)).observe(e.cv);
  await carregar(s);
}
/* O modo só muda quando os dados dele chegam, porque o desenho pode estar girando enquanto isso. */
async function carregar(s, modo = s.esp.modo) {
  const e = s.esp, vez = ++e.vez;
  if (!e.mapa) { e.mapa = await s.pede("espaco"); if (!e.mapa || !s.vivo) return; e.nomes = e.mapa.nomes.map(nomeLiso); }
  if (modo === "frase") {
    const p = e.pedido(s), x = { ...p, fora: [...s.fora] };
    if (!s.midia && !p.texto.trim()) x.texto = "Era";
    const [f, o] = await Promise.all([s.pede("frase", x), s.pede("olhar", x)]);
    if (!f || !s.vivo || vez !== e.vez) return;
    e.frase = f; e.olhar = o; e.altura = limitar(e.altura, 0, f.alturas.length - 1); e.pos = limitar(e.pos ?? f.ids.length - 1, 0, f.ids.length - 1);
  } else if (!e.perto) { await escolher(s, e.mapa.comeco, false); if (!s.vivo) return; }
  if (vez !== e.vez || s.aba !== "espaco") return;
  e.modo = modo; e.sobre = null; tudo(s);
}
async function escolher(s, i, pinta = true) {
  const e = s.esp, r = await s.pede("perto", { pos: i });
  if (!r || !s.vivo) return;
  e.perto = r; e.foco = i;
  if (pinta) { lado(s); sujar(s); }
}

/* ---------------------------------------------------------------- pontos de agora */
function cena(s) {
  const e = s.esp;
  if (e.modo === "frase") { const f = e.frase, a = f.alturas[e.altura]; const n = medida(f.alturas.flatMap((q) => q.pontos)); return { pts: n(a.pontos), nomes: f.pedacos.map(nomeLiso), ids: f.ids, alturas: f.alturas.map((q) => n(q.pontos)) }; }
  const l = e.tempo === "antes" ? e.mapa.inicio : e.mapa.pontos; return { pts: medida(l)(l), nomes: e.nomes, ids: null };
}
const raio = (l) => { const r = l.map((p) => Math.hypot(...p)).sort((a, b) => a - b); return r[Math.floor((r.length - 1) * 0.985)] || 1; };
/* Põe os pontos em um tamanho que cabe na tela, seja qual for o deles. */
const medida = (todos) => { const r = raio(todos); return (l) => l.map((p) => p.map((v) => v / r)); };
const vizinhos = (e) => (e.tempo === "antes" ? e.perto?.antes : e.perto);
function tudo(s) {
  const e = s.esp, c = cena(s);
  e.alvo = c.pts; if (e.agora?.length !== c.pts.length || e.modoDe !== e.modo) { e.agora = c.pts.map((p) => [...p]); e.modoDe = e.modo; }
  e.c = c;
  $$("[data-modo]", s.el).forEach((b) => b.setAttribute("aria-pressed", b.dataset.modo === e.modo));
  $$("[data-tempo]", s.el).forEach((b) => b.setAttribute("aria-pressed", b.dataset.tempo === e.tempo));
  for (const q of [".esp-busca", "[data-tempos]"]) $(q, s.el).classList.toggle("oculto", e.modo === "frase");
  marcar(s); barraFrase(s); altura(s); lado(s); sujar(s);
}
function marcar(s) { const e = s.esp; $$("[data-plano]", s.el).forEach((b) => b.setAttribute("aria-pressed", (b.dataset.plano === "1") === e.plano)); $("[data-giro]", s.el).setAttribute("aria-pressed", !!e.gira); $("[data-giro]", s.el).disabled = e.plano; }

/* ---------------------------------------------------------------- desenhar */
const estilo = () => { const c = getComputedStyle(document.documentElement), v = (k) => c.getPropertyValue(`--${k}`).trim(); return { texto: v("texto"), leve: v("texto-2"), painel: v("painel"), fundo: v("fundo"), borda: v("borda-forte"), um: v("serie-1"), dois: v("serie-2"), acao: v("acao") }; };
function sujar(s) { const e = s.esp; if (e.pedida) return; e.pedida = true; requestAnimationFrame((t) => { e.pedida = false; quadro(s, t); }); }
function quadro(s, t) {
  const e = s.esp;
  if (!s.vivo || s.aba !== "espaco" || !e.cv?.isConnected || !e.agora || !e.c) return;
  let segue = false;
  const rapido = semMovimento();
  e.agora.forEach((p, i) => { for (let k = 0; k < 3; k++) { const d = e.alvo[i][k] - p[k]; if (Math.abs(d) > 1e-3 && !rapido) { p[k] += d * e.ritmo; segue = true; } else p[k] = e.alvo[i][k]; } });
  if (!segue) e.ritmo = RITMO;
  const chato = e.plano ? 1 : 0; e.chato ??= chato;
  if (Math.abs(chato - e.chato) > 0.004 && !rapido) { e.chato += (chato - e.chato) * 0.16; segue = true; } else e.chato = chato;
  if (e.gira && !e.plano && !e.pega) { e.giro[0] += Math.min(50, t - (e.antes || t)) * 0.00016; segue = true; }
  e.antes = segue ? t : 0;
  pintar(e);
  if (segue) sujar(s);
}
function projetar(e, L, H) {
  const [a, b] = e.giro.map((q) => q * (1 - e.chato)), ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), k = Math.min(L, H) * 0.42 * e.zoom, cx = L / 2 + e.desvio[0], cy = H / 2 + e.desvio[1];
  return ([x, y, z]) => { const x1 = x * ca + z * sa, z1 = z * ca - x * sa, y1 = y * cb - z1 * sb, z2 = z1 * cb + y * sb, f = 1 / (1 - limitar(z2, -2, 2) * 0.24 * (1 - e.chato)); return [cx + x1 * k * f, cy - y1 * k * f, z2 * (1 - e.chato), f]; };
}
function pintar(e) {
  const cv = e.cv, L = cv.clientWidth, H = cv.clientHeight, d = devicePixelRatio || 1;
  if (!L || !H) return;
  if (cv.width !== Math.round(L * d) || cv.height !== Math.round(H * d)) { cv.width = Math.round(L * d); cv.height = Math.round(H * d); }
  const g = cv.getContext("2d"), q = estilo(), pj = projetar(e, L, H), frase = e.modo === "frase";
  g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, L, H);
  /* Os três eixos dão a noção de giro. Eles não têm nome: são só as direções em que os pontos mais se espalham. */
  g.lineWidth = 1; g.strokeStyle = q.borda; g.globalAlpha = 0.35;
  for (let k = 0; k < (e.chato > 0.99 ? 2 : 3); k++) { const p = [0, 0, 0], r = [0, 0, 0]; p[k] = 1; r[k] = -1; const a = pj(p), b = pj(r); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
  const ps = (e.tela = e.agora.map(pj)), viz = new Set(frase ? [] : vizinhos(e)?.vizinhos.map((v) => v[0])), eu = frase ? e.pos : e.foco, perto = ps[eu];
  g.globalAlpha = 1;
  if (!frase && perto) { g.strokeStyle = q.acao; for (const [j, , c] of vizinhos(e).vizinhos) if (ps[j]) { g.globalAlpha = 0.2 + 0.6 * Math.max(0, c); g.lineWidth = 1 + 2 * Math.max(0, c); g.beginPath(); g.moveTo(perto[0], perto[1]); g.lineTo(ps[j][0], ps[j][1]); g.stroke(); } }
  /* O rastro mostra por onde o token escolhido passou, da primeira peça até esta altura. */
  if (frase && eu !== null) { g.strokeStyle = q.acao; g.lineWidth = 2; g.globalAlpha = 0.6; g.setLineDash([5, 4]); g.beginPath(); e.c.alturas.slice(0, e.altura + 1).forEach((a, i) => { const p = i === e.altura ? perto : pj(a[eu]); if (i) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); }); g.stroke(); g.setLineDash([]); }
  const ordem = ps.map((_, i) => i).sort((a, b) => ps[a][2] - ps[b][2]), base = frase ? 7 : ps.length > 600 ? 3.2 : ps.length > 60 ? 4.5 : 8;
  for (const i of ordem) {
    const [x, y, z, f] = ps[i], m = i === eu, v = viz.has(i), h = i === e.sobre, cor = e.cor?.(frase ? e.c.ids[i] : i), r = (m ? base + 3.5 : v || h ? base + 1.5 : base) * f;
    if (x < -20 || y < -20 || x > L + 20 || y > H + 20) continue;
    g.globalAlpha = m || v || h || frase || cor ? 1 : limitar(0.5 + z * 0.35, 0.18, 0.9);
    g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = cor || (m ? q.acao : v ? q.dois : q.um); g.fill();
    g.lineWidth = m ? 2.5 : 1.5; g.strokeStyle = cor ? (m ? q.acao : q.borda) : q.fundo; if (m || v || h || frase || cor) g.stroke();
  }
  letreiros(e, g, q, L, H, ps, viz, eu, base);
  cv.setAttribute("aria-label", frase ? `${ps.length} tokens da frase no espaço` : `${ps.length} tokens do vocabulário no espaço. Escolhido: ${e.c.nomes[eu] ?? "nenhum"}`);
}
/* Só entram os nomes que cabem sem encostar nos outros. Os mais importantes escolhem primeiro. */
function letreiros(e, g, q, L, H, ps, viz, eu, base) {
  const nomes = e.c.nomes, usados = [], fila = [...new Set([e.sobre, eu, ...viz, ...nomes.keys()].filter((i) => i !== null && i !== undefined && ps[i]))].slice(0, 400), max = Math.max(26, (L * H) / 9500);
  g.textBaseline = "middle";
  for (const i of fila) {
    const [x, y, z, f] = ps[i], forte = i === eu || i === e.sobre || viz.has(i), t = nomes[i];
    if (usados.length > max && !forte) break;
    if (!t || x < 0 || y < 0 || x > L || y > H || (!forte && e.modo !== "frase" && z < -0.35)) continue;
    g.font = `${i === eu ? 650 : 450} ${i === eu ? 14 : 12.5}px "Segoe UI Variable Text","Segoe UI",sans-serif`;
    const w = g.measureText(t).width, r = (base + 4) * f, cx = x + r + w > L ? x - r - w : x + r, cx2 = [cx - 2, y - 8, cx + w + 2, y + 8];
    if (i !== e.sobre && usados.some((u) => u[0] < cx2[2] && u[2] > cx2[0] && u[1] < cx2[3] && u[3] > cx2[1])) continue;
    usados.push(cx2);
    g.globalAlpha = 1; g.lineWidth = 4; g.lineJoin = "round"; g.strokeStyle = q.fundo; g.strokeText(t, cx, y); g.fillStyle = forte || e.modo === "frase" ? q.texto : q.leve; g.fillText(t, cx, y);
  }
  g.globalAlpha = 1;
}

/* ---------------------------------------------------------------- mexer */
function ligar(s, e) {
  const cv = e.cv, mexeu = () => { e.mexeu = true; if (e.gira) { e.gira = false; marcar(s); } e.dica.classList.add("some"); };
  const achar = (ev) => { if (!e.tela) return null; const r = cv.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top; let m = null, d = 18; e.tela.forEach((p, i) => { const k = Math.hypot(p[0] - x, p[1] - y) - p[2] * 2; if (k < d) { d = k; m = i; } }); return m; };
  e.cor = s.hexa ? (i) => s.hexa[i] : null;
  cv.onpointerdown = (ev) => {
    if (ev.button !== 0) return;
    cv.setPointerCapture(ev.pointerId);
    e.pega = { x: ev.clientX, y: ev.clientY, giro: [...e.giro], desvio: [...e.desvio], andou: false };
  };
  cv.onpointermove = (ev) => {
    const p = e.pega;
    if (!p) { const i = achar(ev); if (i !== e.sobre) { e.sobre = i; cv.style.cursor = i === null ? "grab" : "pointer"; sujar(s); } return; }
    const dx = ev.clientX - p.x, dy = ev.clientY - p.y;
    if (!p.andou && Math.hypot(dx, dy) < 4) return;
    if (!p.andou) { p.andou = true; mexeu(); cv.style.cursor = "grabbing"; }
    if (e.plano || ev.shiftKey) e.desvio = [p.desvio[0] + dx, p.desvio[1] + dy]; else e.giro = [p.giro[0] + dx * 0.008, limitar(p.giro[1] + dy * 0.008, -1.5, 1.5)];
    sujar(s);
  };
  cv.onpointerup = (ev) => { const p = e.pega; e.pega = null; cv.style.cursor = "grab"; if (p && !p.andou) { const i = achar(ev); if (i !== null) { mexeu(); por(s, i); } } sujar(s); };
  cv.onpointercancel = () => { e.pega = null; };
  cv.onpointerleave = () => { if (e.sobre !== null) { e.sobre = null; sujar(s); } };
  const zoom = (f, px, py) => { const z = limitar(e.zoom * f, 0.5, 12), k = z / e.zoom, L = cv.clientWidth / 2, H = cv.clientHeight / 2, x = (px ?? L) - L, y = (py ?? H) - H; e.desvio = [x - (x - e.desvio[0]) * k, y - (y - e.desvio[1]) * k]; e.zoom = z; mexeu(); sujar(s); };
  cv.addEventListener("wheel", (ev) => { ev.preventDefault(); const r = cv.getBoundingClientRect(); zoom(ev.deltaY < 0 ? 1.15 : 1 / 1.15, ev.clientX - r.left, ev.clientY - r.top); }, { passive: false });
  cv.onkeydown = (ev) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
    if (d) { mexeu(); if (e.plano) e.desvio = [e.desvio[0] - d[0] * 30, e.desvio[1] - d[1] * 30]; else e.giro = [e.giro[0] + d[0] * 0.12, limitar(e.giro[1] + d[1] * 0.12, -1.5, 1.5)]; } else if (ev.key === "+" || ev.key === "=") zoom(1.2); else if (ev.key === "-") zoom(1 / 1.2); else return;
    ev.preventDefault(); ev.stopPropagation(); sujar(s);
  };
  const q = (a, f) => { $(a, s.el).onclick = f; };
  $$("[data-modo]", s.el).forEach((b) => { b.onclick = () => { clearInterval(e.sobe); carregar(s, b.dataset.modo); }; });
  $$("[data-tempo]", s.el).forEach((b) => { b.onclick = () => { if (e.tempo === b.dataset.tempo) return; e.tempo = b.dataset.tempo; e.ritmo = LENTO; tudo(s); }; });
  $$("[data-plano]", s.el).forEach((b) => { b.onclick = () => { e.plano = b.dataset.plano === "1"; if (e.plano) mexeu(); marcar(s); sujar(s); }; });
  q("[data-giro]", () => { e.gira = !e.gira; e.mexeu = true; marcar(s); sujar(s); });
  q("[data-mais]", () => zoom(1.3)); q("[data-menos]", () => zoom(1 / 1.3));
  q("[data-centro]", () => { Object.assign(e, { zoom: 1, desvio: [0, 0], giro: [0.55, 0.32] }); sujar(s); });
  const busca = $(".esp-busca input", s.el), achados = $(".esp-achados", s.el);
  const lista = () => { const b = semAcento(busca.value.trim()); if (!b) { achados.classList.add("oculto"); return []; } const l = e.nomes.map((n, i) => [semAcento(n), i]).filter(([n]) => n.includes(b)).sort((x, y) => (y[0] === b) - (x[0] === b) || y[0].startsWith(b) - x[0].startsWith(b)).slice(0, 8); achados.innerHTML = l.map(([, i]) => `<button role="option" data-i="${i}">${esc(e.nomes[i])}</button>`).join("") || '<p class="sec">O modelo não conhece este token.</p>'; achados.classList.remove("oculto"); $$("[data-i]", achados).forEach((b2) => { b2.onclick = () => pega(Number(b2.dataset.i)); }); return l; };
  const pega = (i) => { achados.classList.add("oculto"); busca.value = ""; mexeu(); por(s, i, true); };
  busca.oninput = lista; busca.onkeydown = (ev) => { if (ev.key === "Enter") { const l = lista(); if (l.length) pega(l[0][1]); } else if (ev.key === "Escape") { ev.stopPropagation(); busca.value = ""; achados.classList.add("oculto"); busca.blur(); } };
  busca.onblur = () => setTimeout(() => achados.classList.add("oculto"), 180);
}
/* ``traz``: leva a vista até o ponto, para quem o achou pela busca ou pela lista. */
async function por(s, i, traz = false) {
  const e = s.esp;
  if (e.modo === "frase") { e.pos = i; barraFrase(s); lado(s); sujar(s); return; }
  await escolher(s, i);
  const p = e.tela?.[i];
  if (traz && p) { const L = e.cv.clientWidth, H = e.cv.clientHeight; if (p[0] < 60 || p[1] < 40 || p[0] > L - 60 || p[1] > H - 40) { e.desvio = [e.desvio[0] + L / 2 - p[0], e.desvio[1] + H / 2 - p[1]]; sujar(s); } }
}

/* ---------------------------------------------------------------- ao redor */
const mostra = (s, id, nome) => (s.hexa && id < s.hexa.length ? `<i class="tok-cor" style="background:${s.hexa[id]}"></i>` : mostraPedaco(nome));
function barraFrase(s) {
  const e = s.esp, c = $(".esp-frase", s.el);
  if (e.modo !== "frase") { c.innerHTML = ""; return; }
  c.innerHTML = `<div class="ex-pedacos">${e.frase.ids.map((id, i) => `<button data-p="${i}" aria-pressed="${i === e.pos}">${mostra(s, id, e.frase.pedacos[i])}</button>`).join("")}</div>`;
  $$("[data-p]", c).forEach((b) => { b.onclick = () => por(s, Number(b.dataset.p)); });
}
function altura(s) {
  const e = s.esp, c = $(".esp-altura", s.el);
  if (e.modo !== "frase") { c.innerHTML = ""; return; }
  const a = e.frase.alturas;
  c.innerHTML = `<button class="botao" data-subir>${ic("tocar")}Subir</button><label for="esp-a">Depois de <b></b></label><input type="range" id="esp-a" min="0" max="${a.length - 1}" value="${e.altura}">`;
  const i = $("input", c), por2 = (k) => { e.altura = k; i.value = k; $("b", c).textContent = s.nomes[a[k].id]; e.c = cena(s); e.alvo = e.c.pts; lado(s); sujar(s); };
  i.oninput = () => { clearInterval(e.sobe); por2(Number(i.value)); };
  $("[data-subir]", c).onclick = () => { clearInterval(e.sobe); por2(0); e.sobe = setInterval(() => { if (!s.vivo || !i.isConnected || e.altura >= a.length - 1) { clearInterval(e.sobe); return; } por2(e.altura + 1); }, 1300); };
  $("b", c).textContent = s.nomes[a[e.altura].id];
}
function lado(s) {
  const e = s.esp, c = $(".esp-lado", s.el), frase = e.modo === "frase", antes = !frase && e.tempo === "antes", v = (frase ? e.frase.variacao : antes ? e.mapa.variacao_inicio : e.mapa.variacao).slice(0, e.plano ? 2 : 3).reduce((a, b) => a + b, 0), d = e.mapa.d;
  let meio;
  if (frase) {
    const a = e.frase.alturas[e.altura], [j, q] = a.parecidos[e.pos], p = e.olhar?.faixas.find((f) => f.id === a.id)?.palpites[e.pos], eu = mostra(s, e.frase.ids[e.pos], e.frase.pedacos[e.pos]);
    meio = `<h3>“${eu}”, depois de ${esc(s.nomes[a.id])}</h3>${e.frase.ids.length > 1 ? `<p>Na frase, o token mais próximo dele agora é “${mostra(s, e.frase.ids[j], e.frase.pedacos[j])}”, com similaridade de <b>${num(q)}</b>.</p>` : ""}${p ? `<div class="ex-antes"><span><small>Se parasse aqui, diria</small><b>${mostraPedaco(p[0])}</b> ${pct(p[1])}</span></div>` : ""}<p class="sec">A linha tracejada é o caminho dele até aqui.</p>`;
  } else {
    const p = e.perto, a = vizinhos(e), cresceu = e.mapa.tamanho[1] / (e.mapa.tamanho[0] || 1), l = (x) => x.map(([i, n, k]) => `<button class="esp-viz" data-i="${i}"><span>${mostra(s, i, n)}</span><i class="medidor"><i style="width:${Math.max(2, 100 * Math.max(0, k))}%"></i></i><em>${duas(k)}</em><em>${duas(1 - k)}</em></button>`).join(""), cab = '<div class="esp-viz esp-cab"><span>Token</span><i></i><em>Simil.</em><em>Dist.</em></div>', tres = (x) => x.slice(0, 3).map(([i, n]) => `“${mostra(s, i, n)}”`).join(", ");
    meio = p ? `<h3>Tokens mais próximos de “${mostra(s, p.i, p.nome)}”</h3><div>${cab}${l(a.vizinhos)}</div><div class="explica"><p>${antes ? `<b>Aqui a vizinhança é acaso.</b> Depois do treino, os mais próximos passam a ser ${tres(p.vizinhos)}.` : `<b>O treino reorganizou o espaço.</b> Antes dele, os mais próximos eram ${tres(p.antes.vizinhos)}, por acaso.`}</p><p class="sec">A vista se ajusta à nuvem: com o treino, os vetores ficaram ${num(cresceu, 1)} vezes o tamanho que tinham. A animação liga o começo ao fim, e não mostra o caminho passo a passo.</p></div><h3>Os mais distantes</h3><div>${cab}${l(a.longe)}</div><p class="sec"><b>Similaridade de cosseno:</b> 1 é a mesma direção, 0 é sem relação, e abaixo de 0, direções opostas. <b>Distância</b> é 1 menos a similaridade. A conta usa as ${d} dimensões do embedding.</p>` : "";
  }
  c.innerHTML = `<p>${GUIA[antes ? "antes" : e.modo]}</p>${meio}<div class="nota-aviso"><b>Isto é uma sombra.</b> O espaço vetorial tem ${d} dimensões, e a tela mostra ${e.plano ? "duas" : "três"} direções, que guardam <b>${pct(v)}</b> da variação. Dois pontos podem parecer juntos aqui e estar longe de verdade. Por isso, a similaridade usa todas.</div>${!frase && e.mapa.total > e.mapa.pontos.length ? `<p class="sec">Aparecem os ${num(e.mapa.pontos.length, 0)} tokens mais usados, de ${num(e.mapa.total, 0)}.</p>` : ""}`;
  $$("[data-i]", c).forEach((b) => { b.onclick = () => { if (Number(b.dataset.i) < e.mapa.pontos.length) por(s, Number(b.dataset.i), true); }; });
}
export const repintar = (s) => { if (s.esp?.c) { lado(s); sujar(s); } };
