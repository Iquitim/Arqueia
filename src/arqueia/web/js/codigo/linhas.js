/* As linhas de um arquivo gerado: as cores do Python e a ligação entre cada bloco e as linhas dele. */
import { esc } from "../base.js";
import { P } from "../projeto.js";

const FALA = "False|None|True|and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield";
const PARTES = new RegExp(`(#[^\\n]*)|((?:\\b[rbfu]{1,2})?(?:"""[\\s\\S]*?(?:"""|$)|'''[\\s\\S]*?(?:'''|$)|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*'))|(@[\\w.]+)|\\b(${FALA})\\b|\\b(\\d[\\d_.]*)\\b`, "gi");
const COR = ["", "co", "te", "de", "fa", "nu"];
/* Devolve o HTML de cada linha. Um texto de várias linhas reabre a cor em cada uma. */
export function colorir(texto, arquivo) {
  if (!arquivo.endsWith(".py")) return texto.split("\n").map(esc);
  let out = "", fim = 0;
  for (const m of texto.matchAll(PARTES)) {
    const k = m.slice(1).findIndex((x) => x !== undefined) + 1;
    if (k === 4 && !new RegExp(`^(?:${FALA})$`).test(m[0])) continue;
    out += esc(texto.slice(fim, m.index)) + m[0].split("\n").map((l) => `<i class="${COR[k]}">${esc(l)}</i>`).join("\n");
    fim = m.index + m[0].length;
  }
  return (out + esc(texto.slice(fim))).split("\n");
}

/* Os blocos que têm linhas próprias em algum arquivo do projeto gerado. */
export const mapeados = (c) => new Set(Object.values(c.mapa).flat(2));
/* O que está escolhido no canvas, dito pelos blocos que o código conhece. Um bloco sem linhas próprias, como uma tabela que alimenta uma regra,
   vale pelo que ele alimenta: segue os fios até o primeiro que tem. */
export function blocosDe(tem) {
  if (P.selFio !== null && P.fios[P.selFio]) { const f = P.fios[P.selFio]; return [f.de, f.para].filter((x) => tem.has(x)); }
  if (!P.sel || !P.no(P.sel)) return [];
  const visto = new Set([P.sel]); let agora = [P.sel];
  while (agora.length) {
    const achou = agora.filter((x) => tem.has(x));
    if (achou.length) return achou;
    agora = agora.flatMap((x) => { const n = P.no(x), l = P.fios.filter((f) => f.de === x).map((f) => f.para); return n?.pai && !l.length ? [n.pai] : l.length ? l : n?.pai ? [n.pai] : []; }).filter((x) => !visto.has(x) && visto.add(x));
  }
  return [];
}
/* Um fio vale pelas linhas que falam das duas pontas. Se não houver, pelas da primeira. */
export function linhasDe(mapa, blocos) {
  const com = (f) => mapa.flatMap((l, i) => (f(l) ? [i] : []));
  if (P.selFio !== null && blocos.length === 2) { const juntas = com((l) => blocos.every((b) => l.includes(b))); if (juntas.length) return juntas; }
  return com((l) => blocos.some((b) => l.includes(b)));
}
/* Clicar de novo na mesma linha passa ao próximo bloco dela: do agente para o condutor, por exemplo. */
export function blocoDaLinha(blocos) { const l = (blocos || []).filter((b) => P.no(b)); return l[(l.indexOf(P.sel) + 1) % (l.length || 1)]; }
