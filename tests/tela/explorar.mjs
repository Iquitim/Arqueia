/* Abre o Explorar de cada modelo dos exemplos, passa por todas as abas e peças e procura erros na tela. */
import { abrir } from "./nav.mjs";
const EX = process.argv[2] ? process.argv[2].split(",") : ["central", "licao", "metodos", "preco", "previsoes", "lebre", "oficina", "desenhos", "sons", "videos"], tema = process.argv[3] || "light";
const t = await abrir({ tema });
await t.js(`document.querySelector("#dialogo").close()`);
for (const ex of EX) {
  await t.exemplo(ex); await t.foto(`${ex}-canvas`);
  const caps = await t.js(`(async()=>{const {P}=await import("/js/projeto.js");return P.capsulas().map(c=>[c.id,P.familia(c)])})()`);
  t.ok(`${ex}: tem modelos`, caps.length);
  let k = 0;
  for (const [c, fam] of caps) {
    if (fam === "agente") continue;
    k++;
    await t.js(`localStorage.removeItem("arqueia.explorar")`); await t.explorar(c);
    if (!(await t.js(`!!document.querySelector(".ex-topo")`))) { console.log(`      ${ex}/${fam}: sem modelo treinado`, await t.texto("#recado")); continue; }
    const abas = await t.js(`[...document.querySelectorAll("[data-ex]")].map(b=>b.dataset.ex)`);
    for (const a of abas) {
      await t.clica(`[data-ex="${a}"]`); await t.espera(350); await t.ate(`!document.querySelector(".ex-espera")`);
      const ps = await t.js(`[...document.querySelectorAll(".ex-miolo [data-peca]")].map(b=>b.dataset.peca)`);
      for (const p of ps.length && ["ver", "conta"].includes(a) ? ps : [null]) {
        if (p) { await t.clica(`.ex-miolo [data-peca="${p}"]`); await t.espera(220); }
        const r = await t.js(`(()=>{const e=document.querySelector(".ex-area")||document.querySelector(".ex-miolo");return {n:e.textContent.trim().length,ruim:/undefined|NaN|\\[object|null/.test(e.textContent)?e.textContent.match(/.{40}(undefined|NaN|\\[object|null).{20}/s)?.[0]||"sim":""}})()`);
        if (!r || r.n < 20 || r.ruim) t.ok(`${ex}/${fam}${k}/${a}/${p}`, false, JSON.stringify(r));
        if (process.env.TODAS) await t.foto(`${ex}-${k}-${a}-${p || ""}`);
      }
      if (!process.env.TODAS) await t.foto(`${ex}-${k}-${a}`);
    }
    t.ok(`${ex}/${fam}${k}`, true); await t.tecla("Escape");
  }
}
t.fim();
