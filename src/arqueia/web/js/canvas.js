/* Canvas único: blocos, cápsulas que se abrem, ligações, arraste e zoom. */
import { $, $$, duracao, esc, ic, avisar, num, semMovimento } from "./base.js";
import { cat, P } from "./projeto.js";
import { S, atual, selo, treinando } from "./estado.js";
import { E } from "./preferencias.js";
import { caminho, rotear } from "./fios.js";
import { FORMAS, rotulo } from "./equipe/forma.js";
import { corre, trabalha } from "./equipe/vivo.js";

const v = { x: 40, y: 40, z: 1 };
let tela, palco, camada, ocupado = false, mexeu = false, olhando = null, puxando = null, levando = null, alvo = {};
export const C = {};
/* As ações vêm de quem junta tudo, para o canvas não conhecer as outras partes. */
export const A = {};
const bloco = (n) => P.bloco(n), cx = (n) => { const p = P.posicao(n), t = P.tamanho(n), y = P.familia(n) && n.aberta ? 27 : t.a / 2; return { e: [p.x, p.y + y], s: [p.x + t.l, p.y + y] }; };

/* Fios */
function curva([x1, y1], [x2, y2]) {
  if (x2 > x1 + 8) { const m = Math.max(12, Math.min(90, (x2 - x1) / 2)); return `M${x1} ${y1}C${x1 + m} ${y1} ${x2 - m} ${y2} ${x2} ${y2}`; }
  const m = Math.abs(y2 - y1) > 50 ? (y1 + y2) / 2 : Math.max(y1, y2) + 56, s = m > y1 ? 1 : -1, t = y2 > m ? 1 : -1, r = Math.min(11, Math.abs(m - y1) / 2, Math.abs(y2 - m) / 2);
  return `M${x1} ${y1}h4q${r} 0 ${r} ${s * r}V${m - s * r}q0 ${s * r} ${-r} ${s * r}H${x2 - 4}q${-r} 0 ${-r} ${t * r}V${y2 - t * r}q0 ${t * r} ${r} ${t * r}H${x2}`;
}
/* Os fios retos de um lugar: o canvas, ou o interior de uma cápsula, medido a partir do canto dela.
   Durante um arraste, os fios do bloco na mão ficam curvos, e os outros não saem do lugar. */
function retos(pai) {
  const c = pai && P.no(pai), dx = c ? c.x : 0, dy = c ? c.y : 0, meus = P.nos.filter((n) => (n.pai || null) === pai), ids = new Set(meus.map((n) => n.id)), xy = ([x, y]) => ({ x: Math.round(x - dx), y: Math.round(y - dy) });
  const fs = P.fios.filter((f) => ids.has(f.de) && ids.has(f.para)).map((f) => ({ k: `${f.de}>${f.para}`, porta: f.de, a: xy(cx(P.no(f.de)).s), b: xy(cx(P.no(f.para)).e) }));
  const bs = meus.map((n) => { const p = P.posicao(n), t = P.tamanho(n), [x, y] = [Math.round(p.x - dx), Math.round(p.y - dy)]; return { x1: x, y1: y, x2: x + t.l, y2: y + t.a }; }), r = rotear(pai || "", fs, bs, !levando || !ids.has(levando));
  return (f) => { const pts = r[`${f.de}>${f.para}`]; return pts && levando !== f.de && levando !== f.para ? caminho(pts, dx, dy) : null; };
}
const cor = (n) => `var(--cat-${bloco(n).cat})`;
function fios() {
  /* Fios de fora passam por trás das cápsulas; os de dentro, por cima. */
  const linhas = { fora: "", dentro: "" };
  const lugares = {}, reto2 = (f, pai) => (E.fios === "retos" ? (lugares[pai || ""] ||= retos(pai || null))(f) : null);
  P.fios.forEach((f, i) => {
    const a = P.no(f.de), b = P.no(f.para);
    if (!a || !b || (a.pai && !P.no(a.pai).aberta)) return;
    const d = reto2(f, a.pai) || curva(cx(a).s, cx(b).e), dentro = !!a.pai, viva = S.executando?.has(f.para) || treinando(dentro ? a.pai : f.para) || corre(f), diz = rotulo(f), nucleo = P.familia(b) === "agente" && P.nucleo(b.id) === a;
    linhas[dentro ? "dentro" : "fora"] += `<path class="fio-alvo" data-fio="${i}" d="${d}"/><path class="fio${P.selFio === i ? " sel" : ""}${viva ? " viva" : ""}${nucleo ? " nucleo" : ""}${alvo.fio === i ? " recebe" : ""}" style="--cor:${cor(a)}" d="${d}"/>${diz ? `<text class="fio-diz">${esc(diz)}</text>` : ""}`;
  });
  /* A entrada e a saída da cápsula aparecem ligadas às peças das pontas. */
  const reto = ([x1, y1], x2) => `<path class="fio borda" d="M${x1} ${y1}H${x2}"/>`;
  const bordas = P.capsulas().filter((c) => c.aberta).map((c) => {
    const f = cat.familias[P.familia(c)], fs = P.filhos(c.id), a = fs.find((n) => n.tipo === f.primeira), z = fs.find((n) => n.tipo === f.ultima);
    return (a ? reto(cx(a).e, cx(c).e[0]) : "") + (z ? reto(cx(z).s, cx(c).s[0]) : "");
  }).join("");
  $(".fios.fora", palco).innerHTML = linhas.fora;
  $(".fios.dentro", palco).innerHTML = bordas + linhas.dentro + (puxando ? `<path class="fio puxando" d="${curva(puxando.de, puxando.ate)}"/>` : "");
  escreverNosFios();
}
/* A relação fica escrita no meio do fio. Se outra já estiver ali, ela anda pelo fio até um ponto livre. */
function escreverNosFios() {
  const postos = [];
  $$(".fio-diz", palco).forEach((t) => {
    const c = t.previousElementSibling, total = c.getTotalLength(), l = t.getComputedTextLength();
    const em = (q) => { const m = c.getPointAtLength(total * q), n = c.getPointAtLength(total * q + 2), desce = Math.abs(n.y - m.y) > Math.abs(n.x - m.x), x = desce ? m.x - 8 - l / 2 : m.x, y = desce ? m.y + 4 : m.y - 7; return { x, y, x1: x - l / 2 - 3, x2: x + l / 2 + 3, y1: y - 11, y2: y + 4 }; };
    const livre = (r) => !postos.some((o) => r.x1 < o.x2 && r.x2 > o.x1 && r.y1 < o.y2 && r.y2 > o.y1), r = [0.5, 0.6, 0.7, 0.4, 0.8, 0.3].map(em).find(livre) || em(0.5);
    postos.push(r); t.setAttribute("x", r.x); t.setAttribute("y", r.y);
  });
}

/* Blocos */
const portas = (n) => { const b = bloco(n); return (b.entra.length ? `<i class="porta entra" data-entra="${n.id}"></i>` : "") + (b.sai ? `<i class="porta sai" data-sai="${n.id}" data-dica="Arraste até outro bloco para ligar"></i>` : ""); };
const lixeira = (n) => `<button class="lixeira" tabindex="-1" data-apagar="${n.id}" aria-label="Excluir ${esc(P.nomeDe(n))}" data-dica="Excluir (Delete)">${ic("lixo")}</button>`;
function metrica(c) {
  const s = S.sit[c.id], t = S.treinos[c.id] || s?.treino, f = P.familia(c);
  if (f === "equipe") { const n = P.membros(c.id).length; return `<small>${FORMAS[c.params.forma]}, ${n ? `${n} ${n === 1 ? "agente" : "agentes"}` : "ligue agentes a ela"}</small>`; }
  if (f === "agente") { const n = P.ligados(c.id).length, q = P.nucleo(c.id); return `<small>${q ? `Núcleo: ${esc(P.nomeDe(q))}` : n ? "Sem núcleo: só regras, sem IA" : "nada ligado ainda"}</small>`; }
  if (treinando(c.id)) return `<div class="progresso"><i style="width:${(100 * (t.passo || 0)) / Math.max(1, t.total)}%"></i></div>`;
  const a = atual(c.id);
  return `<small>${a?.leitura ? a.leitura.placar : s?.erro ? esc(s.erro) : "ainda não aprendeu"}</small>`;
}
const seloDe = (c) => { const [k, t] = selo(c.id); return `<span class="selo ${k}">${t}</span>`; };
/* O resultado aparece no próprio bloco. */
function saida(n) {
  if (P.familia(n)) return "";
  const r = S.saidas[n.id], decide = P.comSaida(n);
  if (S.executando?.has(n.id) && decide) return `<div class="saida espera">Calculando…</div>`;
  if (!r) { const vazio = "arquivo" in n.params && !n.params.arquivo; return vazio ? `<div class="saida falta">${ic("subir")}<span>${n.tipo === "decisoes" ? "Faltam os exemplos" : "Escolher arquivo"}</span></div>` : decide ? `<div class="saida espera">Execute para ver</div>` : ""; }
  if (!decide && !r.falta) return `<div class="saida leve"><span>${esc(r.linha)}</span></div>`;
  return `<div class="saida${r.falta ? " falta" : ""}${S.velho ? " velha" : ""}" ${r.falta ? `data-dica="${esc(r.falta)}"` : S.velho ? 'data-dica="Algo mudou. Execute de novo."' : `data-dica="${esc(r.linha)}"`}>${ic(r.falta ? "aviso" : "seta")}<span>${esc(r.falta || r.linha)}</span></div>`;
}
/* Tempo e tamanho, para quem pediu em Exibir. Fica abaixo do bloco, e não muda o lugar de nada. */
function etiqueta(n) {
  if (n.pai || (!E.tempos && !E.parametros)) return "";
  const ms = S.saidas[n.id]?.ms, m = P.familia(n) === "texto" && !treinando(n.id) ? atual(n.id)?.medidas : null, l = [];
  if (E.tempos && ms !== undefined && ms !== null) l.push(ms < 1 ? "menos de 1 ms" : ms < 1000 ? `${num(ms, 0)} ms` : `${num(ms / 1000, 1)} s`);
  if (E.tempos && m) l.push(`treino: ${duracao(m.segundos)}`);
  if (E.parametros && m) l.push(`${num(m.parametros, 0)} parâmetros`);
  return l.length ? `<small class="etiqueta">${l.join(" · ")}</small>` : "";
}
function capsula(n, pos, t) {
  const b = bloco(n), base = `data-no="${n.id}" tabindex="0" role="group" aria-label="${esc(P.nomeDe(n))}, ${b.nome}" style="--cor:${cor(n)};left:${pos.x}px;top:${pos.y}px;width:${t.l}px;height:${t.a}px"`;
  const cls = `${P.sel === n.id ? " sel" : ""}${selo(n.id)[1] === "! Ajustar" ? " erro" : ""}${S.executando?.has(n.id) || trabalha(n.id) ? " pulsa" : ""}${alvo.cap === n.id ? " recebe" : ""}`;
  if (!n.aberta) return `<div class="bloco cap${cls}" ${base}>${portas(n)}<span class="chapa">${ic(b.icone)}</span><div class="texto"><b>${esc(P.nomeDe(n))}</b><div class="cap-metrica" data-metrica="${n.id}">${metrica(n)}</div>${saida(n)}<div class="linha-cap"><span data-selo="${n.id}">${seloDe(n)}</span><span class="botoes-cap">${!P.conversa(n) && atual(n.id) ? `<button class="abrir so" data-explorar="${n.id}" aria-label="Explorar" data-dica="Ver como ele pensa">${ic("dentro")}</button>` : ""}<button class="abrir" data-abrir="${n.id}" data-dica="Abrir e mudar por dentro">${ic("ajustar")}Abrir</button></span></div></div>${etiqueta(n)}${lixeira(n)}</div>`;
  return `<div class="capsula${cls}" ${base}><header><span class="chapa">${ic(b.icone)}</span><b>${esc(P.nomeDe(n))}</b><span data-selo="${n.id}">${seloDe(n)}</span><div class="cap-metrica" data-metrica="${n.id}">${metrica(n)}</div><span class="vao"></span>
    ${P.conversa(n) ? "" : `${atual(n.id) ? `<button class="mini" data-explorar="${n.id}">${ic("dentro")}Explorar</button>` : ""}${treinando(n.id) || S.sit[n.id]?.salva ? "" : `<button class="mini" data-treinar="${n.id}">${ic(P.familia(n) === "texto" ? "tocar" : "certo")}${P.familia(n) === "texto" ? "Treinar" : "Salvar versão"}</button>`}`}<button class="mini so" data-arrumar="${n.id}" aria-label="Organizar as peças" data-dica="Organizar as peças">${ic("arrumar")}</button><button class="mini so" data-abrir="${n.id}" aria-label="Recolher" data-dica="Recolher">${ic("abre")}</button></header>${etiqueta(n)}${lixeira(n)}</div>${`<i class="porta-cap" style="left:${pos.x - 8}px;top:${pos.y + 19}px" data-entra="${n.id}"></i><i class="porta-cap sai" style="left:${pos.x + t.l - 8}px;top:${pos.y + 19}px" data-sai="${n.id}" data-dica="Arraste até um bloco para ele usar este modelo"></i>`}`;
}
function comum(n, pos, t, usados, ruins) {
  const b = bloco(n), cls = `${n.pai ? " peca" : ""}${""}${P.sel === n.id ? " sel" : ""}${ruins.has(n.id) ? " erro" : ""}${S.executando?.has(n.id) || trabalha(n.id) ? " pulsa" : ""}${usados && !usados.has(n.id) ? " solta" : ""}`;
  const sub = P.resumo(n), s1 = n.pai ? "" : saida(n);
  return `<div class="bloco${cls}" data-no="${n.id}" tabindex="0" role="group" aria-label="${esc(P.nomeDe(n))}" style="--cor:${cor(n)};left:${pos.x}px;top:${pos.y}px;width:${t.l}px;height:${t.a}px" ${usados && !usados.has(n.id) ? 'data-dica="Fora do caminho: não é usado aqui"' : ""}>${portas(n)}<span class="chapa">${ic(b.icone)}</span><div class="texto"><b>${esc(P.nomeDe(n))}</b>${sub && !(s1 && !P.comSaida(n)) ? `<small>${esc(sub)}</small>` : ""}${s1}</div>${"arquivo" in n.params && n.params.arquivo ? `<button class="mini so" data-dados="${n.id}" aria-label="Abrir dados" data-dica="Abrir dados: ver tudo e editar">${ic("planilha")}</button>` : ""}${etiqueta(n)}${lixeira(n)}</div>`;
}
C.desenhar = () => {
  const foco = document.activeElement?.dataset?.no;
  const caps = P.capsulas(), topo = P.nos.filter((n) => !n.pai), partes = [];
  const info = Object.fromEntries(caps.map((c) => [c.id, { usados: P.caminho(c.id), ruins: new Set((S.sit[c.id]?.problemas || []).map((q) => q.no)) }])), nada = new Set();
  for (const n of topo) partes.push(P.familia(n) ? capsula(n, P.posicao(n), P.tamanho(n)) : comum(n, P.posicao(n), P.tamanho(n), null, nada));
  for (const n of P.nos) if (n.pai && P.no(n.pai).aberta) partes.push(comum(n, P.posicao(n), P.tamanho(n), info[n.pai].usados, info[n.pai].ruins));
  camada.innerHTML = partes.join("");
  tela.classList.toggle("vazia", !topo.length);
  fios(); mapa();
  if (foco) $(`[data-no="${foco}"]`, camada)?.focus({ preventScroll: true });
};
C.atualizarEstado = (cap) => { const n = P.no(cap); if (!n) return; $$(`[data-selo="${cap}"]`, camada).forEach((e) => { e.innerHTML = seloDe(n); }); $$(`[data-metrica="${cap}"]`, camada).forEach((e) => { e.innerHTML = metrica(n); }); };

/* Visão */
function mover(suave) {
  palco.classList.toggle("suave", !!suave && !semMovimento());
  palco.style.transform = `translate(${v.x}px,${v.y}px) scale(${v.z})`;
  tela.style.backgroundPosition = `${v.x}px ${v.y}px`; tela.style.backgroundSize = `${24 * v.z}px ${24 * v.z}px`;
  tela.classList.toggle("longe", v.z < 0.5); tela.style.setProperty("--inverso", Math.max(1, Math.min(2.2, 0.9 / v.z)).toFixed(2));
  const z = $("#zoom-valor"); if (z) z.textContent = `${Math.round(v.z * 100)}%`;
  lente();
}
C.enquadrar = (ids, suave = true) => {
  if (ids) ids = ids.filter(P.no);
  if (ids && !ids.length) ids = null;
  mexeu = false; olhando = ids?.length === 1 ? ids[0] : null;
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
  olhando = id;
  v.x += Math.max(0, M - x) || Math.min(0, r.width - M - (x + t.l * z)); v.y += Math.max(0, M - y) || Math.min(0, r.height - FUNDO - (y + t.a * z));
  mover(true);
};
/* Miniatura do canvas inteiro, com a parte visível marcada. */
function mapa() {
  const m = $(".minimapa", tela), ns = P.nos.filter((n) => !n.pai);
  const some = E.minimapa === "nunca" || !ns.length || (E.minimapa === "auto" && ns.length < 5);
  m.classList.toggle("oculto", some); m.classList.toggle("sempre", E.minimapa === "sempre"); tela.classList.toggle("sem-grade", !E.grade);
  if (some) return;
  const cs = ns.map((n) => ({ n, ...P.posicao(n), ...P.tamanho(n) })), x0 = Math.min(...cs.map((c) => c.x)) - 60, y0 = Math.min(...cs.map((c) => c.y)) - 60, L = Math.max(...cs.map((c) => c.x + c.l)) + 60 - x0, H = Math.max(...cs.map((c) => c.y + c.a)) + 60 - y0, k = Math.min(150 / L, 92 / H);
  m.escala = { k, x: x0, y: y0 };
  m.setAttribute("width", L * k); m.setAttribute("height", H * k);
  m.innerHTML = cs.map((c) => `<rect x="${(c.x - x0) * k}" y="${(c.y - y0) * k}" width="${c.l * k}" height="${c.a * k}" rx="2" style="fill:${cor(c.n)}"/>`).join("") + `<rect class="lente"/>`;
  lente();
}
function lente() {
  const m = $(".minimapa", tela), q = m?.escala, l = $(".lente", tela), r = tela.getBoundingClientRect();
  if (!q || !l) return;
  const at = { x: (-v.x / v.z - q.x) * q.k, y: (-v.y / v.z - q.y) * q.k, width: (r.width / v.z) * q.k, height: (r.height / v.z) * q.k };
  for (const [a, b] of Object.entries(at)) l.setAttribute(a, b);
}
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
  const b = cat.blocos[tipo], m = mundo(e), r = {};
  if (!b.em) return r;
  const c = P.capsulas().find((q) => { const t = P.tamanho(q); return q.aberta && b.em === P.familia(q) && m.x > q.x && m.x < q.x + t.l && m.y > q.y && m.y < q.y + t.a; });
  if (!c) return r;
  r.cap = c.id;
  const el = document.elementsFromPoint(e.clientX, e.clientY).find((q) => q.dataset?.fio !== undefined);
  if (el) { const f = P.fios[el.dataset.fio]; if (f && P.no(f.de).pai === c.id && P.cabeNoFio(tipo, f)) r.fio = Number(el.dataset.fio); }
  r.dx = Math.max(12, m.x - c.x - P.PECA.l / 2); r.dy = Math.max(58, m.y - c.y - P.PECA.a / 2);
  return r;
}
C.arrastarDaLista = (e, tipo) => {
  const x0 = e.clientX, y0 = e.clientY;
  let fantasma = null;
  const anda = (ev) => {
    if (!fantasma) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 5) return; fantasma = document.createElement("div"); fantasma.className = "fantasma"; fantasma.style.setProperty("--cor", `var(--cat-${cat.blocos[tipo].cat})`); fantasma.innerHTML = `${ic(cat.blocos[tipo].icone)}${esc(cat.blocos[tipo].nome)}`; document.body.append(fantasma); }
    fantasma.style.left = `${ev.clientX + 8}px`; fantasma.style.top = `${ev.clientY + 8}px`;
    const n = sob(ev, tipo);
    if (n.cap !== alvo.cap || n.fio !== alvo.fio) { alvo = n; C.desenhar(); }
  };
  const solta = (ev) => {
    removeEventListener("pointermove", anda); removeEventListener("pointerup", solta); removeEventListener("pointercancel", solta);
    const s = sob(ev, tipo), dentro = document.elementFromPoint(ev.clientX, ev.clientY)?.closest("#tela");
    alvo = {};
    if (!fantasma) { A.acrescentar(tipo); return; }
    fantasma.remove();
    if (!dentro || ev.type === "pointercancel") { C.desenhar(); return; }
    const m = mundo(ev);
    A.acrescentar(tipo, s.cap ? { pai: s.cap, fio: s.fio === undefined ? null : P.fios[s.fio], livre: s.fio === undefined, dx: s.dx, dy: s.dy } : { x: m.x - 95, y: m.y - 30 });
  };
  addEventListener("pointermove", anda); addEventListener("pointerup", solta); addEventListener("pointercancel", solta);
};

function apertar(e) {
  if (e.button !== 0 || ocupado || e.target.closest("button")) return;
  const sai = e.target.closest("[data-sai]"), noEl = e.target.closest("[data-no]"), fioEl = e.target.closest("[data-fio]"), x0 = e.clientX, y0 = e.clientY;
  if (fioEl) { P.selFio = Number(fioEl.dataset.fio); P.sel = null; avisar("selecao", true); return; }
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
      if (para) A.ligar(n.id, para); else C.desenhar();
    };
  } else if (noEl) {
    const n = P.no(noEl.dataset.no), ix = n.x, iy = n.y;
    anda = (ev) => {
      if (!andou) { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) < 4) return; andou = true; levando = n.id; P.guardar(); }
      n.x = ix + (ev.clientX - x0) / v.z; n.y = iy + (ev.clientY - y0) / v.z;
      if (n.pai) { n.x = Math.max(12, n.x); n.y = Math.max(58, n.y); }
      C.desenhar();
    };
    solta = () => { levando = null; if (!andou) { P.sel = n.id; P.selFio = null; avisar("selecao", true); } else { n.x = Math.round(n.x); n.y = Math.round(n.y); C.desenhar(); A.mudou(true); } };
  } else {
    const ix = v.x, iy = v.y;
    tela.classList.add("arrastando");
    anda = (ev) => { if (Math.hypot(ev.clientX - x0, ev.clientY - y0) > 3) andou = true; v.x = ix + ev.clientX - x0; v.y = iy + ev.clientY - y0; mexeu = true; mover(); };
    solta = () => { tela.classList.remove("arrastando"); if (!andou) { P.sel = null; P.selFio = null; avisar("selecao", true); } };
  }
  ocupado = true;
  const fim = (ev) => { ocupado = false; removeEventListener("pointermove", anda); removeEventListener("pointerup", fim); removeEventListener("pointercancel", fim); solta(ev); };
  addEventListener("pointermove", anda); addEventListener("pointerup", fim); addEventListener("pointercancel", fim);
}
C.montar = (el) => {
  el.innerHTML = `<div id="tela" class="tela"><div class="palco"><svg class="fios fora" aria-hidden="true"></svg><svg class="fios dentro" aria-hidden="true"></svg><div class="camada"></div></div><svg class="minimapa" aria-hidden="true"></svg><div class="convite"><h2>Canvas vazio</h2><p>Arraste um bloco da lista, solte um arquivo aqui ou comece por um exemplo.</p><button class="botao principal" data-exemplo>Ver exemplos</button></div></div>`;
  tela = $("#tela", el); palco = $(".palco", tela); camada = $(".camada", palco);
  tela.addEventListener("pointerdown", apertar);
  tela.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); tela.classList.add("soltar"); } });
  tela.addEventListener("dragleave", () => tela.classList.remove("soltar"));
  tela.addEventListener("drop", (e) => { e.preventDefault(); tela.classList.remove("soltar"); const m = mundo(e), n = e.target.closest?.("[data-no]"); if (e.dataTransfer.files.length) A.soltarArquivos([...e.dataTransfer.files], m, n?.dataset.no); });
  $(".minimapa", el).addEventListener("pointerdown", (e) => { e.stopPropagation(); const vai = (ev) => { const r = $(".minimapa", el).getBoundingClientRect(), t = tela.getBoundingClientRect(), q = $(".minimapa", el).escala; if (!q) return; const wx = (ev.clientX - r.left) / q.k + q.x, wy = (ev.clientY - r.top) / q.k + q.y; v.x = t.width / 2 - wx * v.z; v.y = t.height / 2 - wy * v.z; mexeu = true; mover(); }, fim = () => { removeEventListener("pointermove", vai); removeEventListener("pointerup", fim); }; vai(e); addEventListener("pointermove", vai); addEventListener("pointerup", fim); });
  tela.addEventListener("wheel", (e) => { e.preventDefault(); if (e.shiftKey) { v.x -= e.deltaY; mexeu = true; mover(); return; } C.zoom(e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX, e.clientY); }, { passive: false });
  tela.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    const d = b.dataset;
    if (d.apagar) A.remover(d.apagar); else if (d.dados) A.abrirDados(d.dados); else if (d.abrir) A.alternar(d.abrir); else if (d.treinar) A.treinar(d.treinar); else if (d.explorar) A.explorar(d.explorar); else if (d.arrumar) { P.guardar(); P.arrumar(d.arrumar); C.desenhar(); A.mudou(true); } else if (d.exemplo !== undefined) A.galeria();
  });
  tela.addEventListener("dblclick", (e) => { if (e.target.closest("button,.porta,.porta-cap")) return; const n = e.target.closest("[data-no]"); if (!n) return; const q = P.no(n.dataset.no); if (P.familia(q)) A.alternar(q.id); else if (q.params.arquivo) A.abrirDados(q.id); });
  tela.addEventListener("keydown", (e) => {
    const el2 = e.target.closest("[data-no]");
    if (!el2 || e.target !== el2) return;
    const n = P.no(el2.dataset.no), q = e.shiftKey ? 40 : 10, d = { ArrowLeft: [-q, 0], ArrowRight: [q, 0], ArrowUp: [0, -q], ArrowDown: [0, q] }[e.key];
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (P.sel === n.id && P.familia(n)) A.alternar(n.id); else { P.sel = n.id; P.selFio = null; avisar("selecao", true); } } else if (d) { e.preventDefault(); if (!e.repeat) P.guardar(); n.x += d[0]; n.y += d[1]; C.desenhar(); A.mudou(true); }
  });
  /* Painel aberto, janela em outro monitor: o que estava à vista continua à vista. */
  let largura = 0, altura = 0;
  new ResizeObserver(([r]) => {
    const { width: l, height: a } = r.contentRect, dl = l - largura, da = a - altura;
    if (largura && l && (Math.abs(dl) > 4 || Math.abs(da) > 4)) { if (mexeu) { v.x += dl / 2; v.y += da / 2; mover(); } else if (olhando && P.no(olhando)) C.mostrar(olhando); else C.enquadrar(null, false); }
    if (l) { largura = l; altura = a; }
  }).observe(tela);
};
