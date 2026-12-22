/* Passa por monitores de tamanhos diversos e procura o que sai da tela, fica coberto ou aperta demais. Uso: tamanhos.mjs [claro|escuro] [parte de 1 a 3] */
import { abrir } from "./nav.mjs";
/* Largura e altura em pontos de tela, já com a escala do Windows descontada e sem a barra de tarefas e o título. */
const TELAS = [["minimo", 720, 480], ["1366x768 a 125%", 1093, 542], ["1024x768", 1024, 690], ["1280x720", 1280, 640], ["1366x768", 1366, 690], ["1920x1080 a 150%", 1280, 640], ["1920x1080 a 125%", 1536, 786], ["1920x1080", 1920, 1002], ["2560x1440", 2560, 1362], ["3440x1440", 3440, 1362], ["3840x2160", 3840, 2082], ["vertical 1080x1920", 1080, 1842]];
const t = await abrir({ tema: process.argv[2] === "escuro" ? "dark" : "light" });
const conferir = async (onde) => {
  const r = await t.js(`(()=>{
    const W=innerWidth,H=innerHeight,ruins=[],ve=(e)=>e.checkVisibility({visibilityProperty:true,opacityProperty:true}),nome=(e)=>(e.id?"#"+e.id:e.dataset.acao?"[acao="+e.dataset.acao+"]":(e.className?.baseVal??e.className)||e.tagName)+" “"+(e.ariaLabel||e.textContent||"").trim().slice(0,24)+"”";
    if(document.documentElement.scrollWidth>W+1||document.documentElement.scrollHeight>H+1) ruins.push("a página inteira rola");
    const raiz=document.querySelector("#dialogo[open]")||(!document.querySelector("#explorar").classList.contains("oculto")&&document.querySelector("#explorar"))||document.querySelector(".janela")||document.querySelector("#app");
    for(const e of raiz.querySelectorAll("button,input,select,textarea,h2,h3")){ if(!ve(e)||e.closest(".no,.fio,#canvas,[inert]")) continue; const q=e.getBoundingClientRect(); if(!q.width) continue;
      let p=e.parentElement,rola=false; while(p&&p!==document.body){const s=getComputedStyle(p); if(/auto|scroll/.test(s.overflowX+s.overflowY)&&(p.scrollWidth>p.clientWidth+1||p.scrollHeight>p.clientHeight+1)){rola=true;break} p=p.parentElement}
      if(!rola&&(q.left<-1||q.right>W+1||q.top<-1||q.bottom>H+1)) ruins.push("fora da tela: "+nome(e));
      else if(!rola){const c=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2); if(c&&!e.contains(c)&&!c.contains(e)&&!c.closest("#recado,#dica")) ruins.push("coberto: "+nome(e)+" por "+nome(c))} }
    const c=document.querySelector("#centro").getBoundingClientRect(); if(raiz.id==="app"&&(c.width<300||c.height<150)) ruins.push("canvas pequeno: "+Math.round(c.width)+"x"+Math.round(c.height));
    return [...new Set(ruins)] })()`);
  t.ok(onde, !r.length, r.slice(0, 7).join(" | "));
};
await t.js(`document.querySelector("#dialogo").close()`); await t.exemplo("central"); await t.clica("[data-acao=executar]"); await t.ate(`!document.querySelector("[data-acao=executar]").disabled`); await t.espera(500);
const dado = await t.js(`(async()=>{const {P}=await import("/js/projeto.js");return P.nos.find(n=>n.tipo==="tabela")?.id})()`);
const cap = await t.cap("texto"), tab = await t.cap("tabela"), agente = await t.cap("agente");
/* Duas avaliações, para a aba ter o que mostrar. */
await t.js(`(async()=>{const {P}=await import("/js/projeto.js"),{api}=await import("/js/base.js"),r="/projetos/"+P.id+"/agente/${agente}";for(const [x,g] of [["qual a ordem das visitas de hoje?",true],["quem dirige a van azul e quantas pessoas chamo amanhã cedo?",false]]){await api(r+"/falar",{corpo:{texto:x}});let v;do{await new Promise(q=>setTimeout(q,120));v=await api(r)}while(v.estado!=="livre");await api(r+"/avaliar/"+v.itens.filter(i=>i.quem==="ele").at(-1).i,{corpo:{gostou:g}})}})()`);
const parte = Number(process.argv[3] || 0);
for (const [nome, w, h] of TELAS.filter((_, i) => !parte || i % 3 === parte - 1)) {
  await t.tela(w, h); await t.espera(250); await t.clica('[data-acao="tudo"]'); await t.espera(450);
  await conferir(`${nome}: estúdio`); await t.foto(`${nome}-1`);
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.ir("${tab}")})()`); await t.espera(150); await conferir(`${nome}: detalhes`);
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.ir("${cap}");A.aba("gerar")})()`); await t.ate(`document.querySelector(".gerar")`); await t.espera(200); await conferir(`${nome}: gerar`); await t.foto(`${nome}-7`);
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.ir("${agente}")})()`); await t.espera(200); await conferir(`${nome}: agente`); await t.foto(`${nome}-8`);
  await t.clica("[data-acao=galeria]"); await t.ate(`document.querySelector(".galeria")`); await conferir(`${nome}: projetos`); await t.foto(`${nome}-2`); await t.js(`document.querySelector("#dialogo").close()`);
  await t.explorar(cap, "atencao"); await conferir(`${nome}: Transformer`); await t.foto(`${nome}-3`); await t.tecla("Escape");
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.personalizar("${cap}")})()`); await t.ate(`document.querySelector(".pz-conta")`); await t.espera(150); await conferir(`${nome}: personalizar`); await t.foto(`${nome}-9`); await t.tecla("Escape"); await t.espera(150);
  await t.clica("[data-acao=exibir]"); await t.espera(120); const m = await t.js(`(()=>{const r=document.querySelector(".menu").getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`); t.ok(`${nome}: menu Exibir cabe`, m); await t.foto(`${nome}-10`); await t.tecla("Escape");
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");A.aba("avaliacoes","${agente}")})()`); await t.ate(`document.querySelector(".avaliacoes")`, 4000); await t.espera(150); await conferir(`${nome}: avaliações`); await t.foto(`${nome}-11`);
  await t.explorar(tab); await conferir(`${nome}: modelo de tabela`); await t.foto(`${nome}-4`); await t.tecla("Escape");
  await t.explorar(cap); await t.clica('[data-ex="espaco"]'); await t.ate(`document.querySelector(".esp-lado h3")`); await t.clica('[data-tempo="antes"]'); await conferir(`${nome}: espaço`); await t.foto(`${nome}-5`); await t.tecla("Escape");
  await t.js(`(async()=>{const {A}=await import("/js/canvas.js");await A.abrirDados("${dado}")})()`); await t.ate(`document.querySelector(".janela [data-r]")`); await t.espera(150); await conferir(`${nome}: janela de dados`); await t.foto(`${nome}-6`); await t.clica(".janela [data-fecha]");
  await t.js(`(async()=>{const {P}=await import("/js/projeto.js");const {A}=await import("/js/canvas.js");P.sel=null;A.selecionou()})()`);
}
t.fim();
