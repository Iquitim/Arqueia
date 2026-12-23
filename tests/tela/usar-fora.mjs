/* Usar fora: destinos por modelo, pacote conferido, serviço local com chave, registro, pausa e permissão pedida de fora. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light", servidor: "servir_fora.py" }), { js, ok, clica, ate, foto, espera, texto } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js");${corpo}})()`);
await js(`document.querySelector("#dialogo[open]")?.close();navigator.clipboard.writeText=(x)=>{window.copiado=x;return Promise.resolve()};window.baixou=[];HTMLAnchorElement.prototype.click=function(){window.baixou.push(this.download)}`);
const chamar = async (rota, corpo, chave, mais = {}) => { const v = await com(`return await api("/servico")`), r = await fetch(v.base + rota, { method: "POST", headers: { "content-type": "application/json", authorization: `Bearer ${chave ?? v.chave}`, ...mais }, body: JSON.stringify(corpo) }); return [r.status, await r.json()]; };

/* Um modelo de tabela */
await t.exemplo("metodos"); const cap = await com(`return P.capsulas()[0].id`);
await com(`P.sel="${cap}";A.selecionou()`); await espera(300); ok("Detalhes oferece Usar fora", await js(`!!document.querySelector("[data-usar-fora]")`));
await clica("[data-usar-fora]"); ok("pergunta onde, com cinco destinos", await ate(`document.querySelectorAll("[data-onde]").length===5`)); await foto("u0-programa");
ok("o Ollama não serve, e o botão avisa", /Não serve aqui/.test(await texto("[data-onde=ollama]")));
ok("o trecho usa as colunas da pessoa", /distância/.test(await texto("[data-trechos=onnx]")));
await clica('[data-baixa=onnx]'); ok("baixa depois de conferir", await ate(`/Conferido/.test(document.querySelector("[data-espera]")?.textContent)`, 40000), await js(`window.baixou.join()`)); await foto("u1-baixou");
await clica("[data-onde=ollama]"); ok("o destino diz por que não serve", /escrevem textos/.test(await texto(".uf-nao"))); await foto("u2-nao-serve");
await clica("[data-onde=site]"); ok("em um site, avisa que o arquivo fica público", /qualquer visitante pode baixar/.test(await texto(".uf-painel"))); await foto("u3-site");
await clica("[data-onde=python]"); await clica("[data-baixa=python]"); ok("baixa em Python", await ate(`/pronto/.test(document.querySelector("[data-espera]")?.textContent)`), await js(`window.baixou.join()`));

/* Serviço */
await clica("[data-onde=programa]"); ok("o serviço começa desligado", !(await com(`return (await api("/servico")).ligado`)) && await js(`document.querySelector("#servico-topo").classList.contains("oculto")`));
await clica("[data-liga-com]"); ok("um clique liga e mostra os trechos", await ate(`document.querySelector("[data-trechos=servico]")`)); await foto("u4-ligado");
ok("o topo mostra que está ligado", await js(`!document.querySelector("#servico-topo").classList.contains("oculto")`));
await clica("[data-trechos=servico] [data-copia-trecho]"); await espera(100);
ok("a chave só vai na cópia", await com(`const v=await api("/servico");return window.copiado.includes(v.chave)&&!document.querySelector("#dialogo").textContent.includes(v.chave)`));
const o = await com(`return (await api("/servico")).oferece[0]`), [st, r] = await chamar(`/modelos/${o.nome}`, o.exemplo); ok("o exemplo do trecho funciona de fora", st === 200 && !!r.resposta, JSON.stringify(r).slice(0, 90));
ok("de uma página do navegador, não", (await chamar(`/modelos/${o.nome}`, o.exemplo, undefined, { origin: "https://exemplo.test" }))[0] === 403);
await clica("[data-onde=agente]"); ok("traz a configuração do MCP", /mcpServers/.test(await texto("[data-trechos]"))); await foto("u5-agente");
await clica("#servico-topo"); await ate(`document.querySelector("[data-registro] tbody")`); ok("mostra quem chamou e o que foi recusado", (await js(`document.querySelectorAll("[data-registro] tbody tr").length`)) >= 2); await foto("u6-servico");
await clica("[data-pausa]"); await ate(`document.querySelector(".uf-estado.pausado")`); ok("pausado, recusa", (await chamar(`/modelos/${o.nome}`, o.exemplo))[0] === 503); await foto("u7-pausado");
await clica("[data-pausa]"); await ate(`document.querySelector(".uf-estado.ligado:not(.pausado)")`);

/* Agente com ferramenta de fora: a permissão aparece mesmo com outra coisa na tela */
await com(`const {abrirProjeto}=await import("/js/estado.js");const l=await api("/projetos");await abrirProjeto((l.projetos||l).find((p)=>p.nome==="Agente com frete").id)`); await espera(400);
await com(`document.querySelector("#dialogo[open]")?.close();A.usarFora("ag")`); await ate(`document.querySelectorAll("[data-onde]").length===5`); ok("um agente só sai pelo serviço", (await js(`document.querySelectorAll("[data-onde].nao").length`)) === 2);
await clica("[data-onde=python]"); await foto("u8-agente-python"); await clica("[data-onde=agente]"); await clica("[data-liga-com]"); ok("agente oferece MCP e A2A", await ate(`document.querySelectorAll("[data-trechos] [data-lingua]").length===2`)); await foto("u9-agente-a2a");
const ag = await com(`return (await api("/servico")).oferece.find((q)=>q.no==="ag").nome`);
let resp = chamar(`/modelos/${ag}`, { pedido: "quanto custa o frete?" });
ok("o pedido de permissão aparece por cima", await ate(`document.querySelector("#permissao[open]")`, 8000)); await foto("u10-permissao");
ok("o foco está em Não permitir", await js(`document.activeElement.hasAttribute("data-nao")`));
await clica("#permissao [data-nao]"); ok("sem permissão, não usa", !/32 reais/.test(JSON.stringify(await resp)), JSON.stringify(await resp).slice(0, 120));
resp = chamar(`/modelos/${ag}`, { pedido: "quanto custa o frete?" }); await ate(`document.querySelector("#permissao[open]")`, 8000); await clica("#permissao [data-sim]");
ok("com permissão, responde", /32 reais/.test(JSON.stringify(await resp)), JSON.stringify(await resp).slice(0, 120));
await js(`document.querySelector("#dialogo[open]")?.close()`); await clica("#servico-topo"); await ate(`document.querySelector("[data-desliga]")`); await foto("u11-dois-projetos");
await clica("[data-desliga]"); ok("desligar tira do topo", await ate(`document.querySelector("#servico-topo").classList.contains("oculto")`));

/* SLM que não cabe no Ollama leva a Personalizar */
await t.exemplo("licao"); const slm = await com(`return P.capsulas()[0].id`); await com(`A.usarFora("${slm}")`); await ate(`document.querySelector("[data-onde]")`); await clica("[data-onde=ollama]"); await foto("u12-slm-ollama");
await clica("[data-personaliza]"); ok("o conserto abre Personalizar", await ate(`!document.querySelector("#explorar").classList.contains("oculto")`));

/* Fine-tuning */
await js(`document.querySelector("#explorar [data-fechar],#explorar .ex-fechar")?.click()`); await com(`A.catalogo("modelos",{item:"${"c".repeat(12)}"})`); await espera(900);
await com(`const {T,pintar}=await import("/js/abertos/casca.js");T.filtro="ajustes";T.sel="${"c".repeat(12)}";pintar()`); await espera(300);
await js(`document.querySelector("[data-fora-ajuste]").open=true`); await clica("[data-unir]"); ok("unir termina com os comandos prontos", await ate(`/ollama create/.test(document.querySelector("[data-fora-situacao]")?.textContent)`, 15000), (await texto("[data-fora-situacao]")).slice(0, 120)); await js(`document.querySelector("[data-fora-ajuste]").scrollIntoView()`); await foto("u13-ajuste");
t.fim();
