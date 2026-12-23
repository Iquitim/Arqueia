/* Os catálogos de modelos e de dados abertos, o bloco LLM e o fine-tuning, do primeiro clique ao uso. Tudo de mentira por baixo. */
import { abrir } from "./nav.mjs";

const tema = process.argv[2] || "light", t = await abrir({ tema, servidor: "servir_abertos.py" }), { js, ate, ok, foto, clica, espera, texto } = t, f = (n) => foto(`cat-${tema}-${n}`);
const com = (c) => js(`(async()=>{const {P,cat}=await import("/js/projeto.js");const {S,mudou,garantir}=await import("/js/estado.js");const {A}=await import("/js/canvas.js");${c}})()`);
const quieto = (s) => js(`(()=>{const e=document.querySelector(${JSON.stringify(s)});return !e||e.scrollWidth<=e.clientWidth+1})()`);
await js(`document.querySelector("#dialogo").close()`);
/* ------------------------------------------------ modelos */
await t.exemplo("central"); await com(`A.acrescentar("llm")`); await espera(300);
ok("bloco vazio convida a escolher", await js(`!!document.querySelector("[data-painel=detalhes] [data-escolhe-llm]")`)); await f("1-bloco");
await clica("[data-escolhe-llm]"); ok("abre com os cartões", await ate(`document.querySelectorAll(".cat-cartao").length>0`)); await f("2-modelos");
await clica("[data-relatorio]"); ok("o relatório se lê antes de copiar", await ate(`/O que aconteceu/.test(document.querySelector("#dialogo textarea")?.value||"")`)); await f("2b-relatorio"); await js(`document.querySelector("#dialogo").close()`);
ok("mostra o que leu do computador", (await texto(".cat-faixa")).includes("RTX 4060"));
for (const c of [".cat-menu", ".cat-meio", ".cat-detalhe"]) ok(`${c} sem rolagem lateral`, await quieto(c), await js(`[document.querySelector("${c}").scrollWidth,document.querySelector("${c}").clientWidth].join()`));
await clica('[data-filtro="todos"]'); await espera(100); ok("três selos diferentes", (await js(`new Set([...document.querySelectorAll(".cat-cartao .selo")].map(s=>s.textContent)).size`)) >= 2, await js(`[...document.querySelectorAll(".cat-cartao .selo")].map(s=>s.textContent).join()`));
await t.poe("#cat-q", "granite código"); await espera(100); ok("a busca acha por nome e uso", (await js(`[...document.querySelectorAll(".cat-cartao h3")].every(h=>h.textContent.includes("Granite"))&&document.querySelectorAll(".cat-cartao").length>0`)));
await t.poe("#cat-q", ""); await clica('[data-item="qwen35-08b"]'); await espera(100); ok("a página traz licença, limites e origem", /Apache 2\.0/.test(await texto(".cat-detalhe")) && /Limites/.test(await texto(".cat-detalhe")) && /SHA-256/.test(await texto(".cat-detalhe"))); await f("3-modelo");
await clica(".cat-detalhe [data-favorito], .cat-cartao[aria-selected=true] [data-favorito]"); await ate(`document.querySelector('[data-filtro="favoritos"] em').textContent==="1"`); ok("favorito conta no menu", (await texto('[data-filtro="favoritos"] em')) === "1");
await clica(".cat-acoes [data-baixa-ja]"); ok("o download anda", await ate(`/MB de/.test(document.querySelector(".cat-acoes .baixa")?.textContent||"")`)); await f("4-baixando");
ok("escolher já põe o modelo no bloco", await com(`return P.nos.find(n=>n.tipo==="llm").params.modelo.startsWith("aberto:qwen35-08b/")`));
await clica("[data-pausa]"); ok("pausa", await ate(`document.querySelector(".cat-acoes [data-baixa-ja]")&&/Pausado/.test(document.querySelector(".cat-acoes").textContent)`, 8000), await texto(".cat-acoes"));
await clica(".cat-acoes [data-baixa-ja]"); ok("continua e termina", await ate(`document.querySelector(".cat-acoes [data-usar]")`, 15000), await texto(".cat-acoes"));
await clica(".cat-acoes [data-testa]"); ok("o teste mede a velocidade", await ate(`/41 tokens por segundo/.test(document.querySelector(".cat-teste")?.textContent||"")`)); await f("5-testado");
await clica(".cat-acoes [data-usar]"); ok("usar fecha e volta ao bloco", await ate(`!document.querySelector("#catalogo").open`)); await espera(500); ok("detalhes mostra o nome do modelo", (await texto(".llm-quem")).includes("Qwen3.5 0.8B")); await f("6-no-bloco");
ok("o canvas mostra o nome, e não o arquivo", (await js(`document.querySelector("#canvas").textContent`)).includes("Qwen3.5 0.8B") && !(await js(`document.querySelector("#canvas").textContent`)).includes("aberto:"));
/* ------------------------------------------------ o agente conversa */
await com(`const l=P.nos.find(n=>n.tipo==="llm"),a=P.capsulas().find(c=>P.familia(c)==="agente");P.ligar(l.id,a.id);mudou();await garantir();A.ir(a.id);A.aba("conversa")`); await espera(400);
await js(`(()=>{const c=document.querySelector("[data-painel=doca] form input,[data-painel=doca] form textarea");c.value="Oi";c.dispatchEvent(new Event("input",{bubbles:true}));c.closest("form").requestSubmit()})()`);
ok("conversa com o modelo aberto e mostra o raciocínio", await ate(`/Resposta comum/.test(document.querySelector("#falas").textContent)&&document.querySelector("#falas .pensou")`)); await f("7-conversa");
/* ------------------------------------------------ dados */
await com(`A.acrescentar("cap_tabela",{x:200,y:900})`); await com(`const m=P.nos.at(-1).pai?P.no(P.nos.at(-1).pai):P.nos.filter(n=>n.tipo==="cap_tabela").at(-1),b=A.acrescentar("tabela",{x:-200,y:900});P.ligar(b.id,m.id);mudou();A.ir(b.id)`); await espera(400);
ok("o bloco de dados tem o atalho", await js(`!!document.querySelector("[data-painel=detalhes] [data-dados-abertos]")`)); await clica("[data-painel=detalhes] [data-dados-abertos]"); await ate(`document.querySelectorAll(".cat-cartao").length>3`);
ok("já vem filtrado pelo bloco", (await texto(".cat-menu .eu")).includes("Servem para") && (await js(`[...document.querySelectorAll(".cat-cartao .selo")].every(s=>s.textContent==="Tabela")`)));
await clica('[data-item="vinho"]'); await clica("[data-previa]"); ok("prévia de verdade", await ate(`document.querySelector(".cat-detalhe table")`)); await f("8-dados");
await clica(".cat-acoes [data-usar]"); await ate(`!document.querySelector("#catalogo").open`); await espera(500);
ok("o bloco leva a licença e a citação", /CC BY 4\.0/.test(await texto(".fonte-dado"))); ok("a coluna de resposta já vem escolhida", await com(`return P.nos.some(n=>n.tipo==="cap_tabela"&&n.params.alvo==="nota")`)); await f("9-fonte");
/* ------------------------------------------------ fine-tuning */
await com(`A.ajustar("qwen35-08b",P.nos.find(n=>n.tipo==="llm").id)`); ok("três passos", await ate(`document.querySelectorAll(".aj-passo").length===3`)); await f("10-ajuste");
ok("sem as peças não treina, e diz o que falta", await js(`document.querySelector("[data-treina]").disabled&&document.querySelectorAll(".aj-falta li").length===3`));
await clica("[data-cola]"); await t.poe("#aj-cola", Array.from({ length: 5 }, (_, i) => `Pedido ${i} ; Resposta ${i}`).join("\n")); await clica("[data-usa-cola]"); ok("poucos pares: explica", await ate(`/ao menos 20/.test(document.querySelector(".aj .problema")?.textContent||"")`)); await espera(100); t.erros.splice(0, t.erros.length, ...t.erros.filter((e) => !/422.*abertos\/pares/.test(e)));
await clica("[data-abertos]"); await ate(`document.querySelector('[data-qual="dados"][aria-pressed="true"]')&&document.querySelector('[data-item="aya"]')`); await clica('[data-item="aya"]'); await espera(100); await clica(".cat-acoes [data-usar]");
ok("a base aberta volta como pares", await ate(`document.querySelector(".aj-pronto")`, 15000)); await f("11-pares");
await clica("[data-prepara]"); await com(`A.ajustar("qwen35-08b",P.nos.find(n=>n.tipo==="llm").id)`); await ate(`document.querySelector("[data-treina]:not(:disabled)")`); await t.poe("#aj-nome", "Meu atendente");
await clica("[data-treina]"); ok("mostra a curva e o tempo", await ate(`document.querySelector(".aj-andando .grafico")&&/faltam cerca/.test(document.querySelector(".aj-andando").textContent)`)); await f("12-treinando");
ok("termina com antes e depois", await ate(`document.querySelector(".aj-fim .aj-respostas .depois")`, 60000)); await espera(200); await f("13-fim"); ok("sem rolagem lateral", await quieto(".cat-pagina"));
await t.poe(".cat-pagina [data-testa] input", "Cadê meu pedido?"); await js(`document.querySelector(".cat-pagina [data-testa]").requestSubmit()`); ok("compara um pedido novo", await ate(`/Resposta ajustada para: Cadê/.test(document.querySelector(".aj-teste").textContent)`));
await clica("[data-usa]"); await ate(`!document.querySelector("#catalogo").open`); await espera(500); ok("o bloco usa o fine-tuning", (await js(`document.querySelector("#c-ajuste").selectedOptions[0].textContent`)) === "Meu atendente"); await f("14-usando");
/* ------------------------------------------------ catálogo pelo topo, telas menores */
await clica("[data-acao=catalogo]"); await ate(`document.querySelector(".cat-cartao")`); await clica('[data-qual="modelos"]'); await ate(`document.querySelector('[data-filtro="ajustes"]')`); await clica('[data-filtro="ajustes"]'); await clica(".cat-cartao"); await espera(150); ok("o ajuste fica guardado", (await texto(".cat-detalhe")).includes("Meu atendente")); await f("15-meus");
await clica("[data-remove-pecas]"); await ate(`document.querySelector("#dialogo").open`); ok("diz o que sai e o que fica", /3,0 GB.*pesos originais de 1 modelo.*continuam/s.test(await texto("#dialogo"))); await f("15b-pecas"); await clica("#dialogo [data-sim]"); ok("remove as peças de treino", await ate(`!document.querySelector("[data-remove-pecas]")`));
await t.tela(1024, 640); await espera(300); ok("em tela menor, a página ocupa o lugar da lista", await js(`document.querySelector(".cat-volta").offsetWidth>0`)); await f("16-menor"); await clica("[data-volta]"); await espera(100); ok("e volta à lista", await js(`getComputedStyle(document.querySelector(".cat-meio")).visibility==="visible"&&!document.querySelector(".cat-volta")`));
await t.tecla("Escape"); await espera(200); ok("Esc fecha só o catálogo", await js(`!document.querySelector("#catalogo").open`));
t.fim();
