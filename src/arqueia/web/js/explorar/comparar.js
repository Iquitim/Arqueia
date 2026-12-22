/* Duas versões de um SLM lado a lado: notas, curvas, receita e desenho, na mesma prova. */
import { $, $$, api, dialogo, duracao, esc, num, quando, recado, tentar } from "../base.js";
import { P } from "../projeto.js";
import { doModelo, S, usar } from "../estado.js";
import { marcas } from "../graficos.js";
import { mostraTec } from "../receita.js";

const CORES = ["var(--serie-1)", "var(--serie-2)"];
/* A linha cheia é a prova, que decide. A tracejada é o estudo. */
function curvas(lados, W = 860, H = 230) {
  const M = { t: 12, r: 128, b: 24, l: 40 }, provas = lados.map((q) => q.curva_prova), fim = Math.max(1, ...provas.map((c) => c.at(-1)?.[0] || 1)), topo = Math.max(0.1, ...provas.map((c) => Math.max(...c.map((p) => p[1])))) * 1.03;
  const x = (i) => M.l + (i / fim) * (W - M.l - M.r), y = (v) => M.t + (1 - Math.min(v, topo) / topo) * (H - M.t - M.b), pts = (c) => c.map(([i, v]) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const liso = (c) => { let m = c[0]?.[1] ?? 0; const s = c.map(([i, v]) => { m += (v - m) / 10; return [i, m]; }), k = Math.max(1, Math.floor(s.length / 200)); return s.filter((_, i) => i % k === 0); };
  const fins = provas.map((c) => y(c.at(-1)?.[1] ?? 0));
  if (Math.abs(fins[0] - fins[1]) < 15) { const k = fins[0] <= fins[1] ? 1 : -1, meio = (fins[0] + fins[1]) / 2; fins[0] = meio - 7.5 * k; fins[1] = meio + 7.5 * k; }
  return `<svg class="grafico" viewBox="0 0 ${W} ${H}" role="img" aria-label="Erro na prova durante o treino das duas versões">${marcas(0, topo, 4).map((k) => `<line class="grade-l" x1="${M.l}" x2="${W - M.r}" y1="${y(k)}" y2="${y(k)}"/><text x="${M.l - 7}" y="${y(k) + 4}" text-anchor="end">${num(k, 1)}</text>`).join("")}
    ${lados.map((q, i) => `<polyline points="${pts(liso(q.curva_estudo))}" fill="none" stroke="${CORES[i]}" stroke-width="1.2" stroke-dasharray="3 4" opacity=".6"/>`).join("")}${lados.map((q, i) => `<polyline points="${pts(q.curva_prova)}" fill="none" stroke="${CORES[i]}" stroke-width="2.4" stroke-linejoin="round"/>`).join("")}
    ${lados.map((q, i) => { const f = q.curva_prova.at(-1); return f ? `<circle cx="${x(f[0])}" cy="${y(f[1])}" r="4" fill="${CORES[i]}"/><text x="${x(f[0]) + 9}" y="${fins[i] + 4}">Versão ${q.n}: ${num(f[1])}</text>` : ""; }).join("")}
    ${lados.flatMap((q, i) => q.curva_prova.map(([p, v]) => `<circle cx="${x(p)}" cy="${y(v)}" r="7" fill="transparent" data-dica="Versão ${q.n}, passo ${num(p, 0)}: erro ${num(v)} na prova"/>`)).join("")}
    <text x="${M.l}" y="${H - 5}">início</text><text x="${W - M.r}" y="${H - 5}" text-anchor="end">${num(fim, 0)} passos</text></svg>`;
}
const nota = (m) => (m.pratica ? `${num(m.pratica.certos, 0)} de ${num(m.pratica.total, 0)}` : "");
function tabela(r) {
  const { a, b } = r, l = [
    ["Acerto na prova final", `${num(a.medidas.final, 1)}%`, `${num(b.medidas.final, 1)}%`],
    ...(a.medidas.pratica || b.medidas.pratica ? [[a.medidas.decide ? "Pedidos novos decididos certo" : "Textos certos na prática", nota(a.medidas), nota(b.medidas)]] : []),
    ["Parâmetros", num(a.medidas.parametros, 0), num(b.medidas.parametros, 0)], ["Tempo de treino", duracao(a.medidas.segundos), duracao(b.medidas.segundos)],
  ], linha = ([n, x, y], c = "") => `<tr class="${c}"><th>${esc(n)}</th><td>${esc(x)}</td><td>${esc(y)}</td></tr>`, muda = r.receita.filter((q) => q.mudou), igual = r.receita.filter((q) => !q.mudou), par = (q) => [q.nome, mostraTec(q.k, q.a), mostraTec(q.k, q.b)];
  return `<div class="rolavel"><table class="compacta compara"><thead><tr><th></th><th><i style="background:${CORES[0]}"></i>Versão ${a.n}</th><th><i style="background:${CORES[1]}"></i>Versão ${b.n}</th></tr></thead><tbody>${l.map((q) => linha(q)).join("")}${muda.length ? `<tr class="secao"><th colspan="3">Receita: o que mudou</th></tr>${muda.map((q) => linha(par(q), "difere")).join("")}` : ""}</tbody></table></div>
    ${r.desenho.length ? `<p><b>Desenho:</b> ${r.desenho.map(esc).join("; ")}.</p>` : ""}${!muda.length && !r.desenho.length ? '<p class="sec">A receita e o desenho são iguais. Se as notas diferem, a causa está nos dados.</p>' : ""}
    ${igual.length ? `<details><summary>O que é igual na receita</summary><div class="rolavel"><table class="compacta compara"><tbody>${igual.map((q) => linha(par(q))).join("")}</tbody></table></div></details>` : ""}`;
}
/* Sem ``a`` e ``b``: a versão em uso e a mais nova que não seja ela. */
export async function comparar(cap, a = null, b = null) {
  const vs = await api(`${doModelo(cap)}/versoes`), ns = vs.map((v) => v.n).sort((x, y) => x - y), nome = P.nomeDe(P.no(cap));
  if (ns.length < 2) { recado("São precisas duas versões treinadas para comparar."); return; }
  const uso = S.sit[cap]?.uso ?? ns.at(-1);
  b ??= [...ns].reverse().find((n) => n !== uso); a ??= uso;
  if (a > b) [a, b] = [b, a];
  const lista = (quem, n) => `<select class="curta" data-v="${quem}" aria-label="${quem === "a" ? "Primeira" : "Segunda"} versão">${ns.map((q) => `<option value="${q}" ${q === n ? "selected" : ""}>Versão ${q}${q === uso ? " (em uso)" : ""}</option>`).join("")}</select>`;
  dialogo(`Comparar versões de ${nome}`, `<div class="linha">${lista("a", a)}<span class="sec">com</span>${lista("b", b)}</div><div data-lados class="pilha"><p class="sec">Comparando…</p></div>`, (d) => {
    const encher = () => tentar(async () => {
      const [x, y] = ["a", "b"].map((k) => Number($(`[data-v="${k}"]`, d).value)), onde = $("[data-lados]", d);
      if (x === y) { onde.innerHTML = '<p class="sec">Escolha duas versões diferentes.</p>'; return; }
      const r = await api(`${doModelo(cap)}/comparar?a=${x}&b=${y}`);
      if (!d.open || !onde.isConnected) return;
      const emUso = S.sit[cap]?.uso;
      onde.innerHTML = `${r.contra ? `<p class="contra ${r.contra.quem} grande-frase">Versão ${y} diante da ${x}: ${esc(r.contra.texto)}.</p>` : ""}${r.mesma_prova ? "" : '<p class="nota-aviso">As duas foram feitas com dados diferentes. Cada nota vem de uma prova, e a diferença entre elas não diz qual é melhor.</p>'}<div>${curvas([r.a, r.b])}<div class="legenda"><span><i style="background:var(--texto-2)"></i>linha cheia: erro na prova</span><span><i class="traco"></i>tracejada: erro no estudo</span><span>menor é melhor</span></div></div>${tabela(r)}<div class="linha fim">${[x, y].map((n) => (n === emUso ? `<span class="selo bom">Versão ${n} em uso no fluxo</span>` : `<button class="botao" data-usa-v="${n}">Usar a versão ${n}</button>`)).join("")}</div><small class="sec">Versão ${x}: ${quando(r.a.criado)}. Versão ${y}: ${quando(r.b.criado)}.</small>`;
      $$("[data-usa-v]", onde).forEach((q) => { q.onclick = () => { d.close(); tentar(() => usar(cap, Number(q.dataset.usaV))); }; });
    });
    $$("[data-v]", d).forEach((s) => { s.onchange = encher; });
    encher();
  }, "largo comparar");
}
