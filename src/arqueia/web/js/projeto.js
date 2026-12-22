/* O grafo do projeto. Toda mudança passa por aqui e pode ser desfeita. O catálogo de blocos vem do motor. */
import { clone, num, plural } from "./base.js";

export const cat = { blocos: {}, familias: {}, grupos: [], metodos: {}, exemplos: [] };
export const P = { id: null, nome: "", nos: [], fios: [], sel: null, selFio: null };
let passado = [], futuro = [], conta = 0;

P.no = (id) => P.nos.find((n) => n.id === id);
P.bloco = (n) => cat.blocos[n.tipo];
P.nomeDe = (n) => n.nome || P.bloco(n).nome;
P.familia = (n) => P.bloco(n).familia;
P.filhos = (cap) => P.nos.filter((n) => n.pai === cap);
P.fiosDentro = (cap) => P.fios.filter((f) => P.no(f.de)?.pai === cap);
P.ligados = (id) => P.fios.filter((f) => f.para === id).map((f) => P.no(f.de));
P.capsulas = () => P.nos.filter((n) => P.familia(n));
P.fonteDe = (cap) => P.ligados(cap).find((n) => cat.familias[P.familia(P.no(cap))].fontes.includes(n.tipo)) || null;
P.aprendiz = (cap) => { const u = P.caminho(cap), m = cat.metodos[P.familia(P.no(cap))] || [], l = P.filhos(cap).filter((n) => u.has(n.id) && m.includes(n.tipo)); return l.length === 1 ? l[0] : null; };

/* ---------------------------------------------------------------- abrir e desfazer */
export function carregar(p) {
  Object.assign(P, { id: p.id, nome: p.nome, nos: p.nos, fios: p.fios, sel: null, selFio: null });
  passado = []; futuro = [];
  conta = Math.max(0, ...p.nos.map((n) => Number(/^n(\d+)$/.exec(n.id)?.[1] || 0)));
}
const foto = () => clone({ nos: P.nos, fios: P.fios });
let ultimaChave = null, ultimaHora = 0;
/* ``chave``: mudanças seguidas no mesmo ajuste contam como uma só. */
P.guardar = (chave = null) => {
  const agora = Date.now();
  if (chave && chave === ultimaChave && agora - ultimaHora < 1500) { ultimaHora = agora; return; }
  ultimaChave = chave; ultimaHora = agora;
  passado.push(foto()); if (passado.length > 100) passado.shift(); futuro = [];
};
function trocar(de, para) { if (!de.length) return false; ultimaChave = null; para.push(foto()); const f = de.pop(); P.nos = f.nos; P.fios = f.fios; if (!P.no(P.sel)) P.sel = null; P.selFio = null; return true; }
P.desfazer = () => trocar(passado, futuro);
P.refazer = () => trocar(futuro, passado);
P.pode = () => ({ desfazer: passado.length > 0, refazer: futuro.length > 0 });

/* ---------------------------------------------------------------- tamanhos e lugares */
const PECA = { l: 160, a: 52, vx: 26, vy: 24 }, BORDA = 20, TOPO = 52;
P.PECA = PECA;
P.comSaida = (n) => { const b = P.bloco(n); return b.cat === "saida" && !b.em && !b.familia; };
P.tamanho = (n) => {
  if (n.pai) return { l: PECA.l, a: PECA.a };
  if (!P.familia(n)) return { l: 226, a: P.comSaida(n) ? 84 : 58 };
  if (!n.aberta) return { l: 248, a: 104 };
  const fs = P.filhos(n.id);
  return { l: Math.max(360, ...fs.map((f) => f.x + PECA.l + BORDA)), a: Math.max(130, ...fs.map((f) => f.y + PECA.a + BORDA)) };
};
P.posicao = (n) => { if (!n.pai) return { x: n.x, y: n.y }; const c = P.no(n.pai); return { x: c.x + n.x, y: c.y + n.y }; };
P.arrumarDentro = (cap) => {
  const fs = P.filhos(cap), fios = P.fiosDentro(cap), nivel = {}, POR = fs.length > 5 && P.familia(P.no(cap)) !== "agente" ? 4 : 3;
  const prof = (id, visto = new Set()) => { if (nivel[id] !== undefined) return nivel[id]; if (visto.has(id)) return 0; visto.add(id); const de = fios.filter((f) => f.para === id); return (nivel[id] = de.length ? 1 + Math.max(...de.map((f) => prof(f.de, visto))) : 0); };
  fs.forEach((n) => prof(n.id));
  const soltos = fs.filter((n) => !fios.some((f) => f.de === n.id || f.para === n.id)), presos = fs.filter((n) => !soltos.includes(n));
  let y = TOPO + 8;
  for (let faixa = 0; faixa <= Math.floor(Math.max(0, ...presos.map((n) => nivel[n.id])) / POR); faixa++) {
    let maior = 0;
    for (let c = 0; c < POR; c++) { const aqui = presos.filter((n) => nivel[n.id] === faixa * POR + c); aqui.forEach((n, i) => { n.x = BORDA + c * (PECA.l + PECA.vx); n.y = y + i * (PECA.a + PECA.vy); }); maior = Math.max(maior, aqui.length); }
    y += maior * (PECA.a + PECA.vy) + (maior ? 10 : 0);
  }
  soltos.forEach((n, i) => { n.x = BORDA + (i % POR) * (PECA.l + PECA.vx); n.y = y + Math.floor(i / POR) * (PECA.a + PECA.vy); });
};
/* Abrir afasta os vizinhos, e fechar devolve cada um ao lugar. */
P.abrir = (id, aberta) => {
  const c = P.no(id);
  if (!c || !!c.aberta === aberta) return;
  const antes = P.tamanho(c);
  c.aberta = aberta;
  const depois = P.tamanho(c);
  if (aberta) {
    const dx = depois.l - antes.l, dy = depois.a - antes.a;
    c.afastou = {};
    for (const n of P.nos) {
      if (n.pai || n === c) continue;
      const t = P.tamanho(n);
      if (n.x >= c.x + antes.l - 20) { n.x += dx; c.afastou[n.id] = [dx, 0]; } else if (n.y >= c.y + antes.a - 10 && n.x + t.l > c.x) { n.y += dy; c.afastou[n.id] = [0, dy]; }
    }
  } else { for (const [i, [dx, dy]] of Object.entries(c.afastou || {})) { const n = P.no(i); if (n) { n.x -= dx; n.y -= dy; } } delete c.afastou; }
};
function refazerEspaco(c, f) { const era = c.aberta; if (era) P.abrir(c.id, false); f(); if (era) P.abrir(c.id, true); }
P.arrumar = (cap) => refazerEspaco(P.no(cap), () => P.arrumarDentro(cap));
/* Blocos de fora em colunas, na ordem em que os dados andam. */
P.arrumarTudo = () => {
  P.guardar();
  const abertas = P.capsulas().filter((c) => c.aberta).map((c) => c.id);
  abertas.forEach((c) => P.abrir(c, false));
  const topo = P.nos.filter((n) => !n.pai), nivel = {};
  const prof = (id, v = new Set()) => { if (nivel[id] !== undefined) return nivel[id]; if (v.has(id)) return 0; v.add(id); const de = P.ligados(id); return (nivel[id] = de.length ? 1 + Math.max(...de.map((q) => prof(q.id, v))) : 0); };
  topo.forEach((n) => prof(n.id));
  const centro = {};
  for (let c = 0, x = 0; c <= Math.max(0, ...Object.values(nivel)); c++) {
    const aqui = topo.filter((n) => nivel[n.id] === c), alvo = (n) => { const de = P.ligados(n.id).map((q) => centro[q.id]); return de.length ? de.reduce((a, b) => a + b, 0) / de.length : n.y; };
    aqui.sort((a, b) => alvo(a) - alvo(b));
    const total = aqui.reduce((s, n) => s + P.tamanho(n).a + 34, 0);
    let y = -total / 2;
    for (const n of aqui) { n.x = x; n.y = Math.round(y); centro[n.id] = y + P.tamanho(n).a / 2; y += P.tamanho(n).a + 34; }
    x += 310;
  }
  abertas.forEach((c) => P.abrir(c, true));
};

/* ---------------------------------------------------------------- criar */
function novo(tipo, extra) { const n = { id: `n${++conta}`, tipo, x: 0, y: 0, params: clone(cat.blocos[tipo].params), ...extra }; P.nos.push(n); return n; }
const fio = (de, para) => { if (!P.fios.some((f) => f.de === de && f.para === para)) P.fios.push({ de, para }); };
function numerar(nome) { const usados = P.nos.map((n) => n.nome); let i = 2, s = nome; while (usados.includes(s)) s = `${nome} ${i++}`; return s; }
P.criarCapsula = (familia, x, y, nome) => {
  const f = cat.familias[familia], c = novo(f.capsula, { x, y, nome, aberta: false }), ps = f.receita.map((t) => novo(t, { pai: c.id }));
  ps.slice(1).forEach((p, i) => fio(ps[i].id, p.id));
  P.arrumarDentro(c.id);
  return c;
};
/* Um modelo novo nunca nasce sem dados: usa a fonte que existe ou traz uma, ainda vazia. */
function alimentar(c, familia) { const ts = cat.familias[familia].fontes; if (!ts.length) return; const f = P.nos.find((n) => ts.includes(n.tipo)) || novo(ts[0], { x: c.x - 300, y: c.y + 23 }); fio(f.id, c.id); }
/* Um bloco de decisão já nasce ligado ao que precisa, se existir. */
function ligarDecisao(n, sel) {
  const b = P.bloco(n), topo = P.nos.filter((q) => !q.pai && q !== n), escolhido = topo.find((q) => q.id === sel);
  if (b.tipo === "comparar") { const f = escolhido && P.familia(escolhido); const ms = P.capsulas().filter((c) => c !== n && P.familia(c) !== "agente"), fam = b.aceita.includes(f) ? f : ms.map((c) => P.familia(c)).find((q, _, l) => l.filter((x) => x === q).length > 1); ms.filter((c) => P.familia(c) === fam).forEach((c) => fio(c.id, n.id)); return; }
  if (b.tipo === "dimensionar") { const serve = (q) => q && (P.familia(q) === "serie" || P.bloco(q).sai === "tabela"), f = serve(escolhido) ? escolhido : topo.find((q) => P.familia(q) === "serie") || topo.filter(serve).at(-1); if (f) fio(f.id, n.id); return; }
  if (b.entra.includes("tabela")) { const ts = topo.filter((q) => P.bloco(q).sai === "tabela"), t = ts.includes(escolhido) ? escolhido : ts.at(-1); if (t) fio(t.id, n.id); }
  if (b.entra.includes("modelo")) { const serve = (q) => b.aceita.includes(P.familia(q)), m = escolhido && serve(escolhido) ? escolhido : topo.find(serve); if (m) fio(m.id, n.id); }
}
const cabe = (tipo, f) => { const b = cat.blocos[tipo], a = P.no(f.de), z = P.no(f.para); return b.entra.includes(P.bloco(a).sai) && P.bloco(z).entra.includes(b.sai); };
P.cabeNoFio = cabe;
P.fioQueAceita = (tipo, cap, depois) => { const fs = P.fiosDentro(cap).filter((f) => cabe(tipo, f)); return fs.find((f) => f.de === depois) || fs.at(-1); };
P.acrescentar = (tipo, op = {}) => {
  const b = cat.blocos[tipo];
  P.guardar();
  if (b.familia) { const c = P.criarCapsula(b.familia, op.x, op.y, numerar(b.nome)); if (b.familia === "agente") P.nos.filter((n) => !n.pai && n !== c && P.combina(n.id, c.id) && !P.fios.some((f) => f.de === n.id)).forEach((n) => fio(n.id, c.id)); else alimentar(c, b.familia); return (P.sel = c.id); }
  if (!b.em) { const n = novo(tipo, { x: op.x, y: op.y }); if (b.entra.length) ligarDecisao(n, op.sel); return (P.sel = n.id); }
  let cap = op.pai && P.no(op.pai);
  const nova = !cap;
  if (!cap) { cap = P.criarCapsula(b.em, op.x, op.y, numerar(cat.blocos[cat.familias[b.em].capsula].nome)); P.abrir(cap.id, true); alimentar(cap, b.em); }
  if (nova) { const igual = P.filhos(cap.id).find((q) => q.tipo === tipo); if (igual) return (P.sel = igual.id); }
  const n = novo(tipo, { pai: cap.id, x: op.dx ?? 0, y: op.dy ?? 0 });
  if (b.sai === "apoio") { const co = P.filhos(cap.id).find((q) => q.tipo === "condutor"); if (co) fio(n.id, co.id); refazerEspaco(cap, () => P.arrumarDentro(cap.id)); return (P.sel = n.id); }
  const rival = nova && b.sai === "palpite" && P.rivais(n.id)[0];
  if (rival) { P.trocar(n.id, rival.id, false); return (P.sel = n.id); }
  const f = op.fio && cabe(tipo, op.fio) ? op.fio : op.livre ? null : P.fioQueAceita(tipo, cap.id, op.depois);
  if (f) { P.fios = P.fios.filter((q) => q !== f); fio(f.de, n.id); fio(n.id, f.para); }
  if (f || !op.livre) refazerEspaco(cap, () => P.arrumarDentro(cap.id));
  return (P.sel = n.id);
};

/* ---------------------------------------------------------------- ligar */
function volta(de, para) { const fila = [de], visto = new Set(); while (fila.length) { const a = fila.pop(); if (a === para) return true; if (visto.has(a)) continue; visto.add(a); P.fios.filter((f) => f.para === a).forEach((f) => fila.push(f.de)); } return false; }
const serve = (a, b) => { const f = P.familia(a), q = P.bloco(b).aceita; return !f || !q.length || (q.includes(f) && (b.tipo !== "comparar" || P.ligados(b.id).every((m) => P.familia(m) === f))); };
P.combina = (de, para) => { const a = P.no(de), b = P.no(para); return !!a && !!b && a !== b && a.pai === b.pai && P.bloco(b).entra.includes(P.bloco(a).sai) && serve(a, b) && !volta(de, para); };
const TIPOS = { texto: "textos ou imagens", tabela: "uma tabela", serie: "uma série", modelo: "um modelo", apoio: "memória, conhecimento ou ferramentas", resultado: "uma comparação", ids: "pedaços numerados", vetor: "significados", dados: "colunas", dias: "períodos em ordem", palpite: "um palpite", pedido: "um pedido", resposta: "uma resposta" };
P.tipoEm = (t) => TIPOS[t] || t;
P.porqueNao = (de, para) => {
  const a = P.no(de), b = P.no(para), bb = P.bloco(b);
  if (a.pai !== b.pai) return "As peças de dentro só se ligam na mesma cápsula. Para usar o modelo todo, ligue a cápsula.";
  if (!bb.entra.length) return `${P.nomeDe(b)} é um ponto de partida e não recebe ligações.`;
  if (volta(de, para)) return "Essa ligação criaria uma volta sem fim.";
  if (bb.entra.includes(P.bloco(a).sai) && !serve(a, b)) return b.tipo === "comparar" ? "Só dá para comparar modelos do mesmo tipo." : `${P.nomeDe(b)} não usa esse tipo de modelo. Ele aceita ${bb.aceita.map((f) => cat.blocos[cat.familias[f].capsula].nome).join(" ou ")}.`;
  return `${P.nomeDe(b)} recebe ${bb.entra.map(P.tipoEm).join(" ou ")}, e ${P.nomeDe(a)} entrega ${P.tipoEm(P.bloco(a).sai)}.`;
};
P.ligar = (de, para) => {
  const b = P.bloco(P.no(para)), sai = P.bloco(P.no(de)).sai;
  /* Quem aceita uma entrada só troca a antiga. Nos blocos que juntam tabela e modelo, cada tipo tem o seu lugar. */
  const cheio = (f) => f.para === para && (P.bloco(P.no(f.de)).sai === sai || b.tipo === "dimensionar") && (!b.varias || (["aplicar", "escrever"].includes(b.tipo) && (sai === "tabela" || b.tipo === "escrever")));
  P.fios = P.fios.filter((f) => !cheio(f));
  fio(de, para);
};

/* ---------------------------------------------------------------- mudar */
P.rivais = (id) => {
  const n = P.no(id), b = P.bloco(n);
  if (!n.pai || !b.entra.length || !b.sai || b.sai === "apoio" || P.fios.some((f) => f.de === id || f.para === id)) return [];
  const usados = P.caminho(n.pai);
  return P.filhos(n.pai).filter((q) => usados.has(q.id) && !q.tipo.startsWith("votacao") && P.bloco(q).sai === b.sai && P.bloco(q).entra.join() === b.entra.join() && P.fios.some((f) => f.para === q.id));
};
P.trocar = (id, antigo, guarda = true) => {
  if (guarda) P.guardar();
  P.fios.forEach((f) => { if (f.de === antigo) f.de = id; if (f.para === antigo) f.para = id; });
  P.nos = P.nos.filter((n) => n.id !== antigo);
  P.arrumar(P.no(id).pai);
};
/* Dois modelos em paralelo, com o resultado decidido por votação. */
P.votar = (id, outro) => {
  P.guardar();
  const v = P.familia(P.no(P.no(id).pai)) === "serie" ? "votacao_serie" : "votacao", saidas = P.fios.filter((f) => f.de === outro), junta = saidas.map((f) => P.no(f.para)).find((n) => n.tipo === v);
  fio(P.fios.find((f) => f.para === outro).de, id);
  if (junta) fio(id, junta.id); else { const q = novo(v, { pai: P.no(id).pai }); saidas.forEach((f) => { f.de = q.id; }); fio(outro, q.id); fio(id, q.id); }
  P.arrumar(P.no(id).pai);
};
P.trocarMetodo = (id, tipo) => {
  P.guardar();
  const n = P.no(id);
  n.tipo = tipo; n.params = clone(cat.blocos[tipo].params); delete n.nome;
  /* Vizinhos, regressão e rede precisam das colunas na mesma medida. */
  if (["vizinhos", "linear", "rede"].includes(tipo) && !P.filhos(n.pai).some((q) => q.tipo === "escala")) { const e = novo("escala", { pai: n.pai }), f = P.fios.find((q) => q.para === id); if (f) { fio(f.de, e.id); f.de = e.id; } P.arrumar(n.pai); }
};
P.remover = (id) => {
  const n = P.no(id);
  P.guardar();
  const mortos = new Set([id, ...P.filhos(id).map((f) => f.id)]), antes = P.fios.filter((f) => f.para === id), depois = P.fios.filter((f) => f.de === id);
  if (P.familia(n)) P.abrir(id, false);
  P.nos = P.nos.filter((q) => !mortos.has(q.id));
  P.fios = P.fios.filter((f) => !mortos.has(f.de) && !mortos.has(f.para));
  /* Tirar uma peça do meio emenda o caminho. */
  if (n.pai) { if (antes.length === 1) depois.forEach((d) => { if (P.combina(antes[0].de, d.para)) P.ligar(antes[0].de, d.para); }); P.arrumar(n.pai); }
  P.sel = n.pai || null;
};
P.duplicar = (id) => {
  const n = P.no(id);
  if (n.pai) { const f = P.fios.find((q) => q.de === id), i = P.acrescentar(n.tipo, { pai: n.pai, depois: id, fio: f }); P.no(i).params = clone(n.params); return i; }
  P.guardar();
  const mapa = {}, t = P.tamanho(n), copia = (q, extra) => { const m = novo(q.tipo, { ...clone(q), ...extra, id: `n${conta + 1}` }); delete m.afastou; mapa[q.id] = m.id; return m; };
  const c = copia(n, { x: n.x + 30, y: n.y + t.a + 30, aberta: false, nome: P.familia(n) ? numerar(`${P.nomeDe(n)} (cópia)`) : n.nome });
  P.filhos(id).forEach((q) => copia(q, { pai: c.id }));
  P.fios.filter((f) => mapa[f.de] && mapa[f.para]).forEach((f) => fio(mapa[f.de], mapa[f.para]));
  P.fios.filter((f) => f.para === id).forEach((f) => fio(f.de, c.id));
  return (P.sel = c.id);
};
P.caminho = (cap) => {
  const fim = P.filhos(cap).find((n) => n.tipo === cat.familias[P.familia(P.no(cap))].ultima), usados = new Set();
  if (fim) (function ir(id) { if (usados.has(id)) return; usados.add(id); P.fios.filter((f) => f.para === id).forEach((f) => ir(f.de)); })(fim.id);
  return usados;
};
/* Volta ao desenho guardado em uma versão. */
P.voltarAoDesenho = (cap, d) => {
  const aberta = P.no(cap).aberta, fonte = P.fonteDe(cap);
  P.guardar(); P.abrir(cap, false);
  const dentro = new Set(P.filhos(cap).map((q) => q.id));
  P.nos = [...P.nos.filter((q) => !dentro.has(q.id)), ...clone(d.desenho.nos)];
  P.fios = [...P.fios.filter((f) => !dentro.has(f.de)), ...clone(d.desenho.fios)];
  P.no(cap).params = clone(d.params);
  if (fonte && fonte.tipo === d.fonte.tipo) fonte.params = clone(d.fonte.params);
  P.abrir(cap, !!aberta); P.sel = cap;
};

/* ---------------------------------------------------------------- resumo de cada bloco em poucas palavras */
const opcao = (n, k) => { const c = P.bloco(n).campos.find((q) => q.k === k); return (c.opcoes.find(([o]) => o === n.params[k]) || [0, n.params[k]])[1]; };
const RESUMOS = {
  tokenizador: (p, n) => `${opcao(n, "modo").toLowerCase()}, vê ${p.contexto}`, embedding: (p) => `${p.d} números`, atencao: (p) => `${p.cabecas} ${p.cabecas === 1 ? "cabeça" : "cabeças"}`, densa: (p, n) => `${p.expansao}×, ${opcao(n, "ativacao")}`, vizinhanca: (p) => `vê ${p.janela} pedaços`,
  colunas: (p) => (p.fora.length ? `sem ${p.fora.join(", ")}` : "todas"), arvore: (p) => `até ${p.prof} perguntas`, floresta: (p) => `${p.arvores} árvores`, boosting: (p) => `${p.rodadas} correções`, vizinhos: (p) => `${p.k} parecidos`, linear: () => "soma de pesos", rede: (p) => `${p.camadas} × ${p.neuronios} neurônios`, bayes: () => "jeito de cada grupo", decisao: (p) => `a partir de ${p.corte}%`,
  ciclo: (p) => `a cada ${p.dias}`, semana: (p) => `a cada ${p.dias}`, media: (p) => `${p.janela} períodos`, suave: (p) => `corrige ${p.velocidade}%`, tendencia: (p) => `embalo ${p.embalo}%`, autorreg: (p) => `olha ${p.atras}`, floresta_serie: (p) => `${p.arvores} árvores`, provas: (p) => `rigor ${p.rigor}`,
  escolher: (p) => (p.objetivo === "min" ? (p.minimo ? `gastar menos, meta de ${num(p.minimo)}` : "falta a meta") : `render mais, até ${num(p.limite)}`), dimensionar: (p) => `${p.recurso}, ${num(p.cada)} por vez`, distribuir: (p) => `em ${plural(p.pessoas, "parte", "partes")}`,
  filtrar: (p) => [p.condicoes.length && plural(p.condicoes.length, "condição", "condições"), p.ordenar && `por ${p.ordenar}`, p.quantos > 0 && `${p.quantos} primeiros`].filter(Boolean).join(", ") || "falta dizer o quê", calcular: (p) => (p.formula ? p.nome : "falta a conta"), resumir: (p, n) => `${opcao(n, "conta").toLowerCase()}${p.grupo ? ` por ${p.grupo}` : ""}`, regras: (p) => (p.regras.length ? plural(p.regras.length, "regra", "regras") : "faltam as regras"), pares: (p) => (p.a && p.b ? `${p.a} e ${p.b}` : "faltam os dois lados"),
  condutor: (p, n) => (p.tipo === "ollama" ? p.modelo || "escolha o modelo" : opcao(n, "tipo")), memoria: (p) => `${p.itens.length} anotações`, conhecimento: (p) => `${p.fatos.length} fatos`, mcp: (p) => (p.transporte === "programa" ? p.comando : p.endereco) || "falta configurar", a2a: (p) => p.endereco || "falta o endereço",
};
P.resumo = (n) => RESUMOS[n.tipo]?.(n.params, n) ?? (P.nomeDe(n) === P.bloco(n).nome ? P.bloco(n).tecnico : P.bloco(n).nome);
