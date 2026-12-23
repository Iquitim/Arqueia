/* Vista Código: o desenho ao lado do projeto, bloco e linhas ligados nos dois sentidos, Comparar, Rodar aqui e Levar. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light", servidor: "servir_codigo.py" }), { js, ok, clica, ate, foto, espera, texto } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,mudou}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api,avisar}=await import("/js/base.js"),{blocosDe,mapeados,linhasDe}=await import("/js/codigo/linhas.js");${corpo}})()`);
await js(`document.querySelector("#dialogo[open]")?.close();window.baixou=[];HTMLAnchorElement.prototype.click=function(){window.baixou.push(this.download)}`);
const linhas = `document.querySelectorAll(".cd-linhas .sel").length`, fw = (i, v) => t.poe(`[data-fw="${i}"]`, v);

await t.exemplo("retencao"); const cap = await com(`return P.capsulas().find((c)=>c.tipo==="cap_equipe").id`);
await com(`P.sel="${cap}";A.selecionou()`); await espera(200); await clica("[data-codigo]");
ok("abre o código da equipe", await ate(`document.querySelectorAll(".cd-linhas [data-l]").length>30`)); await espera(400); await foto("c0-aberta");
ok("os doze frameworks estão na lista", (await js(`document.querySelectorAll('[data-fw="0"] option').length`)) === 12);
ok("diz antes o que muda", /parecidos/.test(await texto(".cd-resumo")));
ok("canvas, detalhes e código aparecem juntos", await js(`["#canvas",'[data-painel="detalhes"]',"#codigo"].every((s)=>{const r=document.querySelector(s).getBoundingClientRect();return r.width>250&&r.height>150})`));

/* Bloco → linhas, em todos os frameworks e em todos os blocos ligados à equipe */
const agente = await com(`return P.nos.find((n)=>P.nomeDe(n)==="Oferta"&&n.tipo==="cap_agente").id`);
await com(`A.ir("${agente}")`); await espera(150); ok("clicar no bloco destaca as linhas dele", (await js(linhas)) > 5 && /oferta = /.test(await js(`[...document.querySelectorAll(".cd-linhas .sel")].map((d)=>d.textContent).join("\\n")`))); await foto("c1-bloco");
ok("e a primeira que é só dele fica à vista", await js(`(()=>{const b=document.querySelector(".cd-linhas").getBoundingClientRect();return [...document.querySelectorAll(".cd-linhas .sel")].some((d)=>{const a=d.getBoundingClientRect();return /OFERTA = /.test(d.textContent)&&a.top>=b.top-2&&a.bottom<=b.bottom+2})})()`));
const sem = await com(`const out=[],alcanca=(id,v=new Set())=>{if(id==="${cap}"||P.no(id)?.pai==="${cap}")return true;if(v.has(id))return false;v.add(id);const n=P.no(id);return (n?.pai&&alcanca(n.pai,v))||P.fios.some((f)=>f.de===id&&alcanca(f.para,v))};for(const x of await api("/frameworks")){const c=await api("/projetos/"+P.id+"/codigo/${cap}/"+x.id),tem=mapeados(c);for(const n of P.nos.filter((q)=>alcanca(q.id))){P.sel=n.id;const b=blocosDe(tem);if(!Object.values(c.mapa).some((m)=>linhasDe(m,b).length))out.push(x.id+": "+P.nomeDe(n))}}return out.join(", ")`);
ok("todo bloco ligado à equipe tem linhas, nos doze", sem === "", sem.slice(0, 300));
const ferr = await com(`return P.nos.find((n)=>P.nomeDe(n)==="O que fazer").id`); await com(`A.ir("${ferr}")`); await espera(200);
ok("um bloco de outro arquivo troca de arquivo", /ferramentas\.py|equipe\.py/.test(await texto('[data-arquivo][aria-selected="true"]')) && (await js(linhas)) > 0, await texto('.cd-arquivos [aria-selected="true"]'));
/* Linha → bloco */
await clica('[data-arquivo="equipe.py"]'); await js(`[...document.querySelectorAll(".cd-linhas .tem")].find((d)=>/^\\d+analise = /.test(d.textContent)).click()`); await espera(150);
ok("clicar na linha escolhe o bloco", (await com(`return P.nomeDe(P.no(P.sel))`)) === "Análise"); await foto("c2-linha");
/* Mudar o desenho muda o código */
await com(`P.guardar();P.no("${agente}").params.instrucoes="Só fale de descontos de verão.";mudou()`);
ok("mudar o desenho muda o código na hora", await ate(`/descontos de verão/.test(document.querySelector(".cd-linhas").textContent)`, 3000)); ok("as linhas novas piscam", (await js(`document.querySelectorAll(".cd-linhas .nova").length`)) > 0); await foto("c3-mudou");

/* Comparar */
await clica("[data-compara]"); ok("dois frameworks lado a lado", await ate(`document.querySelectorAll(".cd-lado").length===2&&document.querySelectorAll(".cd-linhas").length===2`)); await fw(0, "langgraph"); await espera(250); await fw(1, "crewai"); await espera(400);
await com(`A.ir("${agente}")`); await espera(200); ok("as partes equivalentes acendem nos dois", await js(`[...document.querySelectorAll(".cd-lado")].every((l)=>l.querySelectorAll(".sel").length>3)`)); await foto("c4-comparar");
await clica('.cd-arquivos [data-arquivo="*muda"]'); await espera(100); ok("traduz as palavras de cada um, na mesma ordem", await js(`(()=>{const [a,b]=[...document.querySelectorAll(".cd-lado")].map((l)=>[...l.querySelectorAll("tbody td:first-child")].map((d)=>d.textContent).join());return a===b&&/Memória/.test(a)&&/Quem decide/.test(a)})()`)); await foto("c5-muda");
await clica('[data-arquivo="equipe.py"]');

/* Rodar aqui */
await fw(1, "strands"); await espera(400); ok("sem ambiente, diz o tamanho e a origem antes", /MB.*pypi\.org/.test(await texto(".cd-colunas"))); await foto("c6-sem-ambiente"); await fw(1, "crewai"); await espera(400);
await t.poe("#cd-pedido", "Básico, 4 reclamações. O que faço?"); await js(`document.querySelector(".cd-corpo form").requestSubmit()`);
ok("o canvas acende quem trabalha", await ate(`document.querySelector("#canvas .pulsa")`, 15000)); ok("e as linhas também", await ate(`document.querySelector(".cd-linhas .age")`, 5000)); await foto("c7-rodando");
ok("a mesma pergunta responde nos dois", await ate(`document.querySelectorAll(".cd-disse").length===2`, 30000), await texto(".cd-corpo .problema")); await espera(150); await foto("c8-respondeu");
ok("com passos, tokens e tempo", (await js(`[...document.querySelectorAll(".cd-medidas")].every((m)=>/3 passos, 2 chamadas/.test(m.textContent)&&/210 tokens lidos, 35 escritos/.test(m.textContent))`)), await texto(".cd-medidas"));
ok("nada fica aceso no fim", await js(`!document.querySelector("#canvas .pulsa,.cd-linhas .age")`));
await js(`document.querySelector(".cd-corpo form").requestSubmit()`); await ate(`document.querySelector("[data-para]")`); await espera(300); await clica("[data-para]"); ok("dá para parar", await ate(`/Você parou/.test(document.querySelector(".cd-corpo").textContent)`)); ok("e perguntar de novo", await js(`!document.querySelector("[data-para]")`));
await t.poe("#cd-llm", "*pago"); await espera(100); ok("serviço pago pede a chave e diz onde ela fica", /só na memória/.test(await texto(".cd-pago"))); await foto("c9-pago"); await t.poe("#cd-llm", "roteiro");

/* Levar e onde ficam os modelos */
await clica("[data-leva]"); await espera(80); await foto("c10-levar"); await js(`document.querySelector(".menu button").click()`); ok("leva o projeto inteiro", await ate(`window.baixou.some((n)=>/langgraph\\.zip$/.test(n))`)); ok("e avisa que leva dados", /Leva dados seus/.test(await texto("#dialogo"))); await foto("c11-levou"); await js(`document.querySelector("#dialogo").close()`);
await clica("[data-leva]"); await espera(80); await js(`[...document.querySelectorAll(".menu button")].at(-1).click()`); ok("leva a equipe em Agent Spec e diz o que muda", await ate(`window.baixou.some((n)=>/agent-spec\\.json$/.test(n))&&/Condições/.test(document.querySelector("#dialogo").textContent)`)); await foto("c11b-spec"); await js(`document.querySelector("#dialogo").close()`);
await t.poe("[data-junto]", ""); ok("com os modelos na Arqueia, pede para ligar o serviço", await ate(`document.querySelector("[data-serve]")`)); await foto("c12-serve"); await clica("[data-serve]"); ok("um clique liga, e o código passa a chamar a Arqueia", await ate(`document.querySelector('[data-arquivo="arqueia.py"]')`)); await foto("c13-na-arqueia");
await t.tecla("Escape"); await js(`document.querySelector("[data-fecha]")?.click()`); ok("fechar devolve os painéis", await js(`document.querySelector("#codigo").classList.contains("oculto")&&document.querySelector('[data-painel="blocos"]').getBoundingClientRect().width>100`));

/* Agente sozinho, tela pequena */
await t.exemplo("central"); await t.tela(1100, 640); const ag = await t.cap("agente"); await com(`A.usarFora("${ag}")`); await ate(`document.querySelector("[data-onde=python]")`); await clica("[data-onde=python]"); await clica("[data-ver-codigo]"); ok("Usar fora leva um agente ao código", await ate(`document.querySelector(".cd-linhas")`)); await espera(400); await foto("c14-agente");
await com(`P.guardar();P.remover("${ag}");mudou()`); ok("apagar o agente fecha o código", await ate(`document.querySelector("#codigo").classList.contains("oculto")`));
t.fim();
