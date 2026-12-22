/* Treino pela tela: treinar, acompanhar, pausar, continuar, usar a versão nova. E as ferramentas de modelo rápido. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, foto, espera, tecla } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,atual}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js");${corpo}})()`);
const ateQue = async (corpo, ms = 30000) => { for (let i = 0; i < ms / 100; i++) { if (await com(`return ${corpo}`)) return true; await espera(100); } return false; };
await tecla("Escape");
await t.exemplo("licao");
const c = await t.cap("texto"), estado = `S.treinos["${c}"]?.estado`;
await com(`P.no("${c}").params.passos=400;const {mudou}=await import("/js/estado.js");mudou();A.ir("${c}")`); await espera(900); await foto("t1-antes");
await clica("[data-painel=detalhes] [data-treinar]");
ok("treino começa", await ateQue(`${estado}==="executando"&&S.treinos["${c}"].passo>30`)); await foto("t2-treinando");
const lentos = await com(`const v=[];for(let i=0;i<40;i++){const a=performance.now();await api("/projetos/"+P.id+"/modelos");v.push(performance.now()-a);await new Promise(r=>setTimeout(r,25))}v.sort((a,b)=>a-b);return [v[20],v[37]].map(x=>+x.toFixed(1))`);
ok("API responde rápido durante o treino", lentos[1] < 100, `mediana ${lentos[0]} ms, quase pior ${lentos[1]} ms`);
await clica("[data-painel=detalhes] [data-pausar]"); ok("pausa", await ateQue(`${estado}==="pausado"`)); await espera(300); await foto("t3-pausado");
const p = await com(`return S.treinos["${c}"].passo`);
await clica("[data-painel=detalhes] [data-treinar]"); ok("continua de onde parou", await ateQue(`["concluído"].includes(${estado})`, 60000), `do passo ${p}`); await espera(500); await foto("t4-pronto");
await clica('[data-aba="versoes"]'); await espera(400); await foto("t5-versoes");
ok("o bloco mostra a nota da versão nova", /acerta/.test(await js(`[...document.querySelectorAll(".bloco,.capsula")].map(b=>b.textContent).join(" ")`)) && !/ainda não aprendeu/.test(await t.texto("#canvas")));
ok("duas versões", (await com(`return (await api("/projetos/"+P.id+"/modelos/${c}/versoes")).length`)) === 2);
/* cápsula do agente e modelo rápido */
await t.exemplo("central"); const ag = await t.cap("agente"), tab = await t.cap("tabela");
await com(`A.alternar("${ag}")`); await espera(500); await foto("t6-agente-aberto"); await com(`A.alternar("${ag}");A.ir("${tab}")`); await espera(300);
await js(`[...document.querySelectorAll("[data-painel=detalhes] button")].find(b=>b.textContent.includes("Testar todos")).click()`); await espera(4000); await foto("t7-testar"); await tecla("Escape");
await com(`A.alternar("${tab}")`); await espera(300);
const antes = await com("return P.nos.length"); await com(`A.acrescentar("escala")`); await espera(900); await foto("t8-peca"); ok("peça entra na cápsula", (await com("return P.nos.length")) === antes + 1);
await tecla("z", 2); await espera(500); ok("desfazer tira a peça", (await com("return P.nos.length")) === antes);
const dado = await com(`return P.nos.find(n=>n.tipo==="tabela").id`); await com(`A.ir("${dado}")`); await espera(400);
await js(`[...document.querySelectorAll("[data-painel=detalhes] button")].find(b=>b.textContent.includes("Abrir dados")).click()`); ok("Detalhes abre os dados", await t.ate(`document.querySelector(".janela .jn-resumo")?.textContent`)); await espera(400); await foto("t9-dados"); await clica(".janela [data-fecha]");
/* arrumação lembrada */
await js(`(async()=>{(await import("/js/paineis.js")).mover("doca","direita")})()`); await t.cdp("Page.reload"); await espera(500); await t.ate(`document.body?.dataset.pronto==="1"`);
ok("painéis lembrados ao reabrir", (await js(`document.querySelector("[data-painel=doca]").dataset.lugar`)) === "direita"); await espera(400); await foto("t10-reaberto");
await t.tela(1000, 640); await espera(400); await foto("t11-pequena");
t.fim();
