/* Treinar imagem, som e vídeo pelos três passos: as amostras aparecem durante o treino e na versão guardada. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera } = t, so = process.argv[3];
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,garantir,mudou}=await import("/js/estado.js"),{A}=await import("/js/canvas.js");${corpo}})()`);
await js(`document.querySelector("#dialogo").close()`);
for (const [k, alvo] of [["imagem", ".pixels"], ["som", ".onda"], ["video", ".pixels"]].filter(([k]) => !so || k === so)) {
  await js(`(async()=>{const {abrirProjeto}=await import("/js/estado.js"),{api}=await import("/js/base.js");await abrirProjeto((await api("/projetos",{corpo:{nome:"Teste"}})).id)})()`); await espera(300);
  await com(`A.acrescentar("cap_texto")`); await espera(400); await clica(`[data-cria="${k}"]`); await espera(300); await clica("[data-exemplo-pronto]"); await ate(`document.querySelector("[data-custo] b")`);
  await com(`P.no(P.sel).params.passos=${k === "video" ? 30 : 100};mudou();await garantir()`); await espera(300); await clica(".passo-slm [data-treinar]");
  ok(`${k}: a amostra aparece durante o treino`, await ate(`document.querySelector(".escritos ${alvo}")&&document.querySelector("[data-pausa]")`, 40000)); await foto(`m-${k}-treino`);
  ok(`${k}: a tela vê o treino acabar`, await ate(`(async()=>{const {S}=await import("/js/estado.js"),{P}=await import("/js/projeto.js");return !!S.sit[P.capsulas()[0].id]?.salva})()`, 60000)); await espera(600);
  await com(`A.aba("treino",P.capsulas()[0].id)`);
  ok(`${k}: a versão guardada mostra as amostras`, await ate(`!document.querySelector("[data-pausa]")&&document.querySelectorAll(".escritos ${alvo}").length>1`, 8000)); await foto(`m-${k}-guardado`);
}
t.fim();
