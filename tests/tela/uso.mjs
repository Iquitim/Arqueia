/* O caminho de quem usa: abrir, executar, conversar, mexer nos painéis, montar do zero, ensinar, desfazer e explorar. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" }), { js, ok, clica, ate, foto, espera, tecla } = t;
const com = (corpo) => js(`(async()=>{const {P}=await import("/js/projeto.js"),{S,atual,abrirProjeto}=await import("/js/estado.js"),{A}=await import("/js/canvas.js"),{api}=await import("/js/base.js");${corpo}})()`);
const ateQue = async (corpo, ms = 20000) => { for (let i = 0; i < ms / 100; i++) { if (await com(`return ${corpo}`)) return true; await espera(100); } return false; };

ok("abre no exemplo com o manual", t.pronto && (await js(`document.querySelector("#dialogo").open`)));
await tecla("Escape"); await espera(150);
ok("Esc fecha o manual", !(await js(`document.querySelector("#dialogo").open`)));
await clica("[data-acao=executar]");
ok("executa o fluxo", await ateQue("!S.executando&&Object.keys(S.saidas).length>5"));

/* agente */
const ag = await t.cap("agente");
await com(`A.ir("${ag}")`); await espera(250); await foto("u1-agente");
await clica('[data-aba="conversa"]'); await espera(400); await foto("u2-conversa");
const campo = "[data-painel=doca] textarea, [data-painel=doca] input[type=text]";
ok("há onde conversar", await js(`!!document.querySelector("${campo}")`));
await js(`(()=>{const i=document.querySelector("${campo}");i.value="Quais pedidos vão atrasar?";i.dispatchEvent(new Event("input",{bubbles:true}));i.closest("form").requestSubmit()})()`);
await espera(2500); await foto("u3-resposta");

/* painéis */
const caixa = (p, q) => js(`document.querySelector("[data-painel=${p}]").getBoundingClientRect().${q}`);
const larg = await caixa("detalhes", "width"), x = await caixa("detalhes", "left");
await t.arrasta([x, 350], [x - 90, 350]);
ok("painel muda de largura", (await caixa("detalhes", "width")) > larg + 60, `${larg} → ${await caixa("detalhes", "width")}`);
const lado = await caixa("blocos", "left"), topo = await caixa("blocos", "top");
await t.arrasta([lado + 90, topo + 18], [1400, 400]); await espera(300);
ok("painel troca de lado arrastando", (await caixa("blocos", "left")) !== lado, `${lado} → ${await caixa("blocos", "left")}`);
await foto("u4-paineis");
await clica("[data-acao=paineis]"); await espera(200); await foto("u5-menu-paineis"); await tecla("Escape");
await tecla("F11"); await espera(300); await foto("u6-foco"); await tecla("F11"); await espera(200);

/* do zero */
await com(`const p=await api("/projetos",{corpo:{nome:"Do zero"}});await abrirProjeto(p.id)`); await espera(300); await foto("u7-vazio");
await com(`const l=["dia,temperatura,chuva,vendeu"];for(let i=0;i<200;i++){const q=15+(i*7)%20,c=(i*3)%5;l.push([i,q,c,q-c*3>20?"muito":"pouco"].join())}await A.soltarArquivos([new File([l.join("\\n")],"sorvetes.csv",{type:"text/csv"})],{x:100,y:100})`);
ok("planilha solta vira bloco", await ateQue("P.nos.some(n=>n.params.arquivo)")); await espera(400); await foto("u8-planilha");
await com(`A.acrescentar("cap_tabela")`); await espera(1200); await foto("u9-modelo");
ok("modelo criado e já ligado", (await com("return P.fios.length")) >= 1);
const cap = await t.cap("tabela");
ok("aprende sozinho ao ligar", await ateQue(`!!atual("${cap}")`, 8000));
await com(`A.alternar("${cap}")`); await espera(500); await foto("u10-capsula-aberta");
await tecla("z", 2); await espera(300); await tecla("k", 2); await espera(250); await foto("u11-busca"); await tecla("Escape");
await clica("[data-acao=galeria]"); await espera(500); await foto("u12-galeria"); await tecla("Escape");

/* Transformer */
await t.exemplo("central");
const tx = await t.cap("texto");
await js(`localStorage.setItem("arqueia.explorar",'"ver"')`);
await t.explorar(tx); await clica("[data-visita]"); await espera(400); await foto("u13-visita");
for (let i = 0; i < 3; i++) await tecla("ArrowRight");
await espera(500); await foto("u14-visita4"); await tecla("Escape");
ok("Esc sai da visita, não do Explorar", await js(`!!document.querySelector(".ex-topo")&&document.querySelector(".ex-visita").classList.contains("oculto")`));
await clica(".tf-linha [data-liga]"); await espera(700);
ok("desligar mostra o que mudou", await js(`!!document.querySelector("[data-religar]")`)); await foto("u15-desligada");
await clica("[data-proximo]"); await espera(500); await tecla("Escape");
ok("Esc volta ao canvas", !(await js(`!!document.querySelector(".ex-topo")`)));
t.fim();
