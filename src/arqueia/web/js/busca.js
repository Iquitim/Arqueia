/* Busca geral (Ctrl+K): blocos novos, blocos do canvas, ações e páginas do manual. */
import { $, $$, dialogo, esc, ic, semAcento } from "./base.js";
import { cat, P } from "./projeto.js";
import { PAGINAS, manual } from "./manual.js";
import { A } from "./canvas.js";

export function buscar(acoes) {
  const itens = [
    ...P.nos.filter((n) => !n.pai).map((n) => ({ nome: P.nomeDe(n), sub: "neste fluxo", ic: P.bloco(n).icone, faz: () => A.ir(n.id) })),
    ...acoes,
    ...Object.values(cat.blocos).filter((b) => !["membro", "codigo"].includes(b.tipo)).map((b) => ({ nome: b.nome, sub: `acrescentar${b.tecnico ? `, ${b.tecnico}` : ""}`, mais: b.como, ic: b.icone, faz: () => A.acrescentar(b.tipo) })),
    ...PAGINAS.map(([id, t]) => ({ nome: t, sub: "manual", ic: "ajuda", faz: () => manual(id) })),
  ];
  let achados = [], i = 0;
  dialogo("Buscar", `<input type="search" id="q" placeholder="Bloco, ação ou assunto" aria-label="Buscar" autocomplete="off"><div class="achados" role="listbox"></div>`, (d) => {
    const q = $("#q", d), l = $(".achados", d), usar = (k) => { d.close(); achados[k]?.faz(); };
    const pinta = () => { l.innerHTML = achados.map((a, k) => `<button role="option" aria-selected="${k === i}" data-k="${k}">${ic(a.ic)}<b>${esc(a.nome)}</b><small>${esc(a.sub)}</small></button>`).join("") || '<p class="sec">Nada com esse nome.</p>'; $$("button", l).forEach((b) => { b.onclick = () => usar(Number(b.dataset.k)); }); $('[aria-selected="true"]', l)?.scrollIntoView({ block: "nearest" }); };
    const filtra = () => {
      const t = semAcento(q.value.trim()), nota = (a) => { const n = semAcento(a.nome); return !t ? 1 : n.startsWith(t) ? 4 : n.includes(t) ? 3 : semAcento(a.sub).includes(t) ? 2 : semAcento(a.mais || "").includes(t) ? 1 : 0; };
      achados = itens.map((a) => [nota(a), a]).filter(([n]) => n).sort((a, b) => b[0] - a[0]).slice(0, 40).map(([, a]) => a); i = 0; pinta();
    };
    q.oninput = filtra;
    q.onkeydown = (e) => { if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); i = Math.max(0, Math.min(achados.length - 1, i + (e.key === "ArrowDown" ? 1 : -1))); pinta(); } else if (e.key === "Enter") { e.preventDefault(); usar(i); } };
    filtra(); q.focus();
  }, "busca");
}
