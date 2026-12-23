/* A forma de uma equipe: quem está nela, como se ligam e onde cada um fica.
   Os agentes continuam no canvas. Ligar um agente à equipe cria o lugar dele, e cortar o fio desfaz. */
import { P } from "../projeto.js";

export const FORMAS = { supervisor: "Supervisor", passagem: "Passagem", sequencia: "Sequência", grafo: "Grafo" };
export const VOLTAS = 3;
/* No grafo, os fios levam escrita a condição, e precisam de espaço. */
const COLUNA = 186, LARGA = 290, LINHA = 86, X0 = 20, Y0 = 60;
const LUGAR = ["membro", "membro_fora"];

P.membros = (cap) => P.filhos(cap).filter((n) => LUGAR.includes(n.tipo));
P.agenteDe = (m) => (m.tipo === "membro" ? P.no(m.params.agente) : null);
const ponta = (cap, tipo) => P.filhos(cap).find((n) => n.tipo === tipo);

/* Na ordem em que o pedido os alcança. Quem é só consultado vem depois. */
export function ordem(cap) {
  const ms = P.membros(cap), out = [], fila = [ponta(cap, "chegada")?.id];
  while (fila.length) { const a = fila.shift(); for (const f of P.fios) { const m = f.de === a && ms.find((q) => q.id === f.para); if (m && !out.includes(m)) { out.push(m); fila.push(m.id); } } }
  return [...out, ...ms.filter((m) => !out.includes(m))];
}

/* Refaz os fios de dentro. No grafo, é só o ponto de partida: dali em diante, quem desenha é a pessoa. */
export function religar(cap, ms = ordem(cap)) {
  const c = P.no(cap), a = ponta(cap, "chegada"), z = ponta(cap, "entrega"), dentro = new Set(P.filhos(cap).map((n) => n.id)), [um, ...outros] = ms.map((m) => m.id);
  P.fios = P.fios.filter((f) => !dentro.has(f.de));
  const liga = (de, para) => { if (de && para) P.fio(de, para); };
  if (!um) liga(a?.id, z?.id);
  else if (c.params.forma === "sequencia") [a?.id, um, ...outros, z?.id].reduce((de, para) => { liga(de, para); return para; });
  else {
    liga(a?.id, um);
    if (c.params.forma === "grafo") { outros.forEach((m) => { liga(um, m); liga(m, z?.id); }); if (!outros.length) liga(um, z?.id); }
    else { liga(um, z?.id); outros.forEach((m) => { if (c.params.forma === "supervisor") liga(m, um); else { liga(um, m); liga(m, um); liga(m, z?.id); } }); }
  }
  P.arrumar(cap);
}
P.mudarForma = (cap, forma) => {
  const c = P.no(cap), ms = ordem(cap), fica = forma === "grafo" && c.params.forma === "sequencia";
  P.guardar(); c.params.forma = forma;
  if (fica) P.arrumar(cap); else religar(cap, ms);
};
/* Quem recebe o pedido primeiro: o chefe, no supervisor. */
P.porNaFrente = (cap, id) => { const ms = ordem(cap), m = ms.find((q) => q.id === id); if (!m) return; P.guardar(); religar(cap, [m, ...ms.filter((q) => q !== m)]); };
P.moverNaFila = (cap, id, passo) => { const ms = ordem(cap), i = ms.findIndex((q) => q.id === id), j = i + passo; if (i < 0 || j < 0 || j >= ms.length) return; P.guardar(); [ms[i], ms[j]] = [ms[j], ms[i]]; religar(cap, ms); };

/* Colunas na ordem do trabalho. Os fios que voltam não contam. */
P.arrumarEquipe = (cap) => {
  const fs = P.filhos(cap), forma = P.no(cap).params.forma, a = ponta(cap, "chegada"), z = ponta(cap, "entrega"), ms = ordem(cap), col = {}, usada = {};
  if (["supervisor", "passagem"].includes(forma)) ms.forEach((m, i) => { col[m.id] = forma === "supervisor" ? (i ? 1 : ms.length > 1 ? 2 : 1) : i ? 2 : 1; });
  else {
    const vendo = new Set(), feito = new Set(), segue = [];
    (function ir(id) { vendo.add(id); for (const f of P.fios) if (f.de === id) { if (vendo.has(f.para) && !feito.has(f.para)) continue; if (!vendo.has(f.para)) ir(f.para); } feito.add(id); segue.unshift(id); })(a?.id);
    for (const id of segue) for (const f of P.fios) if (f.de === id && segue.indexOf(f.para) > segue.indexOf(id)) col[f.para] = Math.max(col[f.para] || 0, (col[id] || 0) + 1);
    ms.forEach((m) => { col[m.id] ??= 1; });
  }
  const ultima = Math.max(0, ...ms.map((m) => col[m.id])) + 1, por = (n, c, l) => { n.x = X0 + c * (forma === "grafo" ? LARGA : COLUNA); n.y = Y0 + l * LINHA; };
  ms.forEach((m, i) => { const c = col[m.id], desce = i && forma === "supervisor" ? 1 : 0; usada[c] ??= desce; por(m, c, usada[c]++); });
  if (a) por(a, 0, 0);
  if (z) por(z, ultima, 0);
  fs.filter((n) => n !== a && n !== z && !ms.includes(n)).forEach((n, i) => por(n, i, Math.max(1, ...Object.values(usada))));
};

/* O chefe que faz mais sentido para começar: um LLM, que junta as respostas, ou quem não tem ferramentas próprias. */
const peso = (id) => (P.nucleo(id)?.tipo === "llm" ? 0 : 2) + (P.ligados(id).some((n) => n !== P.nucleo(id) && P.familia(n) !== "agente") ? 1 : 0);
/* Os lugares da equipe seguem os fios que chegam a ela. Repetir não muda nada. */
export function sincronizar() {
  for (const c of P.nos.filter((n) => n.tipo === "cap_equipe")) {
    const ags = P.ligados(c.id).filter((n) => n.tipo === "cap_agente").map((n) => n.id), antes = P.membros(c.id), vagos = antes.filter((m) => m.tipo === "membro" && !ags.includes(m.params.agente)), novos = ags.filter((a) => !antes.some((m) => m.params.agente === a)).sort((a, b) => peso(a) - peso(b));
    if (!vagos.length && !novos.length) continue;
    const grafo = c.params.forma === "grafo" && antes.length > vagos.length, ms = ordem(c.id).filter((m) => !vagos.includes(m));
    for (const m of vagos) {
      const chega = P.fios.filter((f) => f.para === m.id), sai = P.fios.filter((f) => f.de === m.id);
      P.nos = P.nos.filter((n) => n !== m); P.fios = P.fios.filter((f) => !chega.includes(f) && !sai.includes(f));
      if (grafo && chega.length === 1) sai.forEach((f) => { if (f.para !== chega[0].de) P.fio(chega[0].de, f.para, chega[0]); });
    }
    const postos = novos.map((a) => { const m = P.novo("membro", { pai: c.id }); m.params.agente = a; return m; });
    if (!grafo) religar(c.id, [...ms, ...postos]);
    else { postos.forEach((m) => { P.fio(ponta(c.id, "chegada")?.id, m.id); P.fio(m.id, ponta(c.id, "entrega")?.id); }); P.arrumar(c.id); }
    if (P.sel && !P.no(P.sel)) P.sel = c.id;
  }
}
P.sincronizar = sincronizar; P.religar = religar;

/* ---------------------------------------------------------------- o que o fio diz */
const FORA = { consulta: "consultado por", passa: "passa para", depois: "depois" };
export const RELACOES = { consulta: "Consulta", passa: "Passa a conversa", depois: "Vem depois" };
export const CONDICOES = [["", "Sempre"], ["contem", "Se a resposta contém"], ["igual", "Se a resposta é igual a"], ["maior", "Se o número é maior que"], ["menor", "Se o número é menor que"], ["opcao", "Se o SLM escolheu"], ["senao", "Senão"]];
/* A relação de um fio entre agentes, ou nada se ele não é um. */
export function relacao(f) {
  const a = P.no(f.de), b = P.no(f.para);
  if (!a || !b) return null;
  if (!a.pai) return a.tipo === "cap_agente" && b.tipo === "cap_agente" ? f.rel || "consulta" : null;
  if (P.familia(P.no(a.pai)) !== "equipe") return null;
  if (a.tipo === "chegada" || b.tipo === "entrega") return "depois";
  return { supervisor: "consulta", passagem: "passa", sequencia: "depois" }[P.no(a.pai).params.forma] || f.rel || "depois";
}
/* No supervisor, na passagem e na sequência, todos os fios dizem o mesmo, e não precisam de rótulo. */
export function rotulo(f) {
  const r = relacao(f), a = P.no(f.de);
  if (!r) return "";
  if (!a.pai) return FORA[r];
  const inteiro = f.se?.valor || "", v = inteiro.length > 11 ? `${inteiro.slice(0, 10)}…` : inteiro, c = f.se ? { contem: `contém “${v}”`, igual: `é “${v}”`, maior: `maior que ${v}`, menor: `menor que ${v}`, opcao: `escolheu ${v}`, senao: "senão" }[f.se.op] : "";
  return [f.rel && f.rel !== "depois" && P.no(a.pai).params.forma === "grafo" ? FORA[f.rel] : "", c, f.voltas ? `até ${f.voltas}×` : ""].filter(Boolean).join(", ");
}
