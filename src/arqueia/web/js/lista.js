/* Lista de blocos: por grupo, com busca. Arrastar põe no canvas, e clicar acrescenta no melhor lugar. */
import { $, $$, esc, ic, semAcento } from "./base.js";
import { cat, P } from "./projeto.js";
import { A, C } from "./canvas.js";

const st = { busca: "", abertos: { Dados: true, Modelos: true, "Usar modelos": true, "Trabalhar a tabela": true, Decidir: true, Agente: true }, dentro: {} };
let el;
export const capDoFoco = () => { const n = P.sel && P.no(P.sel); return n ? (P.familia(n) ? n : n.pai ? P.no(n.pai) : null) : null; };
export function pintar() {
  const c = capDoFoco(), fam = c?.aberta ? cat.familias[P.familia(c)].nome : null, q = semAcento(st.busca.trim());
  const gs = fam ? [fam, ...cat.grupos.filter((g) => g !== fam)] : cat.grupos;
  const h = gs.map((g) => {
    const l = Object.values(cat.blocos).filter((b) => b.grupo === g && !["membro", "codigo"].includes(b.tipo) && (!q || semAcento(`${b.nome} ${b.tecnico} ${b.como}`).includes(q)));
    const aberto = q || (fam ? st.dentro[g] ?? g === fam : st.abertos[g]);
    return l.length ? `<details data-grupo="${g}" ${aberto ? "open" : ""}><summary>${g}${g === fam ? "<small>cápsula aberta</small>" : ""}</summary><div>${l.map((b) => `<button class="pega" data-tipo="${b.tipo}" style="--cor:var(--cat-${b.cat})" data-dica="${esc(b.como)}${b.tecnico ? ` (${esc(b.tecnico)})` : ""}"><span class="chapa">${ic(b.icone)}</span>${esc(b.nome)}</button>`).join("")}</div></details>` : "";
  }).join("");
  $("#blocos", el).innerHTML = h || `<p class="sec">Nenhum bloco com “${esc(st.busca)}”.</p>`;
  $$("[data-grupo] summary", el).forEach((s) => { s.onclick = () => { const g = s.parentElement; (fam ? st.dentro : st.abertos)[g.dataset.grupo] = !g.open; }; });
}
export function montar(onde) {
  el = onde;
  el.insertAdjacentHTML("beforeend", `<div class="lista-corpo"><input type="search" id="busca" placeholder="Filtrar blocos" aria-label="Filtrar blocos"><div id="blocos"></div></div>`);
  $("#busca", el).oninput = (e) => { st.busca = e.target.value; pintar(); };
  $("#blocos", el).addEventListener("pointerdown", (e) => { const b = e.target.closest("[data-tipo]"); if (b && e.button === 0) { e.preventDefault(); b.focus({ preventScroll: true }); C.arrastarDaLista(e, b.dataset.tipo); } });
  $("#blocos", el).addEventListener("click", (e) => { const b = e.target.closest("[data-tipo]"); if (b && e.detail === 0) A.acrescentar(b.dataset.tipo); });
}
