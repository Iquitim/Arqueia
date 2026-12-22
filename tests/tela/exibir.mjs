/* O menu Exibir: teclado, marcas, etiquetas, minimapa, grade, fios retos e Organizar o fluxo. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera, tecla } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S}=await import("/js/estado.js"),{A,C}=await import("/js/canvas.js"),{E,preferir}=await import("/js/preferencias.js");${corpo}})()`);
const seta = async (k) => { await t.cdp("Input.dispatchKeyEvent", { type: "keyDown", key: k, windowsVirtualKeyCode: { ArrowDown: 40, ArrowUp: 38, ArrowLeft: 37, ArrowRight: 39 }[k] }); await t.cdp("Input.dispatchKeyEvent", { type: "keyUp", key: k }); await espera(60); };
const foco = () => js(`document.activeElement.textContent`);
await js(`document.querySelector("#dialogo").close()`); await t.exemplo("central"); await espera(600);
ok("nasce com fios retos", (await com(`return E.fios`)) === "retos" && !(await js(`[...document.querySelectorAll(".fios.fora .fio")].some(f=>f.getAttribute("d").includes("C"))`)));
await foto("e1-retos");

/* fios retos não entram em blocos que não são os seus */
const batidas = () => com(`let n=0;const cs=P.nos.filter(x=>!x.pai).map(x=>({id:x.id,...P.posicao(x),...P.tamanho(x)}));P.fios.forEach((f,i)=>{if(P.no(f.de).pai)return;const p=document.querySelector('[data-fio="'+i+'"]'),L=p.getTotalLength();for(let k=0;k<L;k+=4){const q=p.getPointAtLength(k);if(cs.some(c=>c.id!==f.de&&c.id!==f.para&&q.x>c.x+1&&q.x<c.x+c.l-1&&q.y>c.y+1&&q.y<c.y+c.a-1)){n++;break}}});return n`);
ok("nenhum fio passa por cima de bloco", (await batidas()) === 0, await batidas());

await js(`document.querySelector("[data-acao=exibir]").focus()`); await clica("[data-acao=exibir]"); await espera(150); await foto("e2-menu");
ok("sem Tema, que já está no alto", !(await js(`[...document.querySelectorAll(".menu button span")].some(s=>s.textContent==="Tema")`)));
ok("abre com o foco no primeiro item", (await foco()).startsWith("Fios"));
await seta("ArrowRight"); ok("seta abre as opções ao lado", (await js(`document.querySelectorAll(".menu").length`)) === 2 && (await foco()) === "Retos"); await foto("e3-lado");
const cheios = () => js(`[...document.querySelectorAll(".menu .marca-r")].filter(i=>getComputedStyle(i,"::after").content!=="none").map(i=>i.nextElementSibling.textContent).join()`);
ok("só o que está em uso aparece marcado", (await cheios()) === "Retos", await cheios());
await seta("ArrowDown"); await js(`document.activeElement.click()`); await espera(200);
ok("escolhe curvos", (await com(`return E.fios`)) === "curvos" && !(await js(`document.querySelector(".menu")`)) && (await js(`[...document.querySelectorAll(".fios.fora .fio")].some(f=>f.getAttribute("d").includes("C"))`))); await foto("e4-curvos");
await com(`preferir("fios","retos")`);
await clica("[data-acao=exibir]"); await espera(100);
const item = (nome) => js(`[...document.querySelectorAll(".menu button")].find(b=>b.querySelector("span").textContent===${JSON.stringify(nome)}).click()`);
for (const n of ["Tempo em cada bloco", "Parâmetros dos SLMs", "Contador de tokens do agente"]) await item(n);
ok("ligar não fecha o menu, e a marca muda", (await js(`document.querySelectorAll('.menu [aria-checked="true"]').length`)) === 5); await foto("e5-marcas"); await tecla("Escape"); await espera(150);
ok("Esc fecha e devolve o foco", (await js(`document.activeElement.dataset.acao`)) === "exibir" && !(await js(`document.querySelector(".menu")`)));
await clica("[data-acao=executar]"); await ate(`(async()=>{const {S}=await import("/js/estado.js");return !S.executando&&Object.keys(S.saidas).length>5})()`); await espera(300);
const et = await js(`[...document.querySelectorAll(".etiqueta")].map(e=>e.textContent)`);
ok("tempo e parâmetros abaixo dos blocos", et.length > 4 && et.some((x) => x.includes("ms")) && et.some((x) => x.includes("parâmetros")), et.slice(0, 4)); await foto("e6-etiquetas");
await com(`preferir("grade",false);preferir("minimapa","nunca")`); await espera(150);
ok("sem grade e sem minimapa", (await js(`getComputedStyle(document.querySelector("#tela")).backgroundImage`)) === "none" && (await js(`document.querySelector(".minimapa").getBoundingClientRect().width`)) === 0);
await com(`preferir("grade",true);preferir("minimapa","sempre")`);

/* contador e conversa */
const ag = await t.cap("agente"); await com(`A.ir("${ag}");A.aba("conversa")`); await espera(500); await t.poe("#fala", "qual a ordem das visitas de hoje?"); await js(`document.querySelector("#fala-form").requestSubmit()`); await ate(`document.querySelector(".conta-tokens.total")&&!document.querySelector(".pensando")`); await espera(300);
ok("tokens por resposta e na conversa", /\d+ de \d+ tokens lidos/.test(await t.texto(".fala.ele .conta-tokens")) && (await t.texto(".conta-tokens.total")).includes("Nesta conversa")); await foto("e7-tokens");
await com(`preferir("tokens",false)`); await espera(300); ok("desligado, some", !(await js(`document.querySelector(".conta-tokens")`)));
await t.poe("#fala", "quero saber qual é a ordem das visitas de hoje para a equipe toda sair cedo e voltar antes do almoço porque depois ainda temos muitas outras coisas para fazer na central"); await js(`document.querySelector("#fala-form").requestSubmit()`); await ate(`document.querySelectorAll(".fala.ele").length>1&&!document.querySelector(".pensando")`); await espera(300);
ok("avisa do pedido que não coube, mesmo desligado", (await t.texto("#falas")).includes("Uma parte ficou de fora")); await foto("e8-nao-coube");

/* organizar */
await com(`P.nos.filter(n=>!n.pai).forEach((n,i)=>{n.x=(i*137)%500;n.y=(i*211)%400});C.desenhar();C.enquadrar(null,false)`); await espera(200); await foto("e9-baguncado");
const lugar = () => com(`return JSON.stringify(P.nos.filter(n=>!n.pai).map(n=>[n.x,n.y]))`), antes = await lugar();
await com(`const c=P.capsulas()[0];A.alternar(c.id)`); await espera(400); const aberto = await lugar();
await clica("[data-acao=arrumar]"); await espera(600); await foto("e10-organizado");
const sobre = () => com(`const l=P.nos.filter(n=>!n.pai).map(n=>({...P.posicao(n),...P.tamanho(n)}));let k=0;l.forEach((a,i)=>l.slice(0,i).forEach(b=>{if(a.x<b.x+b.l&&b.x<a.x+a.l&&a.y<b.y+b.a&&b.y<a.y+a.a)k++}));return k`);
ok("nenhum bloco sobre outro, com cápsula aberta", (await sobre()) === 0); ok("da esquerda para a direita", await com(`return P.fios.filter(f=>!P.no(f.de).pai).every(f=>P.no(f.de).x<P.no(f.para).x)`)); ok("fios livres", (await batidas()) === 0, await batidas());
await tecla("z", 2); await espera(400); ok("Ctrl+Z desfaz", (await lugar()) === aberto && antes !== aberto);

/* 60 blocos, dentro do tempo de um quadro */
const ms = await js(`(async()=>{const {rotear}=await import("/js/fios.js");const bs=[],fs=[];for(let i=0;i<60;i++){const x=(i%10)*300,y=Math.floor(i/10)*130;bs.push({x1:x,y1:y,x2:x+226,y2:y+58})}for(let i=0;i<60;i++){const j=(i*7+11)%60;fs.push({k:i+">"+j,porta:i,a:{x:bs[i].x2,y:bs[i].y1+29},b:{x:bs[j].x1,y:bs[j].y1+29}})}const ts=[];for(let r=0;r<7;r++){const t=performance.now();const q=rotear("t"+r,fs,bs);ts.push(performance.now()-t);if(Object.keys(q).length<58)return 999}return ts.sort((a,b)=>a-b)[3]})()`);
ok("60 blocos e 60 fios em um quadro", ms < 16, `${ms?.toFixed(1)} ms`);
t.fim();
