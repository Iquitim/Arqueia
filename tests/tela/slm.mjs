/* Montar um SLM em três passos, a receita do treino e o fine-tuning. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir}=await import("/js/estado.js"),{A,C}=await import("/js/canvas.js");${corpo}})()`);
const det = () => t.texto("[data-painel=detalhes]"), marcado = (s) => js(`document.querySelector('${s}[aria-pressed=true]')?.textContent`);
const pronto = (cap, ms = 60000) => ate(`(async()=>{const {S}=await import("/js/estado.js");return !!S.sit["${cap}"]?.salva})()`, ms);
await js(`document.querySelector("#dialogo").close()`);

/* ------------------------------------------------ do zero, em um projeto vazio */
await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Teste"}})).id)})()`); await espera(300);
await com(`A.acrescentar("cap_texto")`); await espera(500);
const slm = await com(`return P.sel`);
ok("três passos, começando pelo que criar", (await js(`[...document.querySelectorAll(".passo-slm h3")].map(e=>e.textContent.slice(1)).join()`)) === "O que ele vai criar?,Com quais dados?,Treinar");
ok("nasce para textos, no tamanho médio", (await marcado("[data-cria]")) === "Textos" && (await marcado("[data-tamanho]")) === "Médio", `${await marcado("[data-cria]")} ${await marcado("[data-tamanho]")}`);
await foto("s1-vazio");
for (const [k, tipo] of [["imagem", "midia"], ["som", "midia"], ["video", "midia"], ["texto", "textos"]]) {
  await clica(`[data-cria="${k}"]`); await espera(250);
  ok(`${k}: um bloco de dados só, do tipo certo`, await com(`const f=P.nos.filter(n=>"arquivo" in n.params);return f.length===1&&f[0].tipo==="${tipo}"&&(${tipo === "midia"}?f[0].params.quer==="${k}":true)`));
}
await clica(`[data-cria="som"]`); await espera(200); await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`);
ok("exemplo pronto e tempo previsto", (await det()).includes("Efeitos curtos") && (await det()).includes("O treino deve levar"));
await clica(`[data-cria="texto"]`); await espera(250); ok("trocar não apaga dados que já existem", (await com(`return P.nos.filter(n=>"arquivo" in n.params).length`)) === 2);
await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`);
const pesos = () => js(`parseInt(document.querySelector("[data-custo] b").textContent.replace(/\\./g,""))`), medio = await pesos();
await clica('[data-tamanho="grande"]'); await espera(900); const grande = await pesos(); await clica('[data-tamanho="pequeno"]'); await espera(900); const pequeno = await pesos();
ok("tamanho muda os parâmetros", pequeno < medio && medio < grande, [pequeno, medio, grande]);
ok("as peças seguem o tamanho", (await com(`return P.filhos("${slm}").map(n=>n.tipo).sort().join()`)) === "atencao,densa,embedding,norma,proxima,tokenizador");
await com(`P.filhos("${slm}").find(n=>n.tipo==="embedding").params.d=40;const {mudou}=await import("/js/estado.js"),{avisar}=await import("/js/base.js");mudou();avisar("selecao")`); await espera(400);
ok("desenho próprio: sob medida", (await det()).includes("Sob medida")); await clica('[data-tamanho="pequeno"]'); await espera(300);
ok("receita com os nomes da área", await det().then((d) => ["Treino do zero", "autossupervisionado", "Entropia cruzada", "Retropropagação", "AdamW", "Corte de gradiente", "80 / 10 / 10", "LoRA"].every((q) => d.includes(q))));
await js(`document.querySelector(".receita").scrollIntoView()`); await foto("s2-receita");
await com(`P.no("${slm}").params.passos=100;const {mudou}=await import("/js/estado.js");mudou();await garantir()`); await espera(300);
await clica(".passo-slm [data-treinar]"); ok("treina", await pronto(slm)); await espera(600);
await js(`document.querySelector("[data-painel=detalhes] .pn-corpo").scrollTop=0`); await foto("s3-treinado");

/* ------------------------------------------------ fine-tuning */
await com(`A.acrescentar("cap_texto")`); await espera(600); const novo = await com(`return P.sel`); await clica(`[data-cria="texto"]`); await espera(400);
await clica('[data-opcao="partida"][data-valor="ajuste"]'); await espera(900);
ok("fine-tuning já escolhe o único modelo de partida e copia o desenho", await com(`const n=P.no("${novo}");return n.params.partida==="ajuste"&&n.params.base?.cap==="${slm}"&&P.filhos("${novo}").length===6&&P.filhos("${novo}").find(q=>q.tipo==="embedding").params.d===48`), JSON.stringify(await com(`return P.no("${novo}").params`)));
ok("receita diz fine-tuning", (await t.texto(".receita")).includes("Fine-tuning")); await js(`document.querySelectorAll(".passo-slm")[2].scrollIntoView()`); await foto("s4-ajuste");
await ate(`document.querySelector("[data-custo] b")`); await clica(".passo-slm [data-treinar]"); ok("fine-tuning treina", await pronto(novo));
await com(`A.ir("${novo}")`); await espera(300); await clica('[data-opcao="partida"][data-valor="zero"]'); await espera(300); ok("voltar para do zero devolve os passos", (await com(`return P.no("${novo}").params.passos`)) === 1500);

t.fim();
