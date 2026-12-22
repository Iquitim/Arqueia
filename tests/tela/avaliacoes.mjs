/* Gostei e Não gostei, a aba Avaliações, levar para o treino e o aviso ao salvar. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js");${corpo}})()`);
await js(`document.querySelector("#dialogo").close()`); await t.exemplo("central");
const ag = await t.cap("agente"); await com(`A.ir("${ag}")`); await espera(300);
const aba = (q) => com(`A.aba("${q}","${ag}")`), itens = () => com(`return (await api("/projetos/"+P.id+"/agente/${ag}/avaliacoes")).itens`);
await aba("avaliacoes"); await ate(`document.querySelector("[data-vai-conversa]")`); ok("vazia, diz o que fazer", true); await foto("a0-vazia"); await clica("[data-vai-conversa]"); await ate(`document.querySelector("#fala")`);
const fala = async (x) => { const n = await js(`document.querySelectorAll(".fala.ele").length`); await t.poe("#fala", x); await js(`document.querySelector("#fala-form").requestSubmit()`); await ate(`document.querySelectorAll(".fala.ele").length>${n}&&!document.querySelector(".pensando")`); await espera(400); };
await fala("qual a ordem das visitas de hoje?"); await clica('[data-sim="true"]'); await ate(`document.querySelector('[data-sim="true"][aria-pressed="true"]')`);
ok("Gostei com um clique", (await itens())[0]?.gostou === true); await clica('[data-sim="true"]'); await ate(`!document.querySelector('[data-avalia][aria-pressed="true"]')`); ok("outro clique desfaz", (await itens()).length === 0); await clica('[data-sim="true"]'); await espera(300);
await fala("quem dirige a van azul?"); const ultimo = (s) => js(`[...document.querySelectorAll('${s}')].at(-1).click()`);
await ultimo('[data-sim="false"]'); await ate(`document.querySelector(".av-form")`); ok("Não gostei já guarda e abre o que faltou", (await itens())[0].gostou === false); await foto("a1-nao-gostei");
await clica('[data-motivo="bloco"]'); await espera(100); ok("pede o bloco certo", (await js(`document.querySelectorAll('[data-av="certo_bloco"] option').length`)) > 3); await t.poe('[data-av="certo_bloco"]', "Rota do dia"); await foto("a2-bloco");
await clica('[data-motivo="resposta"]'); await t.poe('[data-av="certa_resposta"]', "É o Bruno."); ok("diz que o texto não ensina o SLM", (await t.texto(".av-form")).includes("não ensina o SLM")); await clica('[data-motivo="bloco"]'); await js(`document.querySelector(".av-form").requestSubmit()`); await ate(`!document.querySelector(".av-form")`);
ok("guarda só o motivo escolhido", await itens().then(([a]) => a.certo_bloco === "Rota do dia" && !a.certa_resposta && a.motivo === "bloco"));
for (const p of ["preciso saber da rota", "me diga quantas pessoas chamo amanhã", "como fica o caminho de hoje"]) { await fala(p); await ultimo('[data-sim="true"]'); await espera(250); }
await aba("avaliacoes"); await ate(`document.querySelectorAll(".avaliacoes tbody tr").length===5`); await foto("a3-aba"); ok("a aba mostra todas", true);
await clica('[data-filtro="nao"]'); await espera(100); ok("filtra", (await js(`document.querySelectorAll(".avaliacoes tbody tr").length`)) === 1);
await clica("[data-edita]"); await espera(100); ok("edita na linha", !!(await js(`!!document.querySelector(".av-edita .av-form")`))); await foto("a4-edita"); await t.poe('[data-av="certo_bloco"]', "Rota do dia"); await js(`document.querySelector(".av-form").requestSubmit()`); await ate(`!document.querySelector(".av-form")`);
await clica('[data-filtro="todas"]'); await espera(100); await clica("[data-exclui]"); await ate(`document.querySelectorAll(".avaliacoes tbody tr").length===4`); ok("exclui, com Desfazer", (await t.texto("#recado")).includes("Desfazer")); await js(`document.querySelector("#recado button").click()`); ok("Desfazer traz de volta", await ate(`document.querySelectorAll(".avaliacoes tbody tr").length===5`));
const arq = () => com(`return P.fonteDe(P.nucleo("${ag}").id).params.arquivo`), a0 = await arq(); await clica("[data-leva]"); await ate(`document.querySelector("[data-leva]")?.disabled&&document.querySelector("[data-leva]").textContent.includes("já foram")`);
ok("levar muda os exemplos, e não treina sozinho", (await arq()) !== a0 && (await itens()).every((a) => a.usado || !a.certo) && (await com(`return !S.sit[P.nucleo("${ag}").id].salva`)), JSON.stringify(await itens().then((l) => l.map((a) => [a.usado, a.certo, a.prova])))); await foto("a5-levadas");
await js(`document.activeElement.blur()`); await t.tecla("z", 2); await espera(900); ok("Ctrl+Z devolve as avaliações", (await arq()) === a0 && (await ate(`!document.querySelector("[data-leva]")?.disabled`))); await clica("[data-leva]"); await ate(`document.querySelector("[data-treina-av]")`, 5000);
await clica("[data-treina-av]"); ok("treina e passa a usar", await ate(`(async()=>{const {P}=await import("/js/projeto.js"),{S}=await import("/js/estado.js"),s=S.sit[P.nucleo("${ag}").id];return s.uso===2&&s.salva===2})()`, 90000)); await aba("avaliacoes"); await espera(700); ok("com poucos pedidos, diz que é cedo", (await t.texto(".avaliacoes")).includes("ainda é cedo")); await foto("a6-treinado");
/* salvar avisa uma vez */
await com(`window.sv=(await import("/js/arquivo.js")).salvar()`); await ate(`document.querySelector("#dialogo").open`); ok("salvar avisa que as avaliações vão junto", (await t.texto("#dialogo")).includes("5 avaliações")); await foto("a7-salvar"); await clica("[data-nao]"); await espera(200);
/* com LLM, exemplos no prompt */
await com(`A.ir("${ag}")`); await espera(200); await clica("[data-usa-llm]"); await espera(900); await aba("avaliacoes"); ok("com LLM, a opção nasce desligada e mostra o custo", (await ate(`document.querySelector("[data-exemplos-llm]")`)) && !(await js(`document.querySelector("[data-exemplos-llm]").checked`))); await foto("a8-llm");
await clica("[data-exemplos-llm]"); await espera(300); ok("liga", await com(`return P.no("${ag}").params.exemplos===true`));
t.fim();
