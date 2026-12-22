/* O núcleo do agente: escolher, ensinar, ver as chances, corrigir e trocar. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir}=await import("/js/estado.js"),{A,C}=await import("/js/canvas.js");${corpo}})()`);
const det = () => t.texto("[data-painel=detalhes]"), marcado = (s) => js(`document.querySelector('${s}[aria-pressed=true]')?.textContent`);
const pronto = (cap, ms = 60000) => ate(`(async()=>{const {S}=await import("/js/estado.js");return !!S.sit["${cap}"]?.salva})()`, ms);
await js(`document.querySelector("#dialogo").close()`);

/* ------------------------------------------------ núcleo do agente */
await t.exemplo("central"); const ag = await t.cap("agente"); await com(`A.ir("${ag}")`); await espera(600);
ok("o exemplo já tem núcleo", (await t.texto(".nucleo-agente")).includes("Decisor") && (await js(`document.querySelector('[data-no="${ag}"]').textContent`)).includes("Núcleo: Decisor"));
ok("fio do núcleo em destaque", (await js(`document.querySelectorAll(".fio.nucleo").length`)) === 1);
ok("prompt de sistema à vista, com a verdade sobre o SLM", (await det()).includes("Prompt de sistema") && (await det()).includes("não lê estas instruções")); await foto("s5-agente");
await clica('[data-painel=detalhes] [data-aba="conversa"]'); await espera(500);
const fala = async (x) => { const n = await js(`document.querySelectorAll(".fala.ele").length`); await t.poe("#fala", x); await js(`document.querySelector("#fala-form").requestSubmit()`); await ate(`document.querySelectorAll(".fala.ele").length>${n}&&!document.querySelector(".pensando")`); await espera(500); };
await fala("qual a ordem das visitas de hoje?"); ok("mostra a chance de cada opção", (await js(`document.querySelectorAll(".decisao .barra").length`)) === 5 && (await t.texto(".decisao")).includes("Rota do dia")); ok("a resposta começa à vista do pedido", await js(`(()=>{const f=document.querySelector("#falas").getBoundingClientRect(),e=[...document.querySelectorAll(".fala.eu")].at(-1).getBoundingClientRect();return e.top>=f.top-1&&e.bottom<=f.bottom})()`)); await foto("s6-conversa");
await fala("blá xyz qwerty"); ok("na dúvida, pergunta", (await js(`document.querySelectorAll(".fala.ele:last-of-type [data-escolhe]").length`)) > 3 && (await t.texto("#falas")).includes("Não tenho certeza")); await foto("s7-duvida");
const op = await js(`(()=>{const b=[...document.querySelectorAll("[data-escolhe]")].filter(b=>b.dataset.opcaoDe==="Rota do dia"&&!b.closest(".corrige"))[0]||[...document.querySelectorAll('[data-opcao-de="Rota do dia"]')].at(-1);b.click();return b.dataset.opcaoDe})()`);
await ate(`document.querySelector("[data-reensina]")`); await espera(400); ok("a escolha vira exemplo", (await t.texto("#falas")).includes("agora é um exemplo de Rota do dia") && (await t.texto("#falas")).includes("Você escolheu Rota do dia"), op); await foto("s8-correcao");
await clica("[data-reensina]"); const dec = await com(`return P.nucleo("${ag}").id`); await ate(`(async()=>{const {S}=await import("/js/estado.js"),s=S.sit["${dec}"];return s.salva===2&&s.uso===2})()`, 60000); ok("treina de novo e passa a usar", await com(`return S.sit["${dec}"].uso===2`));
await fala("blá xyz qwerty"); ok("aprendeu a correção", (await js(`[...document.querySelectorAll(".decisao")].at(-1).textContent`)).includes("escolheu Rota do dia"));

/* algo novo ligado: ele avisa e aprende */
await com(`P.nos.find(n=>n.tipo==="dimensionar").nome="Equipe da noite";const {mudou}=await import("/js/estado.js");mudou();await garantir();A.ir("${ag}")`); await espera(700);
ok("avisa o que falta ensinar", (await t.texto(".nucleo-agente")).includes("Equipe da noite") && (await js(`document.querySelector('[data-selo="${ag}"]').textContent`)) === "Falta ensinar"); await foto("s9-falta");
await clica("[data-completa]"); await ate(`(async()=>{const {S}=await import("/js/estado.js");return S.sit["${ag}"].nucleo.faltam.length===0})()`, 60000); ok("completa e treina com um clique", await com(`return S.sit["${ag}"].nucleo.faltam.length===0`));

/* decidir, sem o agente */
await com(`A.ir("${dec}")`); await espera(400); await clica('[data-painel=doca] [data-aba="gerar"]'); await ate(`document.querySelector(".gerar")`);
ok("a aba do decisor é Decidir", (await t.texto('[data-painel=doca] [data-aba="gerar"]')) === "Decidir" && !(await js(`document.querySelector(".gerar [data-am]")`)));
await js(`document.querySelector(".gerar").requestSubmit()`); await ate(`document.querySelector(".gerados .barra")`); ok("decide com as chances", (await js(`document.querySelectorAll(".gerados .barra").length`)) >= 5); await foto("s10-decidir");
await t.explorar(dec); await ate(`document.querySelector(".ex-lado .barra")`); ok("Explorar sem escrever nem sorteio", (await js(`[...document.querySelectorAll("[data-ex]")].map(b=>b.textContent).join()`)) === "Ver,Conta,Espaço" && !(await js(`document.querySelector(".ex-lado [data-am]")`))); await foto("s11-explorar"); await t.tecla("Escape"); await espera(300);

/* sem núcleo, e um novo */
await com(`P.fios=P.fios.filter(f=>f.de!=="${dec}");P.nos=P.nos.filter(n=>n.id!=="${dec}"&&n.pai!=="${dec}"&&n.tipo!=="decisoes");const {mudou}=await import("/js/estado.js");mudou();await garantir();A.ir("${ag}")`); await espera(700);
ok("sem núcleo: só regras, sem IA", (await t.texto(".nucleo-agente")).includes("Só regras, sem IA") && (await js(`document.querySelector('[data-selo="${ag}"]').textContent`)) === "Só regras"); await foto("s12-regras");
await clica("[data-cria-decisor]"); await ate(`(async()=>{const {S}=await import("/js/estado.js");return !!S.sit["${ag}"].nucleo?.pronto})()`, 90000); await espera(800);
ok("cria o SLM que decide com um clique", await com(`const q=P.nucleo("${ag}");return !!q&&S.sit["${ag}"].nucleo.pronto&&!S.sit["${ag}"].nucleo.faltam.length`)); await js(`document.querySelector("[data-acao=tudo]").click()`); await espera(500); await foto("s13-criado");
await com(`A.ir("${ag}")`); await espera(300); await clica("[data-usa-llm]"); await espera(1500); ok("LLM toma o lugar do SLM", await com(`return P.nucleo("${ag}").tipo==="llm"&&P.ligados("${ag}").filter(n=>n.tipo==="llm"||P.decide(n)).length===1`)); ok("o LLM fala pelo agente", (await js(`document.querySelector("[data-painel=doca] [data-aba][aria-selected=true]")?.textContent`)) === "Conversa"); await foto("s14-llm");
t.fim();
