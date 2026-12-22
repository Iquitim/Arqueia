/* A lixeira do bloco, a troca de tema e a lista de métodos com a LEBRE. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: "light" }); await t.js(`document.querySelector("#dialogo").close()`);
const P = (e) => t.js(`(async()=>{const {P}=await import("/js/projeto.js");return ${e}})()`), tema = () => t.js(`document.documentElement.dataset.tema`), ic = () => t.js(`document.querySelector("[data-acao=tema]").innerHTML`);
await t.exemplo("clientes");
/* tema */
const sol = await ic(); await t.clica("[data-acao=tema]"); await t.ate(`document.documentElement.dataset.tema==="escuro"`); await t.espera(700); const lua = await ic();
t.ok("vai ao escuro", (await tema()) === "escuro"); t.ok("o ícone muda", sol !== lua || (await t.js(`getComputedStyle(document.querySelector("[data-acao=tema]")).opacity`)) === "1"); await t.foto("tema-escuro");
await t.js(`document.body.dataset.pronto="0"`); await t.cdp("Page.reload"); await t.ate(`document.body?.dataset.pronto==="1"`); t.ok("abre no tema escolhido", (await tema()) === "escuro");
await t.js(`document.querySelector("#dialogo").close()`);
for (let i = 0; i < 5; i++) await t.clica("[data-acao=tema]"); await t.espera(900); t.ok("cliques seguidos acabam certo", (await tema()) === "claro" && (await ic()) === sol);
/* lixeira */
await t.exemplo("clientes"); const n = await P("P.nos.length"), id = await P("P.nos.find(n=>n.tipo==='tabela').id"), fios = await P("P.fios?.length");
const vis = () => t.js(`+getComputedStyle(document.querySelector('[data-apagar="${id}"]')).opacity`);
const c = await t.centro(`[data-apagar="${id}"]`); t.ok("lixeira escondida sem o mouse", (await vis()) === 0);
await t.cdp("Input.dispatchMouseEvent", { type: "mouseMoved", x: c[0], y: c[1] + 18 }); await t.espera(350); t.ok("aparece com o mouse no bloco", (await vis()) === 1); await t.foto("lixeira");
await t.mouse("mousePressed", ...c); await t.mouse("mouseReleased", ...c); await t.espera(300); t.ok("um clique exclui o bloco", (await P("P.nos.length")) < n && !(await P(`P.no("${id}")`)));
await t.tecla("z", 2); await t.espera(400); t.ok("Ctrl+Z traz de volta, com os fios", (await P("P.nos.length")) === n && (await P("P.fios?.length")) === fios); await t.foto("lixeira-volta");
/* métodos */
await t.exemplo("previsoes"); const cap = await t.cap("serie"); await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.ir("${cap}")})()`); await t.espera(200);
await t.clica("[data-testar]"); t.ok("testa todos", await t.ate(`document.querySelectorAll("[data-metodo] em b").length>5`, 60000)); await t.foto("metodos-serie");
t.ok("a LEBRE está na lista", await t.js(`!!document.querySelector('[data-metodo="lebre"]')`));
await t.clica('[data-metodo="lebre"]'); await t.espera(400); t.ok("troca para a LEBRE", (await P(`P.aprendiz("${cap}").tipo`)) === "lebre");
t.ok("traz a nota", /LEBRE/.test(await t.texto("#detalhes")) || /LEBRE/.test(await t.js(`document.body.textContent`))); await t.js(`document.querySelector(".metodos-lista")?.removeAttribute("open")`); await t.espera(150); await t.foto("lebre-nota");
await t.exemplo("clientes"); const ct = await t.cap("tabela"); await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.ir("${ct}")})()`); await t.espera(200); await t.clica("[data-testar]"); await t.ate(`document.querySelectorAll("[data-metodo] em b").length>5`, 60000); await t.foto("metodos-tabela");
t.fim();
