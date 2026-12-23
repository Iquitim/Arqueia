/* A linha do tempo de cada equipe, como veio do motor, e o que ela diz sobre agora: quem trabalha e o que passou por cada fio. */
import { api } from "../base.js";
import { P } from "../projeto.js";
import { relacao } from "./forma.js";

const linhas = {};
export const de = (cap) => (linhas[`${P.id}/${cap}`] ||= { v: 0, passos: new Map(), lida: false });
export async function ler(cap) {
  const l = de(cap), r = await api(`/projetos/${P.id}/agente/${cap}/linha?desde=${l.v}`);
  for (const p of r.passos) l.passos.set(p.i, p);
  l.v = Math.max(l.v, r.v); l.lida = true;
  return l;
}
export const limpar = (cap) => { delete linhas[`${P.id}/${cap}`]; };
/* Os pedidos, do mais novo ao mais velho, cada um com os seus passos. */
export function corridas(cap) { const out = new Map(); for (const p of [...de(cap).passos.values()].sort((a, b) => a.i - b.i)) { if (!out.has(p.r)) out.set(p.r, []); out.get(p.r).push(p); } return [...out].sort((a, b) => b[0] - a[0]); }
const minhas = () => Object.entries(linhas).filter(([k]) => k.startsWith(`${P.id}/`)).map(([, l]) => l);
/* Os passos de uma conversa que corre em um framework. Acendem o canvas, mas não entram na linha do tempo da equipe. */
let fora = [];
export const deFora = (passos) => { fora = passos.filter((p) => p.estado === "fazendo").map((p) => ({ ...p, fora: true })); };
const agora = () => [...minhas().flatMap((l) => [...l.passos.values()].filter((p) => p.estado === "fazendo")), ...fora];
export const trabalha = (id) => agora().some((p) => p.membro === id || p.no === id);
/* Quem é consultado entrega ao chefe: o fio corre ao contrário da pergunta. */
function serve(p, f) {
  const a = P.no(f.de), r = relacao(f);
  if (p.fora) return r ? p.membro === f.para : p.no === f.de && p.tipo === "ferramenta";
  if (!r) return false;
  if (r === "consulta") return p.membro === f.de && p.como !== "inicio" && p.quem === P.nomeDe(P.no(f.para));
  if (p.membro !== f.para) return false;
  return a.tipo === "chegada" ? p.como === "inicio" : r === "passa" ? p.como === "passa" && p.quem === P.nomeDe(a) : (p.recebeu || []).some(([nome]) => nome === P.nomeDe(a));
}
export const corre = (f) => agora().some((p) => serve(p, f));
/* O último texto que atravessou este fio. */
export function passou(f) {
  const p = minhas().flatMap((l) => [...l.passos.values()]).filter((q) => serve(q, f)).sort((a, b) => a.v - b.v).at(-1), a = P.no(f.de), r = relacao(f);
  if (!p) return null;
  return { pedido: p.pedido, texto: r === "consulta" ? p.devolveu || "" : a.tipo === "chegada" ? p.pedido : r === "passa" ? p.pergunta || p.pedido : (p.recebeu || []).filter(([nome]) => nome === P.nomeDe(a)).map(([, t]) => t).join("\n") };
}
