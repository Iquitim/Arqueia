/* Equipes: montar só com o mouse, conversar, ver a linha do tempo, rodar de novo, provar e consertar. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light", servidor: "servir_equipe.py" }), { js, ok, clica, ate, foto, espera, arrasta, centro } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir}=await import("/js/estado.js"),{A,C}=await import("/js/canvas.js");${corpo}})()`);
const id = (tipo) => com(`return P.nos.find((n)=>n.tipo==="${tipo}")?.id`), fios = (cap) => com(`return P.fiosDentro("${cap}").map((f)=>P.nomeDe(P.no(f.de))+">"+P.nomeDe(P.no(f.para))).sort().join(" ")`);
const daLista = async (tipo, x, y) => { await js(`document.querySelector('[data-tipo="${tipo}"]').closest("details").open=true;document.querySelector('[data-tipo="${tipo}"]').scrollIntoView({block:"center"})`); await arrasta(await centro(`[data-tipo="${tipo}"]`), [x, y]); await espera(300); };
await js(`document.querySelector("#dialogo[open]")?.close()`);

/* CA-94: um supervisor com dois agentes, só com o mouse. */
await daLista("cap_agente", 760, 470); const chefe = await com(`return P.sel`);
ok("um agente novo não se liga sozinho aos outros agentes", await com(`return !P.fios.some((f)=>P.no(f.de).tipo==="cap_agente")`));
if (!await com(`return P.nucleo("${chefe}")?.id==="modelo"`)) await arrasta(await centro('[data-sai="modelo"]'), await centro(`[data-entra="${chefe}"]`));
ok("o LLM virou o núcleo dele", await com(`return P.nucleo("${chefe}")?.id==="modelo"`));
await daLista("cap_equipe", 900, 180); const eq = await id("cap_equipe");
ok("a equipe nasce com os três agentes", await com(`return P.membros("${eq}").length`) === 3);
ok("quem tem o LLM é o chefe, e os outros o atendem", await fios(eq) === "Agente>Resposta Escala>Agente Pedido>Agente Vendas>Agente", await fios(eq));
await espera(700); await foto("e0-montada");
await clica(`[data-abrir="${eq}"]`); await espera(500); await foto("e1-aberta");
await clica(".p-corpo [data-aba=conversa]"); await ate(`document.querySelector("#fala")`);
await t.poe("#fala", "quantas caixas e quantas pessoas?"); await js(`document.querySelector("#fala-form").requestSubmit()`);
ok("o canvas mostra quem trabalha", await ate(`document.querySelector(".bloco.peca.pulsa")`, 8000)); await foto("e2-trabalhando");
await ate(`document.querySelector(".fala.ele")`); await espera(400);
const disse = await t.texto(".fala.ele"); ok("a resposta usa os dois", /10/.test(disse) && /12/.test(disse), disse.slice(0, 160)); await foto("e3-respondeu");
ok("a conversa diz quem trabalhou", (await js(`document.querySelectorAll(".lt-resumo li").length`)) === 3);
ok("ninguém fica pulsando depois", !await js(`!!document.querySelector(".pulsa")`));

/* Linha do tempo */
await clica(".lt-resumo [data-passo='1']"); await espera(500);
ok("o passo abre na linha do tempo", await js(`document.querySelectorAll(".lt-passo[open]").length`) === 1); await foto("e4-linha");
await clica(".lt-passo[open] [data-avalia][data-sim=true]"); await ate(`document.querySelector(".lt-passo[open] [data-avalia][aria-pressed=true]")`, 6000);
ok("gostei de um passo fica com o agente dele", await com(`const {api}=await import("/js/base.js");return (await api("/projetos/"+P.id+"/agente/a0/avaliacoes")).itens.length`) === 1);
await clica(".lt-passo[open] [data-refaz]"); await ate(`document.querySelectorAll(".lt-pedido").length===2`); await ate(`!document.querySelector(".lt-estado.fazendo")`); await espera(400);
ok("rodar de novo cria outra corrida", (await js(`document.querySelectorAll(".lt-pedido").length`)) === 2);

/* Formas */
await com(`P.sel="${eq}";A.selecionou()`); await espera(300);
await clica('[data-opcao=forma][data-valor=sequencia]'); await espera(500); ok("sequência refaz os fios", await fios(eq) === "Agente>Vendas Escala>Resposta Pedido>Agente Vendas>Escala", await fios(eq)); await foto("e5-sequencia");
await clica('[data-opcao=forma][data-valor=passagem]'); await espera(500); ok("passagem liga ida e volta", (await fios(eq)).includes("Agente>Escala") && (await fios(eq)).includes("Escala>Agente")); await foto("e6-passagem");
await clica('[data-opcao=forma][data-valor=sequencia]'); await espera(200); await clica('[data-opcao=forma][data-valor=grafo]'); await com(`C.enquadrar(["${eq}"],false)`); await espera(500);
const volta = await com(`const m=P.membros("${eq}");return [m.find((q)=>P.nomeDe(q)==="Escala").id,m.find((q)=>P.nomeDe(q)==="Vendas").id]`);
await arrasta(await centro(`[data-sai="${volta[0]}"]`), await centro(`[data-entra="${volta[1]}"]`));
ok("no grafo, a volta nasce com limite", await com(`return P.fios.find((f)=>f.de==="${volta[0]}"&&f.para==="${volta[1]}")?.voltas`) === 3);
await com(`P.selFio=P.fios.findIndex((f)=>f.de==="${volta[0]}"&&f.para==="${volta[1]}");P.sel=null;A.selecionou()`); await espera(300);
await t.poe("#fio-op", "contem"); await espera(200); await t.poe("#fio-valor", "refazer"); await espera(600); ok("o fio diz a condição", (await js(`[...document.querySelectorAll(".fio-diz")].map((q)=>q.textContent).join("|")`)).includes("contém “refazer”, até 3×")); await foto("e7-grafo");
ok("os rótulos dos fios não se cobrem", await js(`(()=>{const l=[...document.querySelectorAll(".fio-diz")].map((q)=>q.getBoundingClientRect());return l.every((a,i)=>l.every((b,j)=>j<=i||a.right<=b.left||b.right<=a.left||a.bottom<=b.top+3||b.bottom<=a.top+3))})()`));
ok("falta um caminho “senão”, e a tela avisa", await ate(`[...document.querySelectorAll(".capsula .selo")].some((q)=>q.textContent.includes("aviso"))`, 6000));

/* Sair e voltar */
await com(`P.selFio=null;P.sel="${eq}";A.selecionou()`); await espera(200); await clica("[data-sai-equipe]"); await espera(300);
ok("tirar da equipe não apaga o agente", await com(`return P.membros("${eq}").length===2 && P.capsulas().filter((c)=>c.tipo==="cap_agente").length===3`));
await t.tecla("z", 2); await espera(300); ok("Ctrl+Z devolve o lugar dele", await com(`return P.membros("${eq}").length`) === 3);

/* Prova */
await clica('[data-opcao=forma][data-valor=supervisor]'); await com(`A.aba("prova","${eq}")`); await ate(`document.querySelector("[data-mais]")`);
await clica("[data-mais]"); await t.poe("[data-pv=pedido]", "quantas caixas e quantas pessoas?"); await t.poe("[data-pv=esperado]", "10; 12"); await espera(200);
await clica("[data-roda]"); ok("a prova termina e dá um veredito", await ate(`document.querySelector(".pv-saiu")`, 15000), await t.texto(".pv-saiu h3")); await espera(300); await foto("e8-prova");

/* Fio direto entre dois agentes */
await com(`A.remover("${eq}")`); await espera(300); await com(`C.enquadrar(null)`); await espera(500);
await arrasta(await centro('[data-sai="a0"]'), await centro('[data-entra="a1"]')); await espera(700);
ok("um agente se liga a outro, e o fio diz a relação", (await t.texto(".fio-diz")) === "consultado por"); await com(`P.selFio=P.fios.findIndex((f)=>f.de==="a0"&&f.para==="a1");P.sel=null;A.selecionou()`); await espera(300); await foto("e9-direto");
await clica("[data-rel=depois]"); await espera(300); ok("a relação muda em um clique", (await t.texto(".fio-diz")) === "depois");
t.fim();
