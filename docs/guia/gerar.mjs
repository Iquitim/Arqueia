/* Tira os prints do programa rodando e gera "Guia da Arqueia.pdf". Uso: node docs/guia/gerar.mjs [pdf]. Com "pdf", aproveita os prints que já existem. */
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { abrir } from "../../tests/tela/nav.mjs";
const AQUI = import.meta.dirname, t = await abrir({ w: 1360, h: 800, fotos: join(AQUI, "img") }), { js, clica, espera, foto, tecla } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${corpo}})()`);
await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 800, deviceScaleFactor: 1.5, mobile: false });
if (process.argv[2] !== "pdf") {
await js(`document.querySelector("#dialogo").close()`); await clica("[data-acao=executar]"); await espera(4000); await js(`document.activeElement.blur()`);
await foto("central");
const prefere = (l) => js(`(async()=>{const {preferir}=await import("/js/preferencias.js");for(const [k,v] of ${JSON.stringify(l)})preferir(k,v)})()`);
await prefere([["tempos", true], ["parametros", true]]); await espera(200); await clica("[data-acao=exibir]"); await espera(250); await foto("exibir"); await tecla("Escape"); await prefere([["tempos", false], ["parametros", false]]); await espera(200);
await clica("[data-acao=menu_arquivo]"); await espera(250); await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1120, height: 330, deviceScaleFactor: 1.5, mobile: false }); await espera(100);
if (!await js(`!!document.querySelector(".menu")`)) await clica("[data-acao=menu_arquivo]"); await foto("salvar"); await js(`document.querySelector(".menu button").focus()`); await tecla("Escape"); await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 800, deviceScaleFactor: 1.5, mobile: false }); await espera(400); await clica("[data-acao=tudo]"); await espera(400);
const tab = await t.cap("tabela"), txt = await t.cap("texto"), ser = await t.cap("serie"), ag = await t.cap("agente");
await clica('[data-painel="doca"] [data-recolher]'); await com(`A.ir("${tab}");A.alternar("${tab}")`); await espera(700); await foto("capsula");
await com(`A.alternar("${tab}")`);
const ver = async (cap, aba, nome, peca) => { await js(`localStorage.setItem("arqueia.explorar",'"${aba}"')`); await t.explorar(cap, peca); await t.ate(`!document.querySelector(".ex-espera")`); await espera(400); await js(`document.activeElement.blur()`); if (nome) await foto(nome); };
await ver(txt, "ver", "transformer"); await clica('[data-ex="conta"]'); await espera(600);
await js(`document.querySelectorAll(".conta-passo")[2].scrollIntoView({block:"start"})`); await espera(200); await foto("transformer-conta"); await tecla("Escape");
await clica('[data-painel="doca"] [data-recolher]'); await com(`A.ir("${ag}")`); await clica('[data-aba="conversa"]'); await espera(500);
await js(`(()=>{const i=document.querySelector("#fala");i.value="Quais pedidos vão atrasar?";i.closest("form").requestSubmit()})()`); await espera(2500);
await t.arrasta([600, 510], [600, 330]); await js(`document.querySelector("#falas").scrollTop=0;document.activeElement.blur()`); await espera(300); await foto("agente");
await js(`(async()=>{const {P}=await import("/js/projeto.js"),{api}=await import("/js/base.js"),{A}=await import("/js/canvas.js"),r="/projetos/"+P.id+"/agente/${ag}";for(const [x,a] of [["Qual a ordem das visitas de hoje?",{gostou:true}],["Por onde a equipe começa o dia?",{gostou:false,motivo:"bloco",certo_bloco:"Rota do dia"}],["Quanta gente chamo amanhã cedo?",{gostou:true}],["Um pedido a 23 km chega atrasado?",{gostou:false,motivo:"bloco",certo_bloco:"Risco de atraso"}]]){await api(r+"/falar",{corpo:{texto:x}});let v;do{await new Promise(q=>setTimeout(q,150));v=await api(r)}while(v.estado!=="livre");await api(r+"/avaliar/"+v.itens.filter(i=>i.quem==="ele").at(-1).i,{corpo:a})}A.reler("${ag}");A.aba("avaliacoes","${ag}")})()`);
await t.ate(`document.querySelectorAll(".avaliacoes tbody tr").length===4`); await js(`document.activeElement.blur()`); await espera(400); await foto("avaliacoes");
await t.exemplo("metodos"); await espera(1500);
const caps = await com(`return P.capsulas().map(c=>[P.nomeDe(c),c.id])`), id = (n) => caps.find((c) => c[0].startsWith(n))[1];
for (const [n, f] of [["Árvore", "arvore"], ["Regressão", "regressao"], ["Rede", "rede"], ["Vizinhos", "vizinhos"]]) { await ver(id(n), "ver", f); await tecla("Escape"); }
await ver(id("Regressão"), "conta", "regressao-conta"); await clica('[data-ex="mapa"]'); await espera(500); await foto("mapa"); await tecla("Escape");
await t.exemplo("previsoes"); await espera(1500); const s2 = await com(`return P.capsulas()[1].id`); await com(`A.ir("${s2}");A.aba("resultado","${s2}")`); await espera(700); await js(`document.activeElement.blur()`); await foto("serie-resultado"); await ver(s2, "ver", "previsao"); await tecla("Escape");
await t.exemplo("lebre"); await espera(800); const lb = await t.cap("serie"), pl = await com(`return P.aprendiz("${lb}").id`); await ver(lb, "ver", null, pl); await js(`document.querySelector(".ex-miolo").scrollTop=330;document.querySelector(".ex-area").scrollIntoView({block:"end"})`); await espera(200); await foto("lebre"); await tecla("Escape");
await t.exemplo("licao"); await ver(await t.cap("texto"), "espaco"); await t.ate(`document.querySelector(".esp-lado h3")`); await espera(500); await foto("espaco"); await clica('[data-tempo="antes"]'); await espera(3500); await foto("espaco-antes"); await tecla("Escape"); await espera(300);
await com(`A.personalizar("${await t.cap("texto")}")`); await t.ate(`document.querySelector(".pz-conta")`); await clica("[data-mais-camada]"); await espera(900); await js(`document.activeElement.blur()`); await foto("personalizar"); await clica("[data-volta-r]"); await espera(500); await tecla("Escape"); await espera(300); if (await js(`document.querySelector("#dialogo").open`)) { await clica("#dialogo [data-sim]"); await espera(300); }
await com(`A.ir("${await t.cap("texto")}");A.aba("gerar")`); await t.ate(`document.querySelector(".gerar")`); await t.poe(".gerar [data-comeco]", "Era uma vez a coruja"); await t.poe('.gerar [data-am="top_p"]', "0.9"); for (let i = 0; i < 2; i++) { await js(`document.querySelector(".gerar").requestSubmit()`); await espera(900); } await js(`document.activeElement.blur()`); await foto("gerar");
await t.exemplo("clientes"); await espera(800); const db = await com(`const n=P.nos.find(q=>q.tipo==="tabela").id;await A.abrirDados(n);return n`); await t.ate(`document.querySelector(".janela [data-r]")`);
const [cx, cy] = await t.centro('.janela [data-r="1"][data-c="2"]'); for (const k of [1, 2]) for (const type of ["mousePressed", "mouseReleased"]) await t.cdp("Input.dispatchMouseEvent", { type, x: cx, y: cy, button: "left", clickCount: k });
await js(`document.querySelector(".gr-edita").select()`); await t.cdp("Input.insertText", { text: "18" }); await tecla("Enter"); await espera(200); await js(`(()=>{const q=(s)=>document.querySelector(s),e=(a)=>q('.janela [data-num="4"]').dispatchEvent(new PointerEvent(a,{bubbles:true,button:0}));e("pointerdown");e("pointerup");q('.janela [data-num="4"]').click()})()`); await clica(".janela [data-apaga]"); await espera(200); await foto("dados"); await clica(".janela [data-fecha]"); await espera(200); await clica("#dialogo [data-sim]"); await espera(200);
await t.exemplo("desenhos"); const d = await t.cap("texto"); await ver(d, "criar"); await clica('[data-r="1"]'); await clica("[data-vai]"); await espera(900); await clica('[data-r="3"]'); await clica("[data-vai]"); await espera(900); await foto("criar"); await tecla("Escape");
await t.exemplo("clientes"); await espera(1200); await clica("[data-acao=executar]"); await espera(1500); await com(`const n=P.nos.find(q=>q.tipo==="regras").id;A.ir(n);A.aba("resultado",n)`); await espera(300); await clica("[data-acao=tudo]"); await espera(500); await js(`document.activeElement.blur()`); await foto("decidir");
await clica("[data-acao=galeria]"); await espera(400); await js(`document.activeElement.blur()`); await foto("exemplos"); await tecla("Escape");
/* O painel Detalhes de um SLM novo, inteiro: primeiro os passos, depois a receita. */
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Meu SLM"}})).id)})()`); await com(`A.acrescentar("cap_texto")`); await espera(400);
await clica('[data-cria="imagem"]'); await espera(300); await clica("[data-exemplo-pronto]"); await t.ate(`document.querySelector("[data-custo] b")`); await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 3400, deviceScaleFactor: 1.5, mobile: false }); await espera(5000);
const parte = async (nome, de, ate) => { const c = await js(`(()=>{const p=document.querySelector("[data-painel=detalhes]").getBoundingClientRect(),a=document.querySelector(${JSON.stringify(de)}).getBoundingClientRect(),b=document.querySelector(${JSON.stringify(ate)}).getBoundingClientRect();return {x:p.x,y:a.y,width:p.width,height:b.bottom-a.y+10,scale:1}})()`), r = await t.cdp("Page.captureScreenshot", { format: "png", clip: c }); writeFileSync(join(AQUI, "img", `${nome}.png`), Buffer.from(r.result.data, "base64")); };
await js(`document.querySelectorAll(".passo-slm details").forEach(d=>{if(d.querySelector("summary").textContent.includes("Mais ajustes"))d.open=false})`); await espera(400); await parte("slm-passos", ".passo-slm", ".passo-slm [data-treinar]"); await parte("slm-receita", ".receita", ".receita");
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Meu SLM"}})).id)})()`); await com(`A.acrescentar("cap_texto")`); await espera(400);
await clica('[data-cria="texto"]'); await espera(300); await clica('[data-formato="1"]'); await espera(400); await parte("guia-dados", ".guia", ".guia dl"); await parte("guia-exemplos", ".guia-ex.bom", ".guia-ex.ruim");
/* Um SLM treinado com o exemplo pronto e a receita de fábrica. */
await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 800, deviceScaleFactor: 1.5, mobile: false });
await clica('[data-formato=""]'); await clica("[data-exemplo-pronto]"); await t.ate(`document.querySelector("[data-custo] b")`); await clica("[data-treinar]"); await t.ate(`(async()=>{const {S}=await import("/js/estado.js"),{P}=await import("/js/projeto.js");return !!S.sit[P.sel]?.salva})()`, 120000); await espera(700); await js(`document.activeElement.blur()`); await foto("slm-resultado");
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Meu SLM"}})).id)})()`); await com(`A.acrescentar("cap_texto")`); await espera(400); await clica('[data-cria="texto"]'); await espera(400);
/* Duas receitas treinadas de verdade, para comparar. */
await clica("[data-exemplo-pronto]"); await t.ate(`document.querySelector("[data-custo] b")`); await clica('[data-tamanho="pequeno"]'); const novo = await com(`return P.sel`);
const treina = async (n, p) => { await js(`(async()=>{const {P}=await import("/js/projeto.js"),{mudou,garantir}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");Object.assign(P.no("${novo}").params,${JSON.stringify(p)});mudou();await garantir();A.ir("${novo}")})()`); await espera(500); await clica("[data-treinar]"); t.ok(`versão ${n} treinada`, await t.ate(`(async()=>{const {S}=await import("/js/estado.js");return S.sit["${novo}"].versoes===${n}&&!!S.sit["${novo}"].salva})()`, 120000)); await espera(500); };
await treina(1, { passos: 400 }); await treina(2, { passos: 400, otimizador: "sgd", taxa: 200 });
await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 1060, deviceScaleFactor: 1.5, mobile: false }); await com(`A.aba("versoes","${novo}")`); await t.ate(`document.querySelector("[data-comparar]")`); await clica("[data-comparar]"); await t.ate(`document.querySelector("#dialogo[open] table.compara")`); await js(`document.activeElement.blur()`); await espera(400);
const cx1 = await js(`(()=>{const r=document.querySelector("#dialogo").getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,scale:1}})()`); writeFileSync(join(AQUI, "img", "comparar.png"), Buffer.from((await t.cdp("Page.captureScreenshot", { format: "png", clip: cx1 })).result.data, "base64")); await tecla("Escape"); await espera(200);
await t.exemplo("estilos"); await espera(500); await t.cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 3400, deviceScaleFactor: 1.5, mobile: false }); await com(`A.ir("${await t.cap("texto")}")`); await t.ate(`document.querySelector("[data-instrui]")`); await js(`[...document.querySelectorAll("[data-instrui]")].find(b=>b.dataset.instrui==="formal").click()`); await espera(700); await clica("[data-testar-prompt]"); await t.ate(`document.querySelector(".com-sem")`); await espera(300); await parte("prompt", ".prompt-slm", ".prompt-slm");
}
const termos = await js(`import("/js/manual.js").then(({TERMOS})=>TERMOS)`);
await t.cdp("Page.navigate", { url: pathToFileURL(join(AQUI, "guia.html")).href }); await espera(1500);
/* O glossário do guia é o mesmo do manual do programa. */
await js(`document.querySelector("#glossario").innerHTML=${JSON.stringify(termos.map(([g, l]) => `<h2>${g}</h2><table class="glos"><tbody>${l.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join("")}</tbody></table>`).join(""))}`);
t.ok("os links do guia levam a algum lugar", await js(`[...document.querySelectorAll('a[href^="#"]')].every(a=>document.querySelector(a.getAttribute("href")))`));
t.ok("todas as figuras existem", await js(`[...document.images].every(i=>i.naturalWidth>0)`));
/* Números no índice: cada capítulo começa em página nova, então basta contar as páginas do que vem antes dele. */
const imprime = async (mais = {}) => Buffer.from((await t.cdp("Page.printToPDF", { printBackground: true, preferCSSPageSize: true, ...mais })).result.data, "base64"), paginas = (b) => (b.toString("latin1").match(/\/Type\s*\/Page\b/g) ?? []).length;
const caps2 = await js(`[...document.querySelectorAll(".indice a")].map(a=>a.getAttribute("href").slice(1))`);
for (const id of caps2) {
  await js(`(()=>{let e=document.getElementById("${id}");while(e){e.hidden=true;e.style.display="none";e=e.nextElementSibling}})()`);
  const n = paginas(await imprime()) + 1;
  await js(`(()=>{document.querySelectorAll("body > [hidden]").forEach(e=>{e.hidden=false;e.style.display=""});document.querySelector('.indice a[href="#${id}"] span').textContent=${n}})()`);
}
const pdf = await imprime({ generateDocumentOutline: true, generateTaggedPDF: true });
console.log(`${paginas(pdf)} páginas`); writeFileSync(join(AQUI, "Guia da Arqueia.pdf"), pdf);
t.fim();
