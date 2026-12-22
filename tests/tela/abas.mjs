/* Abas: abrir, criar, trocar sem perder nada, fechar, treinar ao fundo e voltar ao reabrir. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera, tecla } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir,mudou}=await import("/js/estado.js"),{A,C}=await import("/js/canvas.js");${corpo}})()`);
const nomes = () => js(`[...document.querySelectorAll("[data-aba] span")].map(s=>s.textContent)`), id = () => com(`return P.id`), atual = () => t.texto('[data-aba][aria-selected="true"]'), quieto = () => ate(`(async()=>{const {S}=await import("/js/estado.js");return !S.executando&&!S.salvando})()`);
await js(`document.querySelector("#dialogo").close()`); await quieto();
ok("nasce com uma aba", (await nomes()).length === 1); await foto("ab1-uma");
const um = await id();
/* mexer na primeira */
await com(`P.guardar();const n=P.nos.find(n=>!n.pai);n.x+=77;P.sel=n.id;mudou(true);await garantir();C.voltarA({x:123,y:45,z:0.8})`); await espera(200);
const marca = () => com(`return JSON.stringify([P.sel,C.visao(),P.pode()])`), antes = await marca();
/* uma nova */
await clica("[data-nova-aba]"); await ate(`document.querySelectorAll("[data-aba]").length===2`); await espera(400);
ok("o mais abre um projeto novo", (await atual()) === "Novo projeto" && (await com(`return P.nos.length`)) === 0); await foto("ab2-nova");
const dois = await id();
await com(`A.acrescentar("cap_texto");await garantir()`); await espera(300);
await clica(`[data-aba="${um}"]`); await ate(`(async()=>(await import("/js/projeto.js")).P.id==="${um}")()`); await espera(500);
ok("volta com bloco, câmera e desfazer", (await marca()) === antes, `${antes} ${await marca()}`);
const x = await com(`return P.no(P.sel).x`); await js(`document.activeElement.blur()`); await tecla("z", 2); await espera(400); ok("desfaz o que era desta aba", (await com(`return P.no(P.sel).x`)) === x - 77);
/* teclado */
await t.cdp("Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", modifiers: 2, windowsVirtualKeyCode: 9 }); await espera(600);
ok("Ctrl+Tab troca", (await id()) === dois);
/* troca rápida enquanto executa */
await js(`(async()=>{const a=await import("/js/abas.js");await a.ir("${um}");await a.ir("${dois}");await a.ir("${um}")})()`); await quieto(); await espera(500);
ok("trocar depressa termina no lugar certo, com resultados", (await id()) === um && (await com(`return Object.keys(S.saidas).length>3&&Object.keys(S.saidas).every(k=>P.no(k))`)));
/* exemplo em cima de uma aba vazia */
await clica("[data-nova-aba]"); await ate(`document.querySelectorAll("[data-aba]").length===3`); await espera(300); await t.exemplo("lebre"); await espera(400);
ok("o projeto aberto ocupa a aba vazia", (await nomes()).length === 3 && !(await nomes()).slice(2).includes("Novo projeto"), (await nomes()).join(" | "));
/* treino ao fundo */
await clica(`[data-aba="${dois}"]`); await espera(500); await com(`A.ir(P.capsulas()[0].id)`); await espera(300); await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`); await clica('[data-tamanho="pequeno"]');
await com(`P.capsulas()[0].params.passos=400;mudou();await garantir();A.treinar(P.capsulas()[0].id)`); await ate(`document.querySelector(".aba-p.eu .treina")`); ok("a aba mostra que está treinando", await js(`!!document.querySelector(".aba-p.eu .treina")`));
await clica(`[data-aba="${um}"]`); await espera(500); ok("o sinal continua com a aba atrás", await js(`!!document.querySelector('[data-aba="${dois}"] .treina')`)); await foto("ab3-treino");
ok("avisa quando termina", await ate(`document.querySelector("#recado").textContent.includes("terminou o treino")`, 90000), await t.texto("#recado")); await foto("ab4-aviso");
await clica("#recado button"); await ate(`(async()=>(await import("/js/projeto.js")).P.id==="${dois}")()`); await espera(500); ok("o botão leva à aba, com o modelo pronto", await com(`return S.sit[P.capsulas()[0].id].uso===1`));
/* renomear e fechar */
await js(`(()=>{const i=document.querySelector("#projeto-nome");i.value="Meus textos";i.dispatchEvent(new Event("change"))})()`); await espera(400); ok("renomear muda a aba", (await atual()) === "Meus textos");
await clica(`[data-fecha-aba="${dois}"]`); await ate(`document.querySelectorAll("[data-aba]").length===2`); await espera(300);
ok("fechar vai para a vizinha e guarda o projeto", (await id()) !== dois && (await js(`(async()=>{const {api}=await import("/js/base.js");return (await api("/projetos")).some(p=>p.id==="${dois}")})()`)));
/* muitas abas */
for (let i = 0; i < 9; i++) { await clica("[data-nova-aba]"); await espera(350); await com(`if(!P.nos.length)A.acrescentar("tabela");await garantir()`); }
ok("muitas abas cabem, e a atual fica à vista", await js(`(()=>{const a=document.querySelector(".aba-p.eu").getBoundingClientRect(),b=document.querySelector(".abas-lista").getBoundingClientRect(),m=document.querySelector("[data-nova-aba]").getBoundingClientRect();return a.left>=b.left-1&&a.right<=b.right+1&&m.right<=innerWidth})()`)); await foto("ab5-muitas");
/* reabrir */
const lista = (await nomes()).join(), eu = await id(); await t.cdp("Page.reload"); await espera(800); await ate(`document.body?.dataset.pronto==="1"`); await espera(400);
ok("as abas voltam ao reabrir", (await nomes()).join() === lista && (await id()) === eu);
/* fechar todas */
for (let i = 0; i < 14 && (await nomes()).length > 1; i++) { await js(`document.querySelector(".aba-p.eu .aba-x").click()`); await espera(450); }
await js(`document.querySelector(".aba-p.eu .aba-x:not(:disabled)")?.click()`); await espera(700);
ok("fechar a última deixa um projeto novo", (await nomes()).length === 1 && (await atual()).startsWith("Novo projeto") && (await com(`return P.nos.length`)) === 0, (await nomes()).join());
t.fim();
