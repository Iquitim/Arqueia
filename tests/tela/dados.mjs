/* A janela de dados: abrir, editar, recusar, salvar, desfazer, e uma tabela de um milhão de linhas até o fim. */
import { abrir } from "./nav.mjs";
const t = await abrir({ tema: process.argv[2] || "light" });
await t.js(`document.querySelector("#dialogo").close()`);
const no = (tipo) => t.js(`(async()=>{const {P}=await import("/js/projeto.js");return P.nos.find(n=>n.tipo==="${tipo}")?.id})()`), P = (e) => t.js(`(async()=>{const {P}=await import("/js/projeto.js");return ${e}})()`);
const tx = async (s) => { await t.cdp("Input.insertText", { text: s }); }, cel = (r, c) => `.janela [data-r="${r}"][data-c="${c}"]`;
const duplo = async (s) => { const [x, y] = await t.centro(s); for (const n of [1, 2]) for (const type of ["mousePressed", "mouseReleased"]) await t.cdp("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: n }); await t.espera(60); };
/* Como uma mão de verdade: o mouse anda um pouco entre apertar e soltar. */
const duploTremido = async (s) => { const [x, y] = await t.centro(s), m = (type, dx, dy, n, b) => t.cdp("Input.dispatchMouseEvent", { type, x: x + dx, y: y + dy, button: type === "mouseMoved" ? "none" : "left", buttons: b, clickCount: n }); for (const n of [1, 2]) { await m("mouseMoved", 0, n, 0, 0); await m("mousePressed", 0, n, n, 1); await t.espera(40); await m("mouseMoved", 1, n, 0, 1); await t.espera(40); await m("mouseReleased", 1, n, n, 0); await t.espera(60); } };
const clica = async (s) => { const [x, y] = await t.centro(s); await t.mouse("mousePressed", x, y); await t.mouse("mouseReleased", x, y); await t.espera(60); };
const fechar = async () => { await t.clica(".janela [data-fecha]"); await t.espera(60); };

await t.exemplo("clientes");
const id = await no("tabela"), antes = await P(`P.no("${id}").params.arquivo`);
await t.js(`document.querySelector('[data-dados="${id}"]').click()`);
t.ok("abre pelo botão do bloco", await t.ate(`document.querySelector(".janela [data-r]")`));
t.ok("mostra o total", (await t.texto(".jn-resumo")).includes("1.100 linhas"), await t.texto(".jn-resumo"));
await t.foto("dados-tabela");
const col = await t.js(`[...document.querySelectorAll(".janela .gr-t")].findIndex(b=>b.textContent.includes("número"))`), nome = await t.js(`document.querySelectorAll(".janela .gr-t")[${col}].querySelector("b").textContent`);
await duploTremido(cel(3, col)); t.ok("dois cliques com a mão tremendo abrem a célula", await t.js(`document.activeElement?.className==="gr-edita"`));
await t.js(`document.querySelector(".gr-edita").select()`); await tx("41"); await clica(cel(6, 0)); await t.espera(250); t.ok("clicar em outra célula guarda o valor", (await t.texto(cel(3, col))) === "41" && !(await t.js(`!!document.querySelector(".gr-edita")`)));
await t.tecla("z", 2); await t.espera(100);
await duplo(cel(0, col)); await t.js(`document.querySelector(".gr-edita").select()`); await tx("abc"); await t.tecla("Enter"); await t.espera(200);
t.ok("recusa texto em coluna de número, com o motivo", (await t.texto(".gr-erro")).includes("não é um número"), await t.texto(".gr-erro"));
await t.foto("dados-recusa");
await t.js(`document.querySelector(".gr-edita").select()`); await tx("77,5"); await t.tecla("Enter"); await t.espera(200);
t.ok("aceita vírgula", (await t.texto(cel(0, col))) === "77,5");
t.ok("avisa o que falta salvar", (await t.texto(".jn-resumo")).includes("não salvas"));
await t.tecla("Delete"); await t.espera(150);
t.ok("Delete limpa a célula de baixo, e não o bloco", (await t.texto(cel(1, col))) === "" && (await P(`!!P.no("${id}")`)));
await t.tecla("z", 2); await t.espera(100);
t.ok("Ctrl+Z desfaz só aqui dentro", (await t.texto(cel(1, col))) !== "" && (await t.texto(cel(0, col))) === "77,5");
await t.clica(".janela [data-linha]"); await t.ate(`document.querySelector(".gr-l.nova")`); t.ok("linha nova no fim", await t.js(`!!document.querySelector(".gr-l.nova")`));
await t.js(`document.querySelector(".gr-caixa").scrollTop=0`); await t.espera(100);
await clica(".janela [data-num='2']"); await t.clica(".janela [data-apaga]"); await t.espera(100); t.ok("linha riscada até salvar", await t.js(`document.querySelectorAll(".gr-l.morta").length===1`));
await t.js(`document.querySelectorAll(".janela .gr-t")[${col}].click()`); await t.espera(60); await t.foto("dados-menu");
await t.js(`[...document.querySelectorAll(".menu button")].find(b=>b.textContent.includes("Mudar o nome")).click()`); await t.espera(60); await t.js(`document.querySelector(".gr-edita").select()`); await tx("nota nova"); await t.tecla("Enter"); await t.espera(100);
await t.foto("dados-mudancas");
await t.tecla("s", 2); t.ok("salva", await t.ate(`!document.querySelector(".janela").classList.contains("sujo") && document.querySelectorAll(".janela .gr-t b").length`));
await t.espera(600);
const depois = await P(`P.no("${id}").params.arquivo`);
t.ok("o bloco usa o dado novo", depois !== antes); t.ok("menos uma, mais uma", (await t.texto(".jn-resumo")).includes("1.100 linhas"), await t.texto(".jn-resumo"));
t.ok("a mudança ficou", (await t.texto(cel(0, col))) === "77,5" && (await t.texto(`.janela [data-col="${col}"] b`)) === "nota nova");
await t.js(`document.querySelectorAll(".janela .gr-t")[${col}].click()`); await t.js(`[...document.querySelectorAll(".menu button")].find(b=>b.textContent.includes("maior para o menor")).click()`); await t.espera(300);
const l = await t.js(`[...document.querySelectorAll(".janela [data-c='${col}']")].slice(0,8).map(e=>parseFloat(e.textContent.replace(",",".")))`); t.ok("ordena", l.every((v, i) => !i || v <= l[i - 1]), l.join());
await t.js(`document.querySelector("[data-acao=desfazer]").click()`); await t.espera(700);
t.ok("desfazer no canvas volta ao dado de antes, na janela também", (await P(`P.no("${id}").params.arquivo`)) === antes && (await t.js(`[...document.querySelectorAll(".janela .gr-t b")].map(b=>b.textContent).join()`)).includes(nome));

/* colar um bloco vindo de uma planilha */
await t.js(`(()=>{const c=document.querySelector(".gr-caixa");c.scrollTop=0})()`); await t.espera(120); await clica(cel(0, col));
await t.js(`(()=>{const d=new DataTransfer();d.setData("text/plain","11\\n12,5\\n13\\n");document.querySelector(".gr-caixa").dispatchEvent(new ClipboardEvent("paste",{clipboardData:d,bubbles:true,cancelable:true}))})()`); await t.espera(300);
t.ok("cola várias linhas", (await t.js(`[0,1,2].map(r=>document.querySelector('.janela [data-r="'+r+'"][data-c="${col}"]').textContent).join()`)) === "11,12,5,13");
await t.clica(".janela [data-fecha]"); await t.espera(150); t.ok("pergunta antes de fechar", await t.js(`document.querySelector("#dialogo").open`)); await t.foto("dados-perguntar"); await t.clica("#dialogo [data-sim]"); await t.espera(150); t.ok("fecha", !(await t.js(`!!document.querySelector(".janela")`)));

/* um milhão de linhas */
await t.js(`(async()=>{const l=["n;dobro;nome"];for(let i=1;i<=1000000;i++)l.push(i+";"+2*i+";item "+i%97);const f=new File([l.join("\\n")],"grande.csv"),{trazer}=await import("/js/dados.js"),{A}=await import("/js/canvas.js"),n=A.acrescentar("tabela",{x:0,y:900});await trazer(n,[f]);window.grande=n.id;await A.abrirDados(n.id)})()`);
await t.ate(`document.querySelector(".janela [data-r]")`, 90000); t.ok("abre um milhão", (await t.texto(".jn-resumo")).includes("1.000.000"), await t.texto(".jn-resumo"));
await t.js(`document.querySelector(".gr-caixa").focus()`); await t.cdp("Input.dispatchKeyEvent", { type: "keyDown", key: "End", modifiers: 2, windowsVirtualKeyCode: 35 });
t.ok("chega à última linha", await t.ate(`[...document.querySelectorAll(".janela [data-r='999999']")].some(e=>e.textContent==="1000000")`, 8000)); await t.foto("dados-milhao");
await t.js(`(()=>{const c=document.querySelector(".gr-caixa");c.scrollTop=(c.scrollHeight-c.clientHeight)/2})()`); await t.espera(500);
const meio = await t.js(`Number(document.querySelector(".janela [data-r]").dataset.r)`); t.ok("a barra vai ao meio", Math.abs(meio - 5e5) < 100, meio);
await t.js(`document.querySelector(".gr-caixa").dispatchEvent(new WheelEvent("wheel",{deltaY:90,bubbles:true,cancelable:true}))`); await t.espera(200); const roda = (await t.js(`Number(document.querySelector(".janela [data-r]").dataset.r)`)) - meio; t.ok("a roda anda poucas linhas", roda >= 2 && roda <= 4, roda);
await fechar();

/* textos */
await t.exemplo("licao"); const tid = await no("textos"); await t.js(`(async()=>{const {A}=await import("/js/canvas.js");await A.abrirDados("${tid}")})()`);
t.ok("texto abre", await t.ate(`document.querySelector(".tx textarea")?.value.length>1000`));
await t.poe(".tx input", "raposa"); await t.espera(700); t.ok("busca conta", /^1 de [\d.]+$/.test(await t.texto(".tx-achados")), await t.texto(".tx-achados")); await t.foto("dados-texto");
t.ok("o realce fica sobre a palavra", await t.js(`(()=>{const a=document.querySelector(".tx-fundo"),b=document.querySelector(".tx textarea");return a.scrollHeight===b.scrollHeight&&Math.abs(a.scrollTop-b.scrollTop)<2})()`));
await t.js(`(()=>{const a=document.querySelector(".tx textarea");a.focus();a.setSelectionRange(0,0)})()`); await tx("Começo novo. "); await t.tecla("s", 2); await t.ate(`!document.querySelector(".janela").classList.contains("sujo")`); await t.espera(400);
t.ok("texto salvo", await t.js(`document.querySelector(".tx textarea").value.startsWith("Começo novo. ")`)); await fechar();

/* imagens */
await t.exemplo("desenhos"); const mid = await no("midia"); await t.js(`(async()=>{const {A}=await import("/js/canvas.js");await A.abrirDados("${mid}")})()`);
t.ok("imagens abrem", await t.ate(`document.querySelectorAll(".md-grade figure").length===48`)); await t.clica("[data-abre]"); await t.espera(100); await t.clica('[data-cor="0"]');
const a = await t.centro('[data-q="13"]'), b = await t.centro('[data-q="18"]'); await t.arrasta(a, b); await t.espera(100); await t.foto("dados-imagens");
t.ok("arrastar pinta", await t.js(`document.querySelector(".md-grade figure").classList.contains("mudou")`)); await t.clica(".md-grade figure:nth-child(2) [data-apaga]"); await t.espera(60);
await t.clica(".janela [data-salva]"); await t.ate(`!document.querySelector(".janela").classList.contains("sujo")`); await t.espera(300); t.ok("imagens salvas", (await t.texto(".jn-resumo")).includes("1.599"), await t.texto(".jn-resumo"));
t.fim();
