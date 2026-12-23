/* Sei, estou em dúvida e não sei; e a versão nova que é pior não entra em uso. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir,atualizar}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js");${corpo}})()`);
await js(`document.querySelector("#dialogo").close()`); await t.exemplo("central");
const ag = await t.cap("agente"); await com(`A.ir("${ag}")`); await espera(300); await com(`A.aba("conversa","${ag}")`); await ate(`document.querySelector("#fala")`);
const fala = async (x) => { const n = await js(`document.querySelectorAll(".fala.ele").length`); await t.poe("#fala", x); await js(`document.querySelector("#fala-form").requestSubmit()`); await ate(`document.querySelectorAll(".fala.ele").length>${n}&&!document.querySelector("#fala").disabled`); await espera(200); };
const ultima = (s) => js(`[...document.querySelectorAll("${s}")].at(-1)?.innerText || ""`);
await fala("qual a ordem das visitas?"); ok("sabe", (await ultima(".decisao")).includes("escolheu Rota do dia"));
await fala("qual a receita de bolo de cenoura?"); ok("não sabe, e diz", (await ultima(".decisao")).includes("não sabe responder") && (await ultima(".fala.ele")).includes("Não sei responder")); await foto("b0-nao-sei");
await fala("o trajeto do furgão xpto zanzibar"); ok("em dúvida, mostra as opções", (await ultima(".decisao")).includes("em dúvida") && (await js(`[...document.querySelectorAll(".fala.ele")].at(-1).querySelectorAll("[data-escolhe]").length`)) > 3); await foto("b1-duvida");
await com(`const o=P.nos.find((n)=>n.tipo==="condutor");A.ir(o.id)`); await espera(400); ok("dá para acrescentar palavras do assunto", (await js(`document.body.innerText`)).includes("Palavras do assunto"));
t.fim();
