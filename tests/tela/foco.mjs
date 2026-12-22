/* O painel Resultados segue o bloco escolhido, o SLM gera com temperatura, top-k e top-p, e o espaço vetorial mostra antes e depois do treino. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${corpo}})()`);
const abas = () => js(`[...document.querySelectorAll('[data-painel=doca] [data-aba]')].map(b=>b.textContent).join()`), aba = () => js(`document.querySelector('[data-painel=doca] [data-aba][aria-selected=true]')?.textContent`), corpo = () => t.texto(".d-corpo");
/* Clique de verdade, no bloco ou no fundo. */
const clicaEm = async (x, y) => { await t.mouse("mousePressed", x, y); await t.mouse("mouseReleased", x, y); await espera(350); };
const noBloco = async (tipo) => { const s = await com(`return P.nos.find(n=>n.tipo==="${tipo}").id`); await com(`const {C}=await import("/js/canvas.js");C.mostrar("${s}")`); await espera(400); const [x, y] = await js(`(()=>{const e=document.querySelector('[data-no="${s}"],[data-id="${s}"]').getBoundingClientRect();return [e.x+e.width/2,e.y+24]})()`); await clicaEm(x, y); return s; };
const noFundo = async () => { const p = await js(`(()=>{const r=document.querySelector("#canvas").getBoundingClientRect();for(let y=r.y+20;y<r.bottom-20;y+=16)for(let x=r.x+20;x<r.right-20;x+=16){const e=document.elementFromPoint(x,y);if(e&&e.closest("#canvas")&&!e.closest("[data-no],[data-id],button,.fio,path"))return [x,y]}})()`); await clicaEm(...p); };

await js(`document.querySelector("#dialogo").close()`); await clica("[data-acao=executar]"); await espera(1500);
await noFundo();
ok("fundo do canvas: o projeto inteiro", (await abas()) === "Resultado,Conversa,Treino,Versões" && (await js(`document.querySelectorAll(".quadro section").length`)) > 3, await abas());
await foto("f1-geral");
await noBloco("tabela"); ok("dados: só os dados", (await abas()) === "Dados" && (await js(`document.querySelectorAll(".d-corpo tbody tr").length`)) === 50, await abas()); await foto("f2-dados");
await noBloco("textos"); ok("textos: o começo", (await abas()) === "Dados" && (await corpo()).includes("palavras"));
await noBloco("cap_tabela"); await ate(`document.querySelector(".d-corpo .ex-prova")`); ok("modelo de tabela: desempenho e versões", (await abas()) === "Desempenho,Versões" && (await corpo()).includes("prova final"), await abas()); await foto("f3-desempenho");
await noBloco("cap_serie"); await ate(`document.querySelector(".d-corpo .ex-prova svg")`); ok("previsão: o trecho da prova", (await abas()) === "Desempenho,Versões" && (await js(`!!document.querySelector(".d-corpo .ex-prova svg")`)));
await noBloco("escolher"); ok("decisão: só o resultado dela", (await abas()) === "Resultado" && (await js(`document.querySelectorAll(".quadro section").length`)) === 1, await abas()); await foto("f4-bloco");
await noBloco("cap_agente"); ok("agente: conversa e avaliações", (await abas()) === "Conversa,Avaliações" && (await js(`!!document.querySelector("#fala")`)), await abas());

/* SLM */
const slm = await noBloco("cap_texto"); await ate(`document.querySelector(".gerar")`);
ok("SLM: gerar, treino e versões", (await abas()) === "Gerar,Treino,Versões" && (await aba()) === "Gerar", await abas());
ok("sem conversa no SLM", !(await abas()).includes("Conversa"));
const poe = (k, v) => t.poe(`.d-corpo [data-am="${k}"]`, String(v)), gera = async () => { const n = await js(`document.querySelectorAll(".gerados .escrito").length`); await js(`document.querySelector(".gerar").requestSubmit()`); await ate(`document.querySelectorAll(".gerados .escrito").length>${n}`); return t.texto(".gerados .escrito p b"); };
await poe("temperatura", 0); ok("temperatura 0 desliga os cortes", await js(`document.querySelector('.d-corpo [data-am="top_k"]').disabled`));
const a = await gera(); ok("temperatura 0 repete", a.length > 3 && a === (await gera()), a.slice(0, 60));
await poe("temperatura", 2); const v = new Set(); for (let i = 0; i < 5; i++) v.add(await gera()); ok("temperatura alta varia", v.size > 1, v.size);
await poe("top_k", 1); ok("top-k 1 volta ao favorito", (await gera()) === a);
await t.poe(".d-corpo [data-comeco]", "Cliente: Ana"); await com(`const {avisar}=await import("/js/base.js");avisar("situacao");avisar("versoes")`); await espera(300);
ok("novidade do motor não apaga o que a pessoa escreveu", (await js(`document.querySelector(".d-corpo [data-comeco]").value`)) === "Cliente: Ana"); await foto("f5-gerar");
await clica('[data-painel=doca] [data-aba="treino"]'); await espera(700); ok("treino do SLM", (await aba()) === "Treino" && (await js(`!!document.querySelector(".d-corpo [data-curva] svg")`))); await foto("f6-treino");
await noBloco("cap_agente"); await noBloco("cap_texto"); ok("cada tipo lembra a sua aba", (await aba()) === "Treino");

/* executar com um bloco escolhido, e voltar */
await clica("[data-acao=executar]"); await espera(1500); ok("executar mostra o projeto", (await aba()) === "Resultado" && (await js(`document.querySelectorAll(".quadro section").length`)) > 3 && (await com(`return P.sel`)) === slm);
await clica("[data-voltar-foco]"); await espera(200); ok("volta ao bloco escolhido", (await abas()) === "Gerar,Treino,Versões");
await clica("[data-geral]"); await espera(200); ok("ver o projeto inteiro solta a escolha", (await com(`return P.sel`)) === null && (await abas()).startsWith("Resultado"));

/* peça vale pelo modelo dela */
await com(`const c=P.nos.find(n=>n.tipo==="cap_texto").id;A.ir(P.filhos(c).find(n=>n.tipo==="embedding").id)`); await espera(500); ok("peça mostra o modelo dela", (await abas()) === "Gerar,Treino,Versões"); await foto("f7-peca");
await com(`A.ir(P.nos.find(n=>n.tipo==="condutor").id)`); await espera(500); ok("peça do agente mostra a conversa", (await abas()) === "Conversa,Avaliações"); await foto("f8-agente");

/* espaço vetorial */
await t.explorar(slm); await clica('[data-ex="espaco"]'); await ate(`document.querySelector(".esp-viz")`); await espera(600);
const viz = () => js(`[...document.querySelectorAll(".esp-lado .esp-viz span")].slice(1,6).map(e=>e.textContent).join()`), depois = await viz(), quem = await t.texto(".esp-lado h3");
ok("fala em tokens, similaridade e distância", quem.includes("Tokens mais próximos") && (await t.texto(".esp-lado")).includes("Similaridade de cosseno")); await foto("f9-depois");
const soma = await js(`(()=>{const l=[...document.querySelectorAll(".esp-lado .esp-viz:not(.esp-cab)")].map(e=>[...e.querySelectorAll("em")].map(x=>parseFloat(x.textContent.replace(",",".").replace("−","-"))));return l.every(([a,b])=>Math.abs(a+b-1)<0.011)})()`); ok("distância é 1 menos a similaridade", soma);
await clica('[data-tempo="antes"]'); await espera(250); await foto("f10-meio"); await espera(3000); ok("antes do treino, outra vizinhança", (await viz()) !== depois && (await t.texto(".esp-lado h3")) === quem && (await t.texto(".esp-lado")).includes("acaso")); await foto("f11-antes");
await clica('[data-tempo="depois"]'); await espera(300); ok("e volta", (await viz()) === depois);

/* os cortes em Ver e na Conta */
await clica('[data-ex="ver"]'); await ate(`document.querySelector(".ex-lado [data-am]")`); await t.poe('.ex-lado [data-am="top_k"]', "2"); await espera(900);
ok("Ver risca quem saiu do sorteio", (await js(`document.querySelectorAll(".ex-lado .barra.cortada").length`)) === 5 && (await t.texto("[data-sobra]")).includes("entre 2 tokens")); await foto("f12-ver");
await js(`document.querySelector('[data-peca]').click()`); await espera(700); await clica('[data-ex="conta"]'); await espera(900); ok("Conta explica o corte", (await t.texto(".ex-area")).includes("Top-k 2") && (await t.texto(".ex-area")).includes("Logit")); await foto("f13-conta");
await t.poe('.ex-lado [data-am="temperatura"]', "0"); await espera(900); ok("Conta com temperatura 0", (await t.texto(".ex-area")).includes("não há sorteio")); await t.poe('.ex-lado [data-am="temperatura"]', "1"); await espera(500);
await t.tecla("Escape"); await espera(400); await t.tecla("F1"); await espera(300); await clica('[data-p="termos"]'); await espera(200); ok("glossário no manual", (await js(`document.querySelector("#dialogo").open`)) && (await t.texto("#dialogo article")).includes("Agent2Agent")); await foto("f14-termos");
t.fim();
