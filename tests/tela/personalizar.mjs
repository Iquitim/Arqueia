/* Personalizar o Transformer em um rascunho, treinar a arquitetura nova e comparar as duas versões. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir,mudou}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${corpo}})()`);
await js(`document.querySelector("#dialogo").close()`);
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Teste"}})).id)})()`); await espera(300);
await com(`A.acrescentar("cap_texto")`); await espera(400); const slm = await com(`return P.sel`);
await clica("[data-personalizar]"); await espera(300); ok("sem dados, explica e não abre", !(await js(`document.querySelector(".pz")`)) && (await t.texto("#recado")).includes("Traga os dados"));
await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`); await clica('[data-tamanho="pequeno"]'); await com(`P.no("${slm}").params.passos=100;mudou();await garantir()`); await espera(400);
await com(`A.treinar("${slm}")`); await ate(`(async()=>{const {S}=await import("/js/estado.js");return S.sit["${slm}"]?.uso===1})()`, 60000); await espera(400);
const desenho = () => com(`return JSON.stringify([P.filhos("${slm}").map(n=>[n.tipo,n.params]),P.fiosDentro("${slm}").length])`), antes = await desenho(), partes = () => js(`document.querySelectorAll(".pz-camada").length`), conferiu = async () => { await espera(200); await ate(`document.querySelector(".pz-conta")||document.querySelector(".pz .problema")`); await espera(150); };
await com(`A.personalizar("${slm}")`); await ate(`document.querySelector(".pz-conta")`); await foto("p1-aberto");
ok("parte do canvas, sem diferenças", (await t.texto(".pz .ex-lado")).includes("Nenhuma") && (await js(`document.querySelector("[data-usa-r]").disabled`)));
const n0 = await partes(); await clica("[data-mais-camada]"); await conferiu(); ok("acrescenta uma camada", (await partes()) === n0 + 1); ok("mostra o que mudou em parâmetros", (await t.texto(".pz-conta")).includes("era")); ok("diz que precisa de treino", (await t.texto(".pz .ex-lado")).includes("precisa de treino")); await foto("p2-camada");
await clica('[data-acao-g="copia"]'); await conferiu(); ok("duplica", (await partes()) === n0 + 2); await clica('.pz-camada [data-acao-g="tira"]'); await conferiu(); ok("remove", (await partes()) === n0 + 1);
await clica("[data-desfaz-r]"); await espera(200); ok("desfaz no rascunho", (await partes()) === n0 + 2);
const camadas = async () => parseInt(await t.texto(".pz-conta-c output"), 10), c0 = await camadas(); await foto("p2-menos");
await clica("[data-menos-camada]"); await conferiu(); ok("o menos tira uma camada", (await camadas()) === c0 - 1); await clica("[data-mais-camada]"); await conferiu(); ok("e o mais devolve", (await camadas()) === c0);
for (let i = 0; i < 12; i++) await js(`document.querySelector("[data-menos-camada]:not(:disabled)")?.click()`); await conferiu();
ok("para em uma camada", (await camadas()) === 1 && (await js(`document.querySelector("[data-menos-camada]").disabled`)) && !(await js(`document.querySelector(".pz .problema")`)));
await clica("[data-mais-camada]"); await conferiu(); await js(`document.activeElement.blur()`); await t.tecla("Delete"); await conferiu(); ok("Delete também tira", (await camadas()) === 1);
for (const q of ["classico", "atual", "sem"]) { await clica(`[data-partida="${q}"]`); await conferiu(); ok(`ponto de partida ${q} é válido`, !(await js(`document.querySelector(".pz .problema")`)) && !(await js(`document.querySelector("[data-treina-r]").disabled`)), await t.texto(".pz .problema")); await foto(`p3-${q}`); }
await clica('[data-partida="atual"]'); await conferiu();
ok("o canvas não mudou", (await desenho()) === antes);
/* combinação que não funciona, com conserto */
await js(`document.querySelector('.tf-peca.rosa').click()`); await espera(100);
await js(`(async()=>{const i=document.querySelector('.pz-peca input[type=range],.pz-peca select');})()`); await foto("p4-peca");
await t.tecla("Escape"); await espera(300); ok("sair com rascunho pergunta", await js(`document.querySelector("#dialogo").open`)); await clica("[data-nao]"); await espera(200); ok("continua aberto", await js(`!!document.querySelector(".pz")`));
await clica("[data-treina-r]"); await ate(`document.querySelector("#dialogo.comparar table")`, 90000); await espera(400);
ok("treina e compara as duas versões", (await t.texto("#dialogo-titulo")).includes("Comparar") && (await js(`document.querySelectorAll("#dialogo .grafico polyline").length`)) === 4 && (await t.texto("#dialogo")).includes("Desenho:")); await foto("p5-comparar");
ok("o fluxo segue com a versão de antes", await com(`return S.sit["${slm}"].uso===1&&S.sit["${slm}"].salva===2`));
await t.tecla("Escape"); await espera(200); await com(`document.activeElement.blur()`); await t.tecla("z", 2); await espera(500); ok("Ctrl+Z devolve o desenho", (await desenho()) === antes);
/* na aba Versões */
await com(`A.ir("${slm}");A.aba("versoes")`); await ate(`document.querySelector("[data-comparar]")`); await clica("[data-comparar]"); ok("Comparar também em Versões", await ate(`document.querySelector("#dialogo[open] table.compara")`)); await t.tecla("Escape");
await t.explorar(slm); await ate(`document.querySelector("[data-personaliza]")`); await clica("[data-personaliza]"); ok("Explorar leva a Personalizar", await ate(`document.querySelector(".pz-conta")`)); await t.tecla("Escape"); await espera(200); ok("sem mudanças, sai direto", !(await js(`document.querySelector(".pz")`)));
t.fim();
