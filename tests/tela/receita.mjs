/* Mudar a receita do treino, ver o que saiu do recomendado, voltar, treinar com ela e comparar. E o prompt de sistema do SLM. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir,mudou}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${corpo}})()`);
await js(`document.querySelector("#dialogo").close()`);
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Teste"}})).id)})()`); await espera(300);
await com(`A.acrescentar("cap_texto")`); await espera(400); const slm = await com(`return P.sel`), par = (k) => com(`return P.no("${slm}").params["${k}"]`), abre = async (k) => { await js(`document.querySelector('[data-tec="${k}"]').open=true`); await espera(80); };
await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`); await clica('[data-tamanho="pequeno"]'); await com(`P.no("${slm}").params.passos=100;mudou();await garantir()`); await espera(400);
const treina = async (n) => { await com(`A.treinar("${slm}")`); await ate(`(async()=>{const {S}=await import("/js/estado.js");return S.sit["${slm}"]?.salva===${n}})()`, 60000); await com(`A.ir("${slm}")`); await espera(400); };
await treina(1); ok("nasce no recomendado", (await js(`document.querySelectorAll(".tec.mudou").length`)) === 0);
/* camadas */
await t.poe("[data-camadas]", "3"); await espera(500); ok("camadas pela barra", (await com(`return P.filhos("${slm}").filter(n=>n.tipo==="atencao").length`)) === 3); await js(`document.activeElement.blur()`); await t.tecla("z", 2); await espera(400);
/* otimizador leva a taxa junto */
const taxa = await par("taxa"); await abre("otimizador"); await clica('[data-tec-op="otimizador"][data-valor="sgd"]'); await espera(200); ok("trocar o otimizador troca a taxa", (await par("taxa")) !== taxa && (await par("otimizador")) === "sgd", [taxa, await par("taxa")]); ok("fica marcado", (await t.texto(".receita summary")).includes("mudança")); await js(`document.querySelector(".receita").scrollIntoView()`); await foto("r1-sgd");
await clica('[data-tec-volta="otimizador"]'); await espera(200); ok("volta os dois", (await par("taxa")) === taxa && (await js(`document.querySelectorAll(".tec.mudou").length`)) === 0);
await abre("taxa"); await js(`(()=>{const i=document.querySelector('[data-tec-faixa="taxa"]');i.value=i.max;i.dispatchEvent(new Event("input",{bubbles:true}))})()`); await espera(200); ok("avisa do valor que estraga", await js(`!!document.querySelector('[data-tec="taxa"] .aviso-texto')`)); await foto("r2-aviso"); await clica("[data-tec-tudo]"); await espera(200); ok("volta tudo", (await par("taxa")) === taxa);
await abre("suaviza"); const ks = await js(`[...document.querySelectorAll("[data-tec]")].map(d=>d.dataset.tec)`); ok("as técnicas que têm alternativa", ks.length >= 9, ks);
await clica('[data-tec="otimizador"] summary'); await abre("otimizador"); await clica('[data-tec-op="otimizador"][data-valor="sgd"]'); await espera(300); await treina(2);
await clica("[data-comparar-versoes]"); await ate(`document.querySelector("#dialogo[open] table.compara")`); ok("compara as receitas", (await js(`document.querySelectorAll(".compara .difere").length`)) >= 2 && (await t.texto(".compara")).includes("SGD")); await foto("r3-comparar"); await t.tecla("Escape"); await espera(200);

/* prompt de sistema: o exemplo que estudou instruções */
ok("exemplo com instruções na galeria", await js(`(async()=>{const {cat}=await import("/js/projeto.js");return cat.exemplos.some(e=>(e.k||e.id||e[0])==="estilos")})()`)); await t.exemplo("estilos"); await espera(500);
const e = await t.cap("texto"); await com(`A.ir("${e}")`); await ate(`document.querySelector("[data-instrui]")`); await js(`document.querySelector(".prompt-slm").scrollIntoView()`); await foto("r4-prompt");
const lista = await js(`[...document.querySelectorAll("[data-instrui]")].map(b=>b.dataset.instrui)`); ok("oferece o que ele estudou", lista.length >= 2, lista);
await clica("[data-instrui]"); await espera(500); await clica("[data-testar-prompt]"); await ate(`document.querySelector(".com-sem")`); ok("com e sem, e diz se mudou", /mudou/.test(await t.texto("[data-saida]"))); await foto("r5-com-sem");
await t.poe("#p-prompt", "não formal zebra"); await espera(700); ok("avisa de negação e palavra desconhecida", (await js(`document.querySelectorAll("[data-analise] .aviso-texto").length`)) >= 1, await t.texto("[data-analise]")); ok("conta os tokens", (await t.texto("[data-analise]")).includes("tokens da janela")); await foto("r6-avisos");
t.fim();
